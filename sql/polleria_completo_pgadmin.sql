-- =====================================================================
-- Sistema de Gestión de Pedidos y Ventas para una Pollería (UNAS) - PostgreSQL 14+
-- ARCHIVO ÚNICO: esquema + datos de demostración. Ejecutar UNA vez en pgAdmin:
--   1) Clic derecho en "Databases" > Create > Database... > nombre: polleria > Save
--   2) Clic derecho en la base "polleria" > Query Tool
--   3) Abrir este archivo (icono de carpeta) y ejecutar con F5
-- Usuarios demo (datos ficticios): admin, atencion, cocina, caja. Contraseña: Demo123!
-- El script se puede repetir: borra y recrea los objetos (solo para desarrollo).
-- =====================================================================

DROP VIEW  IF EXISTS v_ventas, v_cocina, v_pedido_total CASCADE;
DROP TABLE IF EXISTS historial_estado, venta, detalle_pedido, pedido, cliente, producto, usuario, rol CASCADE;
DROP TYPE  IF EXISTS modalidad_t, estado_t, medio_pago_t CASCADE;
DROP FUNCTION IF EXISTS fn_pedido_bi(), fn_pedido_ai(), fn_pedido_bu(), fn_pedido_bd(),
  fn_detalle_bi(), fn_detalle_bu(), fn_detalle_bd(),
  fn_venta_bi(), fn_venta_bu(), fn_venta_bd() CASCADE;

-- ---------------------------------------------------------------------
-- TIPOS (equivalen a los ENUM de MySQL)
-- ---------------------------------------------------------------------
CREATE TYPE modalidad_t  AS ENUM ('LOCAL','PARA_LLEVAR','DELIVERY');
CREATE TYPE estado_t     AS ENUM ('PENDIENTE','EN_PREPARACION','LISTO','CANCELADO');   -- RN-06
CREATE TYPE medio_pago_t AS ENUM ('EFECTIVO','TARJETA','YAPE','PLIN');                   -- SUPUESTO: el informe no lista los medios

-- ---------------------------------------------------------------------
-- TABLAS (Tabla 6 del informe)
-- ---------------------------------------------------------------------
CREATE TABLE rol (
  id_rol   SMALLINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  nombre   VARCHAR(30) NOT NULL,
  CONSTRAINT uq_rol_nombre UNIQUE (nombre)
);

CREATE TABLE usuario (
  id_usuario     INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  nombre         VARCHAR(100) NOT NULL,
  login          VARCHAR(40)  NOT NULL,
  hash_password  VARCHAR(255) NOT NULL,                 -- RNF-01: hash con sal (bcrypt), nunca texto plano
  id_rol         SMALLINT     NOT NULL REFERENCES rol (id_rol),
  activo         BOOLEAN      NOT NULL DEFAULT TRUE,
  CONSTRAINT uq_usuario_login UNIQUE (login)
);

CREATE TABLE producto (
  id_producto  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  codigo       VARCHAR(20)   NOT NULL,
  nombre       VARCHAR(100)  NOT NULL,
  categoria    VARCHAR(40)   NOT NULL,                  -- pollo, acompañamiento, bebida...
  precio       NUMERIC(10,2) NOT NULL,
  activo       BOOLEAN       NOT NULL DEFAULT TRUE,     -- HU-04: se desactiva, no se borra
  CONSTRAINT uq_producto_codigo UNIQUE (codigo),        -- HU-03: código único
  CONSTRAINT ck_producto_precio CHECK (precio > 0)      -- HU-03: precio > 0
);

CREATE TABLE cliente (
  id_cliente  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  nombre      VARCHAR(100) NOT NULL,
  telefono    VARCHAR(20)  NOT NULL
);
CREATE INDEX idx_cliente_telefono ON cliente (telefono);

CREATE TABLE pedido (
  id_pedido   INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,   -- RN-01: número único
  fecha_hora  TIMESTAMP    NOT NULL DEFAULT now(),
  modalidad   modalidad_t  NOT NULL,
  estado      estado_t     NOT NULL DEFAULT 'PENDIENTE',
  id_usuario  INTEGER      NOT NULL REFERENCES usuario (id_usuario),  -- quién registró el pedido
  id_cliente  INTEGER      NULL     REFERENCES cliente (id_cliente),  -- opcional salvo delivery
  direccion   VARCHAR(200) NULL,
  CONSTRAINT ck_pedido_delivery CHECK (                    -- RN-10 / RF-11
    modalidad <> 'DELIVERY' OR (id_cliente IS NOT NULL AND direccion IS NOT NULL AND btrim(direccion) <> '')
  )
);
CREATE INDEX idx_pedido_fecha  ON pedido (fecha_hora);     -- RF-10 / RNF-04
CREATE INDEX idx_pedido_estado ON pedido (estado);         -- RF-07

