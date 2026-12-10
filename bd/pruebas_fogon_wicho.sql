-- Pruebas del script fogon_wicho.sql (ejecutar después de crearlo)
SET search_path TO fogon;
-- Pedido mesa 3 (escenario de la comanda del Anexo #3)
INSERT INTO pedido (id_mesa, id_mesero, id_jornada, tipo, num_personas) VALUES (3, 2, 1, 'MESA', 2);
INSERT INTO detalle_pedido (id_pedido, id_producto, cantidad, precio_unitario, modificaciones)
VALUES (1, 11, 1, 18000, 'sin cilantro'), (1, 25, 2, 2500, NULL);
-- Pedido para llevar
INSERT INTO pedido (id_mesero, id_jornada, tipo, nombre_cliente) VALUES (2, 2, 'LLEVAR', 'Diomar');
INSERT INTO detalle_pedido (id_pedido, id_producto, cantidad, precio_unitario) VALUES (2, 20, 3, 7000), (2, 28, 1, 1000);
SELECT numero, estado FROM mesa WHERE numero=3;
SELECT id_pedido, ubicacion, estado, productos, items_parrilla, total FROM vw_pedidos_cocina;
UPDATE pedido SET estado='EN_PREPARACION' WHERE id_pedido=1;
UPDATE pedido SET estado='LISTO' WHERE id_pedido=1;
UPDATE pedido SET estado='ENTREGADO' WHERE id_pedido=1;
INSERT INTO pago (id_pedido, id_metodo, id_empleado, valor, valor_recibido) VALUES (1, 1, 2, 23000, 50000);
INSERT INTO pago (id_pedido, id_metodo, id_empleado, valor, referencia, verificado) VALUES (2, 2, 1, 22000, 'M1234567', TRUE);
UPDATE pedido SET estado='ENTREGADO' WHERE id_pedido=2;
SELECT id_pedido, estado, estado_pago, fn_total_pedido(id_pedido) FROM pedido;
SELECT numero, estado FROM mesa WHERE numero=3;
SELECT cambio FROM pago WHERE id_pedido=1;
SELECT fn_total_ventas_dia(CURRENT_DATE) total, fn_total_ventas_dia(CURRENT_DATE,'Efectivo') efe, fn_total_ventas_dia(CURRENT_DATE,'Transferencia') tr;
SELECT * FROM vw_productos_vendidos;
INSERT INTO cierre_caja (fecha, id_empleado, base_inicial, total_efectivo, total_transferencia, efectivo_contado)
VALUES (CURRENT_DATE, 1, 16000, fn_total_ventas_dia(CURRENT_DATE,'Efectivo'), fn_total_ventas_dia(CURRENT_DATE,'Transferencia'), 39000);
SELECT fecha, total_efectivo, total_transferencia, efectivo_contado, diferencia FROM cierre_caja;
SELECT id_pedido, estado FROM historial_estado ORDER BY id_historial;
-- validación: pedido MESA sin mesa debe fallar
INSERT INTO pedido (id_mesero, id_jornada, tipo) VALUES (2, 1, 'MESA');
