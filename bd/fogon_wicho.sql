-- =====================================================================
--  Proyecto de Campo BD2 – Grupo CR – Universidad de Pamplona
--  Sistema de Gestión de Pedidos del restaurante "El Fogón Wicho"
--  Script de la base de datos (PostgreSQL 14 o superior)
-- =====================================================================
--  Uso:  createdb fogon_wicho
--        psql -d fogon_wicho -f fogon_wicho.sql
-- =====================================================================

DROP SCHEMA IF EXISTS fogon CASCADE;
CREATE SCHEMA fogon;
SET search_path TO fogon;

-- ---------------------------------------------------------------------
-- 1. TABLAS
-- ---------------------------------------------------------------------

-- Roles del personal (Administradora, Mesera, Cocinera, Parrillero)
CREATE TABLE rol (
    id_rol      SMALLSERIAL PRIMARY KEY,
    nombre      VARCHAR(30) NOT NULL UNIQUE
);

-- Personal que usa el sistema (organigrama, Ilustración 2)
CREATE TABLE empleado (
    id_empleado     SERIAL PRIMARY KEY,
    id_rol          SMALLINT     NOT NULL REFERENCES rol(id_rol),
    nombres         VARCHAR(60)  NOT NULL,
    apellidos       VARCHAR(60),
    telefono        VARCHAR(15),
    usuario         VARCHAR(30)  NOT NULL UNIQUE,
    contrasena_hash VARCHAR(255) NOT NULL,
    activo          BOOLEAN      NOT NULL DEFAULT TRUE
);

-- Jornadas de atención: almuerzo (11:00-15:00) y noche (18:30-22:00)
CREATE TABLE jornada (
    id_jornada   SMALLSERIAL PRIMARY KEY,
    nombre       VARCHAR(20) NOT NULL UNIQUE,
    hora_inicio  TIME        NOT NULL,
    hora_fin     TIME        NOT NULL,
    CONSTRAINT ck_jornada_horas CHECK (hora_fin > hora_inicio)
);

