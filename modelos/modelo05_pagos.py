from modelos.modelo00_bd import consultar, ejecutar


def get_metodos():
    return consultar("SELECT * FROM metodo_pago ORDER BY id_metodo")


def registrar_pago(id_pedido, id_metodo, id_empleado, valor, valor_recibido, referencia, verificado):
    """El disparador fn_tg_registrar_pago marca el pedido como PAGADO cuando los pagos verificados cubren el total."""
    r = ejecutar("""INSERT INTO pago (id_pedido, id_metodo, id_empleado, valor, valor_recibido, referencia, verificado)
                    VALUES (%s,%s,%s,%s,%s,%s,%s) RETURNING id_pago""",
                 (id_pedido, id_metodo, id_empleado, valor, valor_recibido, referencia or None, verificado), retornar=True)
    return r["id_pago"]


def get_transferencias_por_verificar():
    return consultar("""SELECT pg.*, p.tipo, m.numero AS mesa, e.nombres AS registro
                          FROM pago pg JOIN pedido p ON p.id_pedido = pg.id_pedido
                          LEFT JOIN mesa m ON m.id_mesa = p.id_mesa
                          JOIN empleado e ON e.id_empleado = pg.id_empleado
                         WHERE NOT pg.verificado ORDER BY pg.fecha_hora""")


def verificar_transferencia(id_pago):
    return ejecutar("UPDATE pago SET verificado = TRUE WHERE id_pago = %s AND NOT verificado", (id_pago,))


def get_pago(id_pago):
    return consultar("""SELECT pg.*, mp.nombre AS metodo, e.nombres AS atendio
                          FROM pago pg JOIN metodo_pago mp ON mp.id_metodo = pg.id_metodo
                          JOIN empleado e ON e.id_empleado = pg.id_empleado WHERE pg.id_pago = %s""", (id_pago,), uno=True)


def get_pagos_pedido(id_pedido):
    return consultar("""SELECT pg.*, mp.nombre AS metodo FROM pago pg JOIN metodo_pago mp ON mp.id_metodo = pg.id_metodo
                         WHERE pg.id_pedido = %s ORDER BY pg.id_pago""", (id_pedido,))