CREATE TABLE detalle_pedido (
  id_detalle       INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  id_pedido        INTEGER       NOT NULL REFERENCES pedido (id_pedido),
  id_producto      INTEGER       NOT NULL REFERENCES producto (id_producto),
  cantidad         INTEGER       NOT NULL,
  precio_aplicado  NUMERIC(10,2) NOT NULL,                -- RN-04: precio histórico del momento
  CONSTRAINT ck_detalle_cantidad CHECK (cantidad > 0),         -- RN-02
  CONSTRAINT ck_detalle_precio   CHECK (precio_aplicado > 0)   -- RN-02
);
CREATE INDEX idx_detalle_pedido ON detalle_pedido (id_pedido);

CREATE TABLE venta (
  id_venta    INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  id_pedido   INTEGER      NOT NULL REFERENCES pedido (id_pedido),
  fecha_hora  TIMESTAMP    NOT NULL DEFAULT now(),
  medio_pago  medio_pago_t NOT NULL,
  id_usuario  INTEGER      NOT NULL REFERENCES usuario (id_usuario),   -- cajero
  CONSTRAINT uq_venta_pedido UNIQUE (id_pedido)            -- RN-08: máximo una venta por pedido
);
CREATE INDEX idx_venta_fecha ON venta (fecha_hora);

CREATE TABLE historial_estado (
  id_historial     INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  id_pedido        INTEGER   NOT NULL REFERENCES pedido (id_pedido),
  estado_anterior  estado_t  NULL,
  estado_nuevo     estado_t  NOT NULL,
  motivo           VARCHAR(200) NULL,                      -- obligatorio al cancelar (RF-08)
  fecha_hora       TIMESTAMP NOT NULL DEFAULT now(),
  id_usuario       INTEGER   NOT NULL REFERENCES usuario (id_usuario),  -- RNF-06
  CONSTRAINT ck_historial_motivo CHECK (
    estado_nuevo <> 'CANCELADO' OR (motivo IS NOT NULL AND btrim(motivo) <> '')
  )
);
CREATE INDEX idx_historial_pedido ON historial_estado (id_pedido);

-- ---------------------------------------------------------------------
-- TRIGGERS: reglas de negocio que la base de datos también hace cumplir
-- (red de seguridad: la regla principal vive en los casos de uso de Python)
-- ---------------------------------------------------------------------

-- Todo pedido nace PENDIENTE
CREATE FUNCTION fn_pedido_bi() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.estado <> 'PENDIENTE' THEN
    RAISE EXCEPTION 'RN-06: un pedido nuevo debe iniciar en estado PENDIENTE';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER trg_pedido_bi BEFORE INSERT ON pedido
  FOR EACH ROW EXECUTE FUNCTION fn_pedido_bi();

-- RF-12: primer registro del historial al crear el pedido
CREATE FUNCTION fn_pedido_ai() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  INSERT INTO historial_estado (id_pedido, estado_anterior, estado_nuevo, motivo, id_usuario)
  VALUES (NEW.id_pedido, NULL, NEW.estado, 'Pedido registrado', NEW.id_usuario);
  RETURN NEW;
END $$;
CREATE TRIGGER trg_pedido_ai AFTER INSERT ON pedido
  FOR EACH ROW EXECUTE FUNCTION fn_pedido_ai();

-- RN-06, RN-07, RN-09: transiciones válidas y pedido cobrado bloqueado
CREATE FUNCTION fn_pedido_bu() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF EXISTS (SELECT 1 FROM venta WHERE id_pedido = OLD.id_pedido) THEN
    RAISE EXCEPTION 'RN-09: un pedido cobrado no puede modificarse ni cancelarse';
  END IF;
  IF NEW.estado <> OLD.estado THEN
    IF NOT (
         (OLD.estado = 'PENDIENTE'      AND NEW.estado IN ('EN_PREPARACION','CANCELADO'))
      OR (OLD.estado = 'EN_PREPARACION' AND NEW.estado IN ('LISTO','CANCELADO'))
      OR (OLD.estado = 'LISTO'          AND NEW.estado = 'CANCELADO')
    ) THEN
      RAISE EXCEPTION 'RN-06: transicion de estado no permitida (% -> %)', OLD.estado, NEW.estado;
    END IF;
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER trg_pedido_bu BEFORE UPDATE ON pedido
  FOR EACH ROW EXECUTE FUNCTION fn_pedido_bu();