-- Secciones de la carta física (Anexo #2)
CREATE TABLE categoria (
    id_categoria SMALLSERIAL PRIMARY KEY,
    nombre       VARCHAR(40) NOT NULL UNIQUE
);

-- Productos de la carta. id_jornada NULL = se vende en ambas jornadas
CREATE TABLE producto (
    id_producto  SERIAL PRIMARY KEY,
    id_categoria SMALLINT      NOT NULL REFERENCES categoria(id_categoria),
    id_jornada   SMALLINT      REFERENCES jornada(id_jornada),
    nombre       VARCHAR(60)   NOT NULL UNIQUE,
    descripcion  VARCHAR(150),
    precio       NUMERIC(10,2) NOT NULL CHECK (precio > 0),
    disponible   BOOLEAN       NOT NULL DEFAULT TRUE,
    es_parrilla  BOOLEAN       NOT NULL DEFAULT FALSE  -- lo prepara el parrillero
);

-- Mesas del local (Anexo #1)
CREATE TABLE mesa (
    id_mesa    SMALLSERIAL PRIMARY KEY,
    numero     SMALLINT    NOT NULL UNIQUE CHECK (numero > 0),
    capacidad  SMALLINT    NOT NULL DEFAULT 4 CHECK (capacidad > 0),
    estado     VARCHAR(12) NOT NULL DEFAULT 'DISPONIBLE'
               CHECK (estado IN ('DISPONIBLE','OCUPADA'))
);

-- Pedido: reemplaza la comanda física (Anexo #3)
CREATE TABLE pedido (
    id_pedido     SERIAL PRIMARY KEY,
    id_mesa       SMALLINT    REFERENCES mesa(id_mesa),          -- NULL si es para llevar
    id_mesero     INTEGER     NOT NULL REFERENCES empleado(id_empleado),
    id_jornada    SMALLINT    NOT NULL REFERENCES jornada(id_jornada),
    fecha_hora    TIMESTAMP   NOT NULL DEFAULT now(),
    tipo          VARCHAR(10) NOT NULL DEFAULT 'MESA' CHECK (tipo IN ('MESA','LLEVAR')),
    num_personas  SMALLINT    CHECK (num_personas > 0),
    nombre_cliente VARCHAR(60),
    observacion   VARCHAR(200),
    estado        VARCHAR(15) NOT NULL DEFAULT 'REGISTRADO'
                  CHECK (estado IN ('REGISTRADO','EN_PREPARACION','LISTO','ENTREGADO','CANCELADO')),
    estado_pago   VARCHAR(10) NOT NULL DEFAULT 'PENDIENTE'
                  CHECK (estado_pago IN ('PENDIENTE','PAGADO')),
    CONSTRAINT ck_pedido_mesa CHECK (
        (tipo = 'MESA' AND id_mesa IS NOT NULL) OR (tipo = 'LLEVAR' AND id_mesa IS NULL))
);

-- Renglones del pedido (cantidad, producto, valor unitario y modificaciones)
CREATE TABLE detalle_pedido (
    id_detalle      SERIAL PRIMARY KEY,
    id_pedido       INTEGER       NOT NULL REFERENCES pedido(id_pedido) ON DELETE CASCADE,
    id_producto     INTEGER       NOT NULL REFERENCES producto(id_producto),
    cantidad        SMALLINT      NOT NULL CHECK (cantidad > 0),
    precio_unitario NUMERIC(10,2) NOT NULL CHECK (precio_unitario > 0),
    modificaciones  VARCHAR(150),
    subtotal        NUMERIC(12,2) GENERATED ALWAYS AS (cantidad * precio_unitario) STORED
);

-- Historial de estados: permite medir tiempos de cocina y entrega
CREATE TABLE historial_estado (
    id_historial SERIAL PRIMARY KEY,
    id_pedido    INTEGER     NOT NULL REFERENCES pedido(id_pedido) ON DELETE CASCADE,
    estado       VARCHAR(15) NOT NULL,
    fecha_hora   TIMESTAMP   NOT NULL DEFAULT now(),
    id_empleado  INTEGER     REFERENCES empleado(id_empleado)
);

-- Métodos de pago usados por el restaurante
CREATE TABLE metodo_pago (
    id_metodo SMALLSERIAL PRIMARY KEY,
    nombre    VARCHAR(30) NOT NULL UNIQUE,
    requiere_verificacion BOOLEAN NOT NULL DEFAULT FALSE
);

-- Pagos (efectivo o transferencia verificada – Anexo #9)
CREATE TABLE pago (
    id_pago         SERIAL PRIMARY KEY,
    id_pedido       INTEGER       NOT NULL REFERENCES pedido(id_pedido),
    id_metodo       SMALLINT      NOT NULL REFERENCES metodo_pago(id_metodo),
    id_empleado     INTEGER       NOT NULL REFERENCES empleado(id_empleado),
    fecha_hora      TIMESTAMP     NOT NULL DEFAULT now(),
    valor           NUMERIC(12,2) NOT NULL CHECK (valor > 0),
    valor_recibido  NUMERIC(12,2),
    cambio          NUMERIC(12,2) GENERATED ALWAYS AS (COALESCE(valor_recibido, valor) - valor) STORED,
    referencia      VARCHAR(40),
    verificado      BOOLEAN       NOT NULL DEFAULT TRUE,
    CONSTRAINT ck_pago_recibido CHECK (valor_recibido IS NULL OR valor_recibido >= valor)
);

-- Cierre de caja diario (reemplaza las anotaciones a lápiz – Anexo #10)
CREATE TABLE cierre_caja (
    id_cierre          SERIAL PRIMARY KEY,
    fecha              DATE          NOT NULL UNIQUE,
    id_empleado        INTEGER       NOT NULL REFERENCES empleado(id_empleado),
    base_inicial       NUMERIC(12,2) NOT NULL DEFAULT 0 CHECK (base_inicial >= 0),
    total_efectivo     NUMERIC(12,2) NOT NULL DEFAULT 0,
    total_transferencia NUMERIC(12,2) NOT NULL DEFAULT 0,
    efectivo_contado   NUMERIC(12,2) NOT NULL CHECK (efectivo_contado >= 0),
    diferencia         NUMERIC(12,2) GENERATED ALWAYS AS
                       (efectivo_contado - base_inicial - total_efectivo) STORED,
    observaciones      VARCHAR(200),
    fecha_registro     TIMESTAMP     NOT NULL DEFAULT now()
);

CREATE INDEX ix_pedido_fecha   ON pedido (fecha_hora);
CREATE INDEX ix_pedido_estado  ON pedido (estado);
CREATE INDEX ix_pago_fecha     ON pago (fecha_hora);
CREATE INDEX ix_detalle_pedido ON detalle_pedido (id_pedido);

-- ---------------------------------------------------------------------
-- 2. FUNCIONES DEFINIDAS POR EL USUARIO
-- ---------------------------------------------------------------------

-- F1. Total de un pedido = suma de los subtotales de sus renglones.
--     Reemplaza la suma manual de la comanda (proceso 5.0 actual).
CREATE OR REPLACE FUNCTION fn_total_pedido(p_id_pedido INTEGER)
RETURNS NUMERIC(12,2)
LANGUAGE sql STABLE AS $$
    SELECT COALESCE(SUM(d.subtotal), 0)::NUMERIC(12,2)
    FROM detalle_pedido d
    WHERE d.id_pedido = p_id_pedido;
$$;

-- F2. Total vendido en una fecha, opcionalmente filtrado por método de pago.
--     Se usa en el cierre de caja (proceso 7.0 propuesto).
CREATE OR REPLACE FUNCTION fn_total_ventas_dia(p_fecha DATE, p_metodo VARCHAR DEFAULT NULL)
RETURNS NUMERIC(12,2)
LANGUAGE plpgsql STABLE AS $$
DECLARE
    v_total NUMERIC(12,2);
BEGIN
    SELECT COALESCE(SUM(pg.valor), 0)
      INTO v_total
      FROM pago pg
      JOIN metodo_pago mp ON mp.id_metodo = pg.id_metodo
      JOIN pedido p       ON p.id_pedido  = pg.id_pedido
     WHERE pg.fecha_hora::DATE = p_fecha
       AND pg.verificado
       AND p.estado <> 'CANCELADO'
       AND (p_metodo IS NULL OR mp.nombre = p_metodo);
    RETURN v_total;
END;
$$;

-- Funciones de disparador (apoyan las reglas de negocio de mesas y estados)
CREATE OR REPLACE FUNCTION fn_tg_ocupar_mesa()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.tipo = 'MESA' THEN
        UPDATE mesa SET estado = 'OCUPADA' WHERE id_mesa = NEW.id_mesa;
    END IF;
    INSERT INTO historial_estado (id_pedido, estado, id_empleado)
    VALUES (NEW.id_pedido, NEW.estado, NEW.id_mesero);
    RETURN NEW;
END;
$$;

CREATE OR REPLACE FUNCTION fn_tg_cambio_pedido()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.estado <> OLD.estado THEN
        INSERT INTO historial_estado (id_pedido, estado) VALUES (NEW.id_pedido, NEW.estado);
    END IF;
    -- libera la mesa cuando el pedido está entregado y pagado, o cancelado,
    -- y no quedan otros pedidos activos en esa mesa
    IF NEW.id_mesa IS NOT NULL
       AND ((NEW.estado = 'ENTREGADO' AND NEW.estado_pago = 'PAGADO') OR NEW.estado = 'CANCELADO')
       AND NOT EXISTS (SELECT 1 FROM pedido
                        WHERE id_mesa = NEW.id_mesa AND id_pedido <> NEW.id_pedido
                          AND estado <> 'CANCELADO'
                          AND (estado <> 'ENTREGADO' OR estado_pago = 'PENDIENTE')) THEN
        UPDATE mesa SET estado = 'DISPONIBLE' WHERE id_mesa = NEW.id_mesa;
    END IF;
    RETURN NEW;
END;
$$;

CREATE OR REPLACE FUNCTION fn_tg_registrar_pago()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.verificado AND
       (SELECT COALESCE(SUM(valor), 0) FROM pago
         WHERE id_pedido = NEW.id_pedido AND verificado) >= fn_total_pedido(NEW.id_pedido) THEN
        UPDATE pedido SET estado_pago = 'PAGADO' WHERE id_pedido = NEW.id_pedido;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER tg_pedido_insert AFTER INSERT ON pedido
    FOR EACH ROW EXECUTE FUNCTION fn_tg_ocupar_mesa();
CREATE TRIGGER tg_pedido_update AFTER UPDATE OF estado, estado_pago ON pedido
    FOR EACH ROW EXECUTE FUNCTION fn_tg_cambio_pedido();
CREATE TRIGGER tg_pago_insert AFTER INSERT OR UPDATE OF verificado ON pago
    FOR EACH ROW EXECUTE FUNCTION fn_tg_registrar_pago();

-- ---------------------------------------------------------------------
-- 3. VISTAS CON SUBCONSULTAS
-- ---------------------------------------------------------------------

-- V1. Panel de cocina (Diseño #7): pedidos activos con sus productos,
--     minutos de espera y total. Usa subconsultas escalares correlacionadas.
CREATE OR REPLACE VIEW vw_pedidos_cocina AS
SELECT p.id_pedido,
       COALESCE('Mesa ' || m.numero, 'Para llevar') AS ubicacion,
       e.nombres AS mesera,
       p.estado,
       p.fecha_hora,
       (EXTRACT(EPOCH FROM (now() - p.fecha_hora)) / 60)::INT AS minutos_espera,
       (SELECT string_agg(d.cantidad || ' x ' || pr.nombre ||
                          COALESCE(' (' || d.modificaciones || ')', ''), '; ' ORDER BY d.id_detalle)
          FROM detalle_pedido d JOIN producto pr ON pr.id_producto = d.id_producto
         WHERE d.id_pedido = p.id_pedido) AS productos,
       (SELECT COUNT(*) FROM detalle_pedido d JOIN producto pr ON pr.id_producto = d.id_producto
         WHERE d.id_pedido = p.id_pedido AND pr.es_parrilla) AS items_parrilla,
       fn_total_pedido(p.id_pedido) AS total
FROM pedido p
LEFT JOIN mesa m   ON m.id_mesa = p.id_mesa
JOIN empleado e    ON e.id_empleado = p.id_mesero
WHERE p.estado IN ('REGISTRADO','EN_PREPARACION','LISTO');

-- V2. Productos vendidos por día y jornada (Diseño #11): solo cuenta
--     pedidos pagados y no cancelados (subconsulta IN) y calcula la
--     participación de cada producto en las ventas del día (subconsulta escalar).
CREATE OR REPLACE VIEW vw_productos_vendidos AS
SELECT t.fecha,
       t.jornada,
       t.categoria,
       t.producto,
       t.cantidad_vendida,
       t.total_vendido,
       ROUND(100.0 * t.total_vendido /
             NULLIF((SELECT SUM(d2.subtotal)
                       FROM detalle_pedido d2
                       JOIN pedido p2 ON p2.id_pedido = d2.id_pedido
                      WHERE p2.fecha_hora::DATE = t.fecha
                        AND p2.estado_pago = 'PAGADO'
                        AND p2.estado <> 'CANCELADO'), 0), 1) AS porcentaje_del_dia
FROM (SELECT p.fecha_hora::DATE AS fecha,
             j.nombre           AS jornada,
             c.nombre           AS categoria,
             pr.nombre          AS producto,
             SUM(d.cantidad)    AS cantidad_vendida,
             SUM(d.subtotal)    AS total_vendido
        FROM detalle_pedido d
        JOIN pedido p    ON p.id_pedido = d.id_pedido
        JOIN producto pr ON pr.id_producto = d.id_producto
        JOIN categoria c ON c.id_categoria = pr.id_categoria
        JOIN jornada j   ON j.id_jornada = p.id_jornada
       WHERE d.id_pedido IN (SELECT id_pedido FROM pedido
                              WHERE estado_pago = 'PAGADO' AND estado <> 'CANCELADO')
       GROUP BY p.fecha_hora::DATE, j.nombre, c.nombre, pr.nombre) AS t;

-- ---------------------------------------------------------------------
-- 4. DATOS INICIALES (tomados de la carta física – Anexo #2 – y del organigrama)
-- ---------------------------------------------------------------------
INSERT INTO rol (nombre) VALUES ('Administradora'), ('Mesera'), ('Cocinera'), ('Parrillero');

-- Contraseña inicial de todos los usuarios: fogon2026 (hash generado con werkzeug.security).
-- Cámbiela desde el módulo Empleados.
INSERT INTO empleado (id_rol, nombres, usuario, contrasena_hash) VALUES
 (1, 'Rosenid',   'rosenid',   'scrypt:32768:8:1$1OZYsRXLd40qQksQ$dc20a98e7f0d27f941be6df55e98a861e16f111a25b480f91e22b92ac2310f7ea70c3356e0d5c8dad355f5a67b93f256258ac2367f4587c06337d6e6376b77f2'),
 (2, 'Sofía',     'sofia',     'scrypt:32768:8:1$1OZYsRXLd40qQksQ$dc20a98e7f0d27f941be6df55e98a861e16f111a25b480f91e22b92ac2310f7ea70c3356e0d5c8dad355f5a67b93f256258ac2367f4587c06337d6e6376b77f2'),
 (3, 'Mildred',   'mildred',   'scrypt:32768:8:1$1OZYsRXLd40qQksQ$dc20a98e7f0d27f941be6df55e98a861e16f111a25b480f91e22b92ac2310f7ea70c3356e0d5c8dad355f5a67b93f256258ac2367f4587c06337d6e6376b77f2'),
 (3, 'Esmeralda', 'esmeralda', 'scrypt:32768:8:1$1OZYsRXLd40qQksQ$dc20a98e7f0d27f941be6df55e98a861e16f111a25b480f91e22b92ac2310f7ea70c3356e0d5c8dad355f5a67b93f256258ac2367f4587c06337d6e6376b77f2'),
 (4, 'Sebastián', 'sebastian', 'scrypt:32768:8:1$1OZYsRXLd40qQksQ$dc20a98e7f0d27f941be6df55e98a861e16f111a25b480f91e22b92ac2310f7ea70c3356e0d5c8dad355f5a67b93f256258ac2367f4587c06337d6e6376b77f2');

INSERT INTO jornada (nombre, hora_inicio, hora_fin) VALUES
 ('Almuerzo', '11:00', '15:00'), ('Noche', '18:30', '22:00');

INSERT INTO categoria (nombre) VALUES
 ('Almuerzos'), ('Domingos y especiales'), ('En las noches'), ('Bebidas'), ('Adicionales');

INSERT INTO producto (id_categoria, id_jornada, nombre, precio, es_parrilla) VALUES
 (1, 1, 'Albóndigas',            10000, FALSE),
 (1, 1, 'Pollo guisado',         10000, FALSE),
 (1, 1, 'Pollo frito',           11000, FALSE),
 (1, 1, 'Carne guisada',         12000, FALSE),
 (1, 1, 'Carne a la plancha',    12000, TRUE),
 (1, 1, 'Pechuga a la plancha',  12000, TRUE),
 (1, 1, 'Alitas BBQ',            12000, TRUE),
 (1, 1, 'Costillas BBQ',         12000, TRUE),
 (1, 1, 'Lomo a la plancha',     12000, TRUE),
 (2, 1, 'Mute',                   8000, FALSE),
 (2, 1, 'Sancocho de gallina',   18000, FALSE),
 (2, 1, 'Parrilla de lomo',      16000, TRUE),
 (2, 1, 'Parrilla de pechuga',   16000, TRUE),
 (2, 1, 'Parrilla de carne',     18000, TRUE),
 (2, 1, 'Parrilla mixta',        20000, TRUE),
 (2, 1, 'Bandeja paisa',         18000, FALSE),
 (2, 1, 'Arroz con pollo',       16000, FALSE),
 (2, 1, 'Porción de arroz',       2000, FALSE),
 (3, 2, 'Arepa tradicional',      6000, FALSE),
 (3, 2, 'Arepa de aguacate y queso', 7000, FALSE),
 (3, 2, 'Arepa de huevos pericos', 7000, FALSE),
 (3, 2, 'Arepa de carne molida y queso', 10000, FALSE),
 (3, 2, 'Arepa mónster',         10000, FALSE),
 (4, NULL, 'Gaseosa litro',       5000, FALSE),
 (4, NULL, 'Gaseosa personal',    2500, FALSE),
 (4, NULL, 'Botella de agua',     2000, FALSE),
 (4, NULL, 'Jarra de limonada',   2000, FALSE),
 (5, NULL, 'Envase para llevar',  1000, FALSE);

INSERT INTO mesa (numero, capacidad)
SELECT g, 4 FROM generate_series(1, 8) AS g;

INSERT INTO metodo_pago (nombre, requiere_verificacion) VALUES
 ('Efectivo', FALSE), ('Transferencia', TRUE);
