from modelos.modelo00_bd import consultar, ejecutar


def resumen_dia(fecha):
    r = consultar("""SELECT fn_total_ventas_dia(%s) AS total,
                            fn_total_ventas_dia(%s, 'Efectivo') AS efectivo,
                            fn_total_ventas_dia(%s, 'Transferencia') AS transferencia,
                            (SELECT count(*) FROM pedido WHERE fecha_hora::date = %s AND estado <> 'CANCELADO') AS pedidos,
                            (SELECT count(*) FROM pedido WHERE fecha_hora::date = %s AND estado = 'CANCELADO') AS cancelados,
                            (SELECT count(*) FROM pedido WHERE fecha_hora::date = %s AND estado <> 'CANCELADO' AND estado_pago = 'PAGADO') AS pagados""",
                  (fecha,) * 6, uno=True)
    r["por_jornada"] = consultar("""SELECT j.nombre, count(DISTINCT p.id_pedido) AS pedidos, COALESCE(SUM(pg.valor),0) AS total
                                      FROM jornada j
                                      LEFT JOIN pedido p ON p.id_jornada = j.id_jornada AND p.fecha_hora::date = %s AND p.estado <> 'CANCELADO'
                                      LEFT JOIN pago pg ON pg.id_pedido = p.id_pedido AND pg.verificado
                                     GROUP BY j.id_jornada, j.nombre ORDER BY j.id_jornada""", (fecha,))
    r["por_metodo"] = consultar("""SELECT mp.nombre, count(pg.id_pago) AS pagos, COALESCE(SUM(pg.valor),0) AS total
                                     FROM metodo_pago mp LEFT JOIN pago pg ON pg.id_metodo = mp.id_metodo
                                      AND pg.verificado AND pg.fecha_hora::date = %s
                                    GROUP BY mp.id_metodo, mp.nombre ORDER BY mp.id_metodo""", (fecha,))
    return r


def pedidos_pendientes(fecha):
    return consultar("""SELECT p.id_pedido, m.numero AS mesa, p.tipo, p.estado, fn_total_pedido(p.id_pedido) AS total
                          FROM pedido p LEFT JOIN mesa m ON m.id_mesa = p.id_mesa
                         WHERE p.fecha_hora::date = %s AND p.estado <> 'CANCELADO' AND p.estado_pago = 'PENDIENTE'
                         ORDER BY p.id_pedido""", (fecha,))


def get_cierre(fecha):
    return consultar("""SELECT c.*, e.nombres AS realizado_por FROM cierre_caja c
                          JOIN empleado e ON e.id_empleado = c.id_empleado WHERE c.fecha = %s""", (fecha,), uno=True)


def get_cierres():
    return consultar("SELECT c.*, e.nombres AS realizado_por FROM cierre_caja c JOIN empleado e ON e.id_empleado = c.id_empleado ORDER BY fecha DESC LIMIT 60")


def guardar_cierre(fecha, id_empleado, base, contado, observaciones):
    return ejecutar("""INSERT INTO cierre_caja (fecha, id_empleado, base_inicial, total_efectivo, total_transferencia,
                                                efectivo_contado, observaciones)
                       VALUES (%s, %s, %s, fn_total_ventas_dia(%s, 'Efectivo'), fn_total_ventas_dia(%s, 'Transferencia'), %s, %s)
                       RETURNING id_cierre""",
                    (fecha, id_empleado, base, fecha, fecha, contado, observaciones or None), retornar=True)


def productos_vendidos(desde, hasta, jornada=None):
    """Usa la vista con subconsultas vw_productos_vendidos (Diseño #11)."""
    sql = """SELECT producto, categoria, jornada, SUM(cantidad_vendida) AS cantidad, SUM(total_vendido) AS total
               FROM vw_productos_vendidos WHERE fecha BETWEEN %s AND %s"""
    params = [desde, hasta]
    if jornada:
        sql += " AND jornada = %s"; params.append(jornada)
    sql += " GROUP BY producto, categoria, jornada ORDER BY total DESC"
    filas = consultar(sql, params)
    gran = sum(f["total"] for f in filas) or 1
    for f in filas:
        f["porcentaje"] = round(100 * float(f["total"]) / float(gran), 1)
    return filas