-- RF-12: no se eliminan pedidos
CREATE FUNCTION fn_pedido_bd() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION 'RF-12: los pedidos no se eliminan; use el estado CANCELADO';
END $$;
CREATE TRIGGER trg_pedido_bd BEFORE DELETE ON pedido
  FOR EACH ROW EXECUTE FUNCTION fn_pedido_bd();

-- RN-03, RN-07, RN-09: reglas al agregar detalle
CREATE FUNCTION fn_detalle_bi() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
  v_estado estado_t;
  v_activo BOOLEAN;
BEGIN
  SELECT estado INTO v_estado FROM pedido WHERE id_pedido = NEW.id_pedido;
  IF v_estado = 'CANCELADO' THEN
    RAISE EXCEPTION 'No se puede agregar detalle a un pedido cancelado';
  END IF;
  IF EXISTS (SELECT 1 FROM venta WHERE id_pedido = NEW.id_pedido) THEN
    RAISE EXCEPTION 'RN-09: un pedido cobrado no puede modificarse';
  END IF;
  SELECT activo INTO v_activo FROM producto WHERE id_producto = NEW.id_producto;
  IF v_activo IS NOT TRUE THEN
    RAISE EXCEPTION 'RN-03: el producto esta desactivado';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER trg_detalle_bi BEFORE INSERT ON detalle_pedido
  FOR EACH ROW EXECUTE FUNCTION fn_detalle_bi();

CREATE FUNCTION fn_detalle_bu() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE v_estado estado_t;
BEGIN
  SELECT estado INTO v_estado FROM pedido WHERE id_pedido = OLD.id_pedido;
  IF v_estado = 'CANCELADO' OR EXISTS (SELECT 1 FROM venta WHERE id_pedido = OLD.id_pedido) THEN
    RAISE EXCEPTION 'RN-09: el detalle de este pedido no puede modificarse';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER trg_detalle_bu BEFORE UPDATE ON detalle_pedido
  FOR EACH ROW EXECUTE FUNCTION fn_detalle_bu();

CREATE FUNCTION fn_detalle_bd() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE v_estado estado_t;
BEGIN
  SELECT estado INTO v_estado FROM pedido WHERE id_pedido = OLD.id_pedido;
  IF v_estado = 'CANCELADO' OR EXISTS (SELECT 1 FROM venta WHERE id_pedido = OLD.id_pedido) THEN
    RAISE EXCEPTION 'RN-09: el detalle de este pedido no puede eliminarse';
  END IF;
  RETURN OLD;
END $$;
CREATE TRIGGER trg_detalle_bd BEFORE DELETE ON detalle_pedido
  FOR EACH ROW EXECUTE FUNCTION fn_detalle_bd();

-- RF-09, RN-02, RN-07: solo se cobra un pedido LISTO, no cancelado y con detalle
CREATE FUNCTION fn_venta_bi() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE v_estado estado_t;
BEGIN
  SELECT estado INTO v_estado FROM pedido WHERE id_pedido = NEW.id_pedido;
  IF v_estado IS NULL THEN
    RAISE EXCEPTION 'El pedido no existe';
  END IF;
  IF v_estado = 'CANCELADO' THEN
    RAISE EXCEPTION 'RN-07: un pedido cancelado no puede cobrarse';
  END IF;
  IF v_estado <> 'LISTO' THEN
    RAISE EXCEPTION 'RF-09: solo se cobran pedidos en estado LISTO';
  END IF;
  IF NOT EXISTS (SELECT 1 FROM detalle_pedido WHERE id_pedido = NEW.id_pedido) THEN
    RAISE EXCEPTION 'RN-02: el pedido no tiene productos';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER trg_venta_bi BEFORE INSERT ON venta
  FOR EACH ROW EXECUTE FUNCTION fn_venta_bi();

