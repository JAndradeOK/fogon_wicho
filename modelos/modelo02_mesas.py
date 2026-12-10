from modelos.modelo00_bd import consultar, ejecutar


def get_mesas():
    # Subconsulta: pedidos activos (no cerrados) de cada mesa
    return consultar("""
        SELECT m.*,
               (SELECT string_agg('#' || lpad(p.id_pedido::text, 4, '0'), ', ' ORDER BY p.id_pedido)
                  FROM pedido p
                 WHERE p.id_mesa = m.id_mesa AND p.estado <> 'CANCELADO'
                   AND (p.estado <> 'ENTREGADO' OR p.estado_pago = 'PENDIENTE')) AS pedidos,
               (SELECT max(p.num_personas) FROM pedido p
                 WHERE p.id_mesa = m.id_mesa AND p.estado <> 'CANCELADO'
                   AND (p.estado <> 'ENTREGADO' OR p.estado_pago = 'PENDIENTE')) AS personas
          FROM mesa m ORDER BY m.numero""")


def get_mesa(id_mesa):
    return consultar("SELECT * FROM mesa WHERE id_mesa = %s", (id_mesa,), uno=True)


def ocupar_mesa(id_mesa):
    """Ocupa la mesa solo si sigue disponible (REQ-D01). Devuelve True si se pudo."""
    return ejecutar("UPDATE mesa SET estado = 'OCUPADA' WHERE id_mesa = %s AND estado = 'DISPONIBLE'",
                    (id_mesa,)) == 1


def liberar_mesa(id_mesa):
    """Libera la mesa solo si no tiene pedidos activos."""
    return ejecutar("""UPDATE mesa SET estado = 'DISPONIBLE'
                        WHERE id_mesa = %s AND NOT EXISTS (
                              SELECT 1 FROM pedido p WHERE p.id_mesa = mesa.id_mesa
                                 AND p.estado <> 'CANCELADO'
                                 AND (p.estado <> 'ENTREGADO' OR p.estado_pago = 'PENDIENTE'))""",
                    (id_mesa,)) == 1


def agregar_mesa(numero, capacidad):
    return ejecutar("INSERT INTO mesa (numero, capacidad) VALUES (%s, %s)", (numero, capacidad))


def cambiar_mesa_pedido(id_pedido, id_mesa_nueva):
    """Excepción del proceso 1.0: el cliente se cambia de mesa."""
    from modelos.modelo00_bd import transaccion
    with transaccion() as cur:
        cur.execute("SELECT id_mesa FROM pedido WHERE id_pedido = %s", (id_pedido,))
        anterior = cur.fetchone()["id_mesa"]
        cur.execute("UPDATE mesa SET estado = 'OCUPADA' WHERE id_mesa = %s AND estado = 'DISPONIBLE'", (id_mesa_nueva,))
        if cur.rowcount != 1:
            raise ValueError("La mesa de destino no está disponible.")
        cur.execute("UPDATE pedido SET id_mesa = %s WHERE id_pedido = %s", (id_mesa_nueva, id_pedido))
        cur.execute("""UPDATE mesa SET estado = 'DISPONIBLE' WHERE id_mesa = %s AND NOT EXISTS (
                         SELECT 1 FROM pedido p WHERE p.id_mesa = %s AND p.estado <> 'CANCELADO'
                            AND (p.estado <> 'ENTREGADO' OR p.estado_pago = 'PENDIENTE'))""", (anterior, anterior))
