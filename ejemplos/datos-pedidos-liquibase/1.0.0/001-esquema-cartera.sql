--liquibase formatted sql

--changeset programador-oracle:1.0.0-001-crear-comercial
--comment: EN-1 de ejemplos/datos-pedidos.md
CREATE TABLE comercial (
    comercial_id        NUMBER(12) GENERATED ALWAYS AS IDENTITY,
    cuenta_corporativa  VARCHAR2(64 CHAR)  NOT NULL,
    nombre              VARCHAR2(120 CHAR) NOT NULL,
    CONSTRAINT pk_comercial PRIMARY KEY (comercial_id),
    CONSTRAINT uk_comercial_cuenta UNIQUE (cuenta_corporativa)
);
--rollback DROP TABLE comercial;

--changeset programador-oracle:1.0.0-002-crear-asignacion-cartera
--comment: EN-3, RE-1
--preconditions onFail:HALT
--precondition-sql-check expectedResult:0 SELECT COUNT(*) FROM user_tables WHERE table_name = 'ASIGNACION_CARTERA'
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
--rollback DROP TABLE asignacion_cartera;

--changeset programador-oracle:1.0.0-003-indice-asignacion-comercial
--comment: IX-1 (AC-1, AC-2)
CREATE INDEX ix_asignacion_cartera_com ON asignacion_cartera (comercial_id, cliente_id, vigente_desde);
--rollback DROP INDEX ix_asignacion_cartera_com;
