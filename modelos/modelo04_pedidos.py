from modelos.modelo00_bd import consultar, ejecutar, transaccion

# Orden válido de los estados (REQ-D04)
SIGUIENTE = {"REGISTRADO": "EN_PREPARACION", "EN_PREPARACION": "LISTO", "LISTO": "ENTREGADO"}


def crear_pedido(id_mesa, tipo, id_mesero, id_jornada, num_personas, nombre_cliente, observacion, items):
    """items: lista de (id_producto, cantidad, modificaciones). Guarda todo en una transacción."""
    if not items:
        raise ValueError("El pedido no tiene productos.")
    with transaccion() as cur:
        cur.execute("""INSERT INTO pedido (id_mesa, id_mesero, id_jornada, tipo, num_personas, nombre_cliente, observacion)
                       VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id_pedido""",
                    (id_mesa if tipo == "MESA" else None, id_mesero, id_jornada, tipo,
                     num_personas or None, nombre_cliente or None, observacion or None))
        id_pedido = cur.fetchone()["id_pedido"]
        platos = 0
        for id_producto, cantidad, mods in items:
            cur.execute("""SELECT p.precio, p.disponible, c.nombre AS categoria FROM producto p
                             JOIN categoria c ON c.id_categoria = p.id_categoria WHERE p.id_producto = %s""", (id_producto,))
            pr = cur.fetchone()
            if not pr or not pr["disponible"]:
                raise ValueError("Uno de los productos ya no está disponible.")
            if pr["categoria"] not in ("Bebidas", "Adicionales"):
                platos += cantidad
            cur.execute("""INSERT INTO detalle_pedido (id_pedido, id_producto, cantidad, precio_unitario, modificaciones)
                           VALUES (%s,%s,%s,%s,%s)""", (id_pedido, id_producto, cantidad, pr["precio"], mods or None))
        if tipo == "LLEVAR" and platos > 0:  # cargo del envase (proceso 3.5)
            cur.execute("""INSERT INTO detalle_pedido (id_pedido, id_producto, cantidad, precio_unitario)
                           SELECT %s, id_producto, %s, precio FROM producto WHERE nombre = 'Envase para llevar'""",
                        (id_pedido, platos))
        return id_pedido


def get_pedido(id_pedido):
    p = consultar("""SELECT p.*, m.numero AS mesa, e.nombres AS mesera, j.nombre AS jornada,
                            fn_total_pedido(p.id_pedido) AS total,
                            (SELECT COALESCE(SUM(valor),0) FROM pago WHERE id_pedido = p.id_pedido AND verificado) AS pagado
                       FROM pedido p LEFT JOIN mesa m ON m.id_mesa = p.id_mesa
                       JOIN empleado e ON e.id_empleado = p.id_mesero
                       JOIN jornada j ON j.id_jornada = p.id_jornada
                      WHERE p.id_pedido = %s""", (id_pedido,), uno=True)
    if p:
        p["detalle"] = consultar("""SELECT d.*, pr.nombre, pr.es_parrilla FROM detalle_pedido d
                                      JOIN producto pr ON pr.id_producto = d.id_producto
                                     WHERE d.id_pedido = %s ORDER BY d.id_detalle""", (id_pedido,))
    return p


def get_pedidos(estados=None, fecha=None, id_mesa=None, solo_pendiente_pago=False):
    sql = """SELECT p.id_pedido, p.fecha_hora, p.tipo, p.estado, p.estado_pago, p.nombre_cliente, p.num_personas,
                    m.numero AS mesa, e.nombres AS mesera, fn_total_pedido(p.id_pedido) AS total
               FROM pedido p LEFT JOIN mesa m ON m.id_mesa = p.id_mesa
               JOIN empleado e ON e.id_empleado = p.id_mesero WHERE TRUE"""
    params = []
    if estados:
        sql += " AND p.estado = ANY(%s)"; params.append(list(estados))
    if fecha:
        sql += " AND p.fecha_hora::date = %s"; params.append(fecha)
    if id_mesa:
        sql += " AND p.id_mesa = %s"; params.append(id_mesa)
    if solo_pendiente_pago:
        sql += " AND p.estado_pago = 'PENDIENTE' AND p.estado <> 'CANCELADO'"
    sql += " ORDER BY p.id_pedido DESC"
    return consultar(sql, params)


def get_panel_cocina():
    """Usa la vista con subconsultas vw_pedidos_cocina (Diseño #7)."""
    return consultar("SELECT * FROM vw_pedidos_cocina ORDER BY fecha_hora")


def cambiar_estado(id_pedido, nuevo, id_empleado):
    p = consultar("SELECT estado FROM pedido WHERE id_pedido = %s", (id_pedido,), uno=True)
    if not p:
        raise ValueError("El pedido no existe.")
    if nuevo == "CANCELADO":
        if p["estado"] in ("ENTREGADO", "CANCELADO"):
            raise ValueError("No se puede cancelar un pedido entregado o ya cancelado.")
    elif SIGUIENTE.get(p["estado"]) != nuevo:
        raise ValueError(f"El pedido está en {p['estado']} y no puede pasar a {nuevo}.")
    with transaccion() as cur:
        cur.execute("UPDATE pedido SET estado = %s WHERE id_pedido = %s", (nuevo, id_pedido))
        # el disparador guarda el historial; aquí se registra quién hizo el cambio
        cur.execute("""UPDATE historial_estado SET id_empleado = %s
                        WHERE id_historial = (SELECT max(id_historial) FROM historial_estado WHERE id_pedido = %s)""",
                    (id_empleado, id_pedido))


