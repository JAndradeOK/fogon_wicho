from modelos.modelo00_bd import consultar, ejecutar


def get_categorias():
    return consultar("SELECT * FROM categoria ORDER BY id_categoria")


def get_productos(categoria=None, jornada=None, buscar=None):
    sql = """SELECT p.*, c.nombre AS categoria, COALESCE(j.nombre, 'Ambas') AS jornada
               FROM producto p JOIN categoria c ON c.id_categoria = p.id_categoria
               LEFT JOIN jornada j ON j.id_jornada = p.id_jornada WHERE TRUE"""
    params = []
    if categoria:
        sql += " AND p.id_categoria = %s"; params.append(categoria)
    if jornada:
        sql += " AND (p.id_jornada = %s OR p.id_jornada IS NULL)"; params.append(jornada)
    if buscar:
        sql += " AND p.nombre ILIKE %s"; params.append(f"%{buscar}%")
    sql += " ORDER BY p.id_categoria, p.nombre"
    return consultar(sql, params)


def get_menu_jornada(id_jornada):
    """Carta digital: solo productos disponibles de la jornada (REQ-D02)."""
    return consultar("""SELECT p.*, c.nombre AS categoria FROM producto p
                          JOIN categoria c ON c.id_categoria = p.id_categoria
                         WHERE p.disponible AND (p.id_jornada = %s OR p.id_jornada IS NULL)
                           AND c.nombre <> 'Adicionales'
                         ORDER BY p.id_categoria, p.nombre""", (id_jornada,))


def get_producto(id_producto):
    return consultar("SELECT * FROM producto WHERE id_producto = %s", (id_producto,), uno=True)


def existe_nombre(nombre, excluir_id=None):
    r = consultar("SELECT 1 FROM producto WHERE lower(nombre) = lower(%s) AND id_producto <> COALESCE(%s, 0)",
                  (nombre, excluir_id), uno=True)
    return r is not None


def guardar_producto(datos, id_producto=None):
    campos = (datos["id_categoria"], datos["id_jornada"] or None, datos["nombre"], datos["descripcion"] or None,
              datos["precio"], datos["disponible"], datos["es_parrilla"])
    if id_producto:
        return ejecutar("""UPDATE producto SET id_categoria=%s, id_jornada=%s, nombre=%s, descripcion=%s,
                                  precio=%s, disponible=%s, es_parrilla=%s WHERE id_producto=%s""",
                        campos + (id_producto,))
    return ejecutar("""INSERT INTO producto (id_categoria, id_jornada, nombre, descripcion, precio, disponible, es_parrilla)
                       VALUES (%s,%s,%s,%s,%s,%s,%s)""", campos)


def cambiar_disponible(id_producto):
    return ejecutar("UPDATE producto SET disponible = NOT disponible WHERE id_producto = %s", (id_producto,))