-- La venta es un registro fijo (RN-09 / RF-12)
CREATE FUNCTION fn_venta_bu() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION 'RF-12: las ventas registradas no se modifican';
END $$;
CREATE TRIGGER trg_venta_bu BEFORE UPDATE ON venta
  FOR EACH ROW EXECUTE FUNCTION fn_venta_bu();

CREATE FUNCTION fn_venta_bd() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  RAISE EXCEPTION 'RF-12: las ventas registradas no se eliminan';
END $$;
CREATE TRIGGER trg_venta_bd BEFORE DELETE ON venta
  FOR EACH ROW EXECUTE FUNCTION fn_venta_bd();

-- ---------------------------------------------------------------------
-- VISTAS (RN-05: el total siempre se calcula, no se almacena)
-- ---------------------------------------------------------------------
CREATE VIEW v_pedido_total AS
SELECT p.id_pedido, p.fecha_hora, p.modalidad, p.estado, p.id_cliente, p.direccion,
       COALESCE(SUM(d.cantidad * d.precio_aplicado), 0)::NUMERIC(12,2) AS total,
       (v.id_venta IS NOT NULL) AS cobrado
FROM pedido p
LEFT JOIN detalle_pedido d ON d.id_pedido = p.id_pedido
LEFT JOIN venta v          ON v.id_pedido = p.id_pedido
GROUP BY p.id_pedido, v.id_venta;

-- RF-07 / HU-08: pantalla de cocina
CREATE VIEW v_cocina AS
SELECT p.id_pedido, p.fecha_hora, p.modalidad, p.estado,
       pr.nombre AS producto, d.cantidad
FROM pedido p
JOIN detalle_pedido d ON d.id_pedido = p.id_pedido
JOIN producto pr      ON pr.id_producto = d.id_producto
WHERE p.estado IN ('PENDIENTE','EN_PREPARACION')
ORDER BY p.fecha_hora, p.id_pedido;

-- RF-10 / HU-11: ventas con su total (filtrar con WHERE fecha_venta >= ... AND fecha_venta < ...)
CREATE VIEW v_ventas AS
SELECT v.id_venta, v.fecha_hora AS fecha_venta, v.medio_pago,
       v.id_pedido, t.modalidad, t.total, u.nombre AS cajero
FROM venta v
JOIN v_pedido_total t ON t.id_pedido = v.id_pedido
JOIN usuario u        ON u.id_usuario = v.id_usuario;

-- =====================================================================
-- DATOS DE DEMOSTRACIÓN (RNF-08) y caso del Anexo B
-- =====================================================================

INSERT INTO rol (nombre) VALUES ('ADMINISTRADOR'), ('ATENCION'), ('COCINA'), ('CAJA');

-- Hash bcrypt (con sal) de la contraseña demo; nunca texto plano (RNF-01).
INSERT INTO usuario (nombre, login, hash_password, id_rol) VALUES
 ('Admin Demo',    'admin',    '$2b$12$fK62qqrdR0qJ4VbQYICFr.x7VjbcmBGkQ0fGErkQYg5IVeq0UQsMq', (SELECT id_rol FROM rol WHERE nombre='ADMINISTRADOR')),
 ('Atencion Demo', 'atencion', '$2b$12$fK62qqrdR0qJ4VbQYICFr.x7VjbcmBGkQ0fGErkQYg5IVeq0UQsMq', (SELECT id_rol FROM rol WHERE nombre='ATENCION')),
 ('Cocina Demo',   'cocina',   '$2b$12$fK62qqrdR0qJ4VbQYICFr.x7VjbcmBGkQ0fGErkQYg5IVeq0UQsMq', (SELECT id_rol FROM rol WHERE nombre='COCINA')),
 ('Caja Demo',     'caja',     '$2b$12$fK62qqrdR0qJ4VbQYICFr.x7VjbcmBGkQ0fGErkQYg5IVeq0UQsMq', (SELECT id_rol FROM rol WHERE nombre='CAJA'));

INSERT INTO producto (codigo, nombre, categoria, precio) VALUES
 ('POL-001', 'Cuarto de pollo a la brasa', 'POLLO',          18.00),   -- precio del Anexo B
 ('POL-002', 'Medio pollo a la brasa',     'POLLO',          35.00),
 ('ACO-001', 'Porcion de papas fritas',    'ACOMPANAMIENTO',  8.00),
 ('ACO-002', 'Ensalada fresca',            'ACOMPANAMIENTO',  6.00),
 ('BEB-001', 'Gaseosa personal',           'BEBIDA',          5.00),   -- precio del Anexo B
 ('BEB-002', 'Jarra de chicha morada',     'BEBIDA',         12.00);