def reportar_agotado(id_detalle):
    """La cocina marca el producto como agotado; la mesera lo verá resaltado en el pedido."""
    d = consultar("SELECT id_producto FROM detalle_pedido WHERE id_detalle = %s", (id_detalle,), uno=True)
    if d:
        ejecutar("UPDATE producto SET disponible = FALSE WHERE id_producto = %s", (d["id_producto"],))
        ejecutar("UPDATE detalle_pedido SET modificaciones = COALESCE(modificaciones || ' – ', '') || 'AGOTADO: cambiar con el cliente' WHERE id_detalle = %s", (id_detalle,))


def quitar_detalle(id_detalle):
    """Quita un producto (por ejemplo, agotado) de un pedido que aún no se entrega."""
    return ejecutar("""DELETE FROM detalle_pedido d USING pedido p
                        WHERE d.id_pedido = p.id_pedido AND d.id_detalle = %s
                          AND p.estado IN ('REGISTRADO','EN_PREPARACION')
                          AND (SELECT count(*) FROM detalle_pedido WHERE id_pedido = p.id_pedido) > 1""", (id_detalle,))


def editar_pedido(id_pedido, num_personas, nombre_cliente, observacion):
    """Actualiza datos básicos del pedido (solo si está en REGISTRADO o EN_PREPARACION)."""
    p = consultar("SELECT estado FROM pedido WHERE id_pedido = %s", (id_pedido,), uno=True)
    if not p:
        raise ValueError("El pedido no existe.")
    if p["estado"] not in ("REGISTRADO", "EN_PREPARACION"):
        raise ValueError("Solo se pueden editar pedidos en estado REGISTRADO o EN_PREPARACION.")
    ejecutar("""UPDATE pedido SET num_personas = %s, nombre_cliente = %s, observacion = %s
                 WHERE id_pedido = %s""",
             (num_personas or None, nombre_cliente or None, observacion or None, id_pedido))


def agregar_items_pedido(id_pedido, id_jornada, items):
    """Agrega nuevos productos a un pedido existente (REGISTRADO o EN_PREPARACION).
    items: lista de (id_producto, cantidad, modificaciones)."""
    p = consultar("SELECT estado, tipo FROM pedido WHERE id_pedido = %s", (id_pedido,), uno=True)
    if not p:
        raise ValueError("El pedido no existe.")
    if p["estado"] not in ("REGISTRADO", "EN_PREPARACION"):
        raise ValueError("Solo se pueden agregar productos a pedidos en REGISTRADO o EN_PREPARACION.")
    if not items:
        raise ValueError("No se seleccionaron productos para agregar.")
    with transaccion() as cur:
        platos = 0
        for id_producto, cantidad, mods in items:
            cur.execute("""SELECT p.precio, p.disponible, c.nombre AS categoria FROM producto p
                             JOIN categoria c ON c.id_categoria = p.id_categoria WHERE p.id_producto = %s""",
                        (id_producto,))
            pr = cur.fetchone()
            if not pr or not pr["disponible"]:
                raise ValueError("Uno de los productos ya no está disponible.")
            if pr["categoria"] not in ("Bebidas", "Adicionales"):
                platos += cantidad
            # Si ya existe ese producto en el pedido, incrementa la cantidad
            cur.execute("""SELECT id_detalle FROM detalle_pedido
                            WHERE id_pedido = %s AND id_producto = %s AND
                                  COALESCE(modificaciones,'') = COALESCE(%s,'')""",
                        (id_pedido, id_producto, mods or None))
            existente = cur.fetchone()
            if existente:
                cur.execute("UPDATE detalle_pedido SET cantidad = cantidad + %s WHERE id_detalle = %s",
                            (cantidad, existente["id_detalle"]))
            else:
                cur.execute("""INSERT INTO detalle_pedido (id_pedido, id_producto, cantidad, precio_unitario, modificaciones)
                               VALUES (%s,%s,%s,%s,%s)""",
                            (id_pedido, id_producto, cantidad, pr["precio"], mods or None))
        # envase para llevar si aplica
        if p["tipo"] == "LLEVAR" and platos > 0:
            cur.execute("""INSERT INTO detalle_pedido (id_pedido, id_producto, cantidad, precio_unitario)
                           SELECT %s, id_producto, %s, precio FROM producto WHERE nombre = 'Envase para llevar'
                           ON CONFLICT DO NOTHING""", (id_pedido, platos))


def actualizar_cantidad_detalle(id_detalle, nueva_cantidad):
    """Cambia la cantidad de un item del pedido (mínimo 1). Solo en REGISTRADO o EN_PREPARACION."""
    if nueva_cantidad < 1:
        raise ValueError("La cantidad mínima es 1. Para quitar el producto use el botón eliminar.")
    filas = ejecutar("""UPDATE detalle_pedido SET cantidad = %s
                         WHERE id_detalle = %s
                           AND EXISTS (SELECT 1 FROM pedido p WHERE p.id_pedido = detalle_pedido.id_pedido
                                        AND p.estado IN ('REGISTRADO','EN_PREPARACION'))""",
                     (nueva_cantidad, id_detalle))
    if not filas:
        raise ValueError("No se pudo actualizar: el pedido ya no está en edición.")


def get_historial_pedido(id_pedido):
    """Devuelve el historial de cambios de estado del pedido."""
    return consultar("""SELECT h.estado, h.fecha_hora, COALESCE(e.nombres, 'Sistema') AS empleado
                          FROM historial_estado h
                          LEFT JOIN empleado e ON e.id_empleado = h.id_empleado
                         WHERE h.id_pedido = %s ORDER BY h.id_historial""", (id_pedido,))


def contar_listos():
    return consultar("SELECT count(*) AS n FROM pedido WHERE estado = 'LISTO'", uno=True)["n"]
