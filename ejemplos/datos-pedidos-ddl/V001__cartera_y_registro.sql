-- Versión: 1.0.0
-- Fecha: 2026-11-22 10:30 +01:00
-- Función: crea las tablas propias de la consulta de pedidos (ejemplo de ejemplos/datos-pedidos.md).

CREATE TABLE comercial (
    comercial_id        NUMBER(12) GENERATED ALWAYS AS IDENTITY,
    cuenta_corporativa  VARCHAR2(64 CHAR)  NOT NULL,
    nombre              VARCHAR2(120 CHAR) NOT NULL,
    CONSTRAINT pk_comercial PRIMARY KEY (comercial_id),
    CONSTRAINT uk_comercial_cuenta UNIQUE (cuenta_corporativa)
);

CREATE TABLE asignacion_cartera (
    asignacion_id  NUMBER(12) GENERATED ALWAYS AS IDENTITY,
    comercial_id   NUMBER(12) NOT NULL,
    cliente_id     NUMBER(12) NOT NULL,
    vigente_desde  DATE       NOT NULL,
    vigente_hasta  DATE,
    CONSTRAINT pk_asignacion_cartera PRIMARY KEY (asignacion_id),
    CONSTRAINT fk_asignacion_cartera_comercial FOREIGN KEY (comercial_id) REFERENCES comercial (comercial_id),
    CONSTRAINT ck_asignacion_cartera_fechas CHECK (vigente_hasta IS NULL OR vigente_hasta > vigente_desde)
);
CREATE INDEX ix_asignacion_cartera_com ON asignacion_cartera (comercial_id, cliente_id, vigente_desde);
CREATE INDEX ix_asignacion_cartera_cli ON asignacion_cartera (cliente_id);

CREATE TABLE registro_acceso (
    registro_id   NUMBER(15) GENERATED ALWAYS AS IDENTITY,
    comercial_id  NUMBER(12)              NOT NULL,
    pedido_num    VARCHAR2(10 CHAR)       NOT NULL,
    resultado     VARCHAR2(12 CHAR)       NOT NULL,
    ocurrido_en   TIMESTAMP               DEFAULT SYS_EXTRACT_UTC(SYSTIMESTAMP) NOT NULL,
    CONSTRAINT pk_registro_acceso PRIMARY KEY (registro_id),
    CONSTRAINT fk_registro_acceso_comercial FOREIGN KEY (comercial_id) REFERENCES comercial (comercial_id),
    CONSTRAINT ck_registro_acceso_resultado CHECK (resultado IN ('mostrado', 'denegado', 'no_existe'))
)
PARTITION BY RANGE (ocurrido_en) INTERVAL (NUMTOYMINTERVAL(1, 'MONTH'))
    (PARTITION p_inicio VALUES LESS THAN (TIMESTAMP '2026-01-01 00:00:00'));
CREATE INDEX ix_registro_acceso_com_fecha ON registro_acceso (comercial_id, ocurrido_en) LOCAL;