INSERT INTO cliente (nombre, telefono) VALUES ('Cliente Demo', '999000111');

-- =====================================================================
-- CASO DE DEMOSTRACIÓN (Anexo B): 1 cuarto de pollo (18) + 2 bebidas (5) = S/ 28,00
-- =====================================================================
DO $$
DECLARE
  v_atencion INTEGER := (SELECT id_usuario FROM usuario WHERE login = 'atencion');
  v_cocina   INTEGER := (SELECT id_usuario FROM usuario WHERE login = 'cocina');
  v_caja     INTEGER := (SELECT id_usuario FROM usuario WHERE login = 'caja');
  v_pedido   INTEGER;
BEGIN
  -- Atención registra el pedido (el trigger crea el primer historial)
  INSERT INTO pedido (modalidad, id_usuario) VALUES ('LOCAL', v_atencion)
  RETURNING id_pedido INTO v_pedido;

  -- RN-04: el precio aplicado se copia del precio vigente
  INSERT INTO detalle_pedido (id_pedido, id_producto, cantidad, precio_aplicado)
  SELECT v_pedido, id_producto, 1, precio FROM producto WHERE codigo = 'POL-001';
  INSERT INTO detalle_pedido (id_pedido, id_producto, cantidad, precio_aplicado)
  SELECT v_pedido, id_producto, 2, precio FROM producto WHERE codigo = 'BEB-001';

  -- Cocina: en preparación -> listo (con su historial)
  UPDATE pedido SET estado = 'EN_PREPARACION' WHERE id_pedido = v_pedido;
  INSERT INTO historial_estado (id_pedido, estado_anterior, estado_nuevo, id_usuario)
  VALUES (v_pedido, 'PENDIENTE', 'EN_PREPARACION', v_cocina);
  UPDATE pedido SET estado = 'LISTO' WHERE id_pedido = v_pedido;
  INSERT INTO historial_estado (id_pedido, estado_anterior, estado_nuevo, id_usuario)
  VALUES (v_pedido, 'EN_PREPARACION', 'LISTO', v_cocina);

  -- Caja cobra en efectivo
  INSERT INTO venta (id_pedido, medio_pago, id_usuario) VALUES (v_pedido, 'EFECTIVO', v_caja);
END $$;

-- Verificaciones (ejecutar por separado en pgAdmin):
-- Debe mostrar UNA venta por 28.00:
--   SELECT * FROM v_ventas WHERE fecha_venta >= current_date AND fecha_venta < current_date + 1;
-- Historial del pedido (3 filas: registrado, en preparación, listo):
--   SELECT * FROM historial_estado ORDER BY id_historial;
-- CP-03 (precio cambiado): el total del pedido sigue en 28.00 aunque cambie la carta:
--   UPDATE producto SET precio = 20.00 WHERE codigo = 'POL-001';
--   SELECT id_pedido, total FROM v_pedido_total;
--   UPDATE producto SET precio = 18.00 WHERE codigo = 'POL-001';

-- =====================================================================
-- PRUEBAS NEGATIVAS: cada sentencia DEBE fallar con el mensaje indicado.
-- Ejecútalas de a una (selecciona la línea y F5).
-- =====================================================================
-- CP-04 cobro repetido (RN-08)  -> violates unique constraint "uq_venta_pedido":
--   INSERT INTO venta (id_pedido, medio_pago, id_usuario) VALUES (1, 'EFECTIVO', 4);
-- RN-09 cancelar un pedido cobrado -> 'RN-09: un pedido cobrado no puede modificarse ni cancelarse':
--   UPDATE pedido SET estado = 'CANCELADO' WHERE id_pedido = 1;
-- CP-02 cantidad cero (RN-02) -> violates check constraint "ck_detalle_cantidad":
--   INSERT INTO detalle_pedido (id_pedido, id_producto, cantidad, precio_aplicado) VALUES (1, 5, 0, 5);
-- RN-10 delivery sin cliente ni dirección -> violates check constraint "ck_pedido_delivery":
--   INSERT INTO pedido (modalidad, id_usuario) VALUES ('DELIVERY', 2);
