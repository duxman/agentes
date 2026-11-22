-- DDL de referencia del sistema de ventas (existente, no lo cambia este proyecto). Fuera del estándar a propósito:
-- se usa como ejemplo de --heredado, donde lo que no cumple sale como NOTA y no como error.
CREATE TABLE CLIENTES (
    CLIENTE_ID   NUMBER(12) PRIMARY KEY,
    NIF          VARCHAR2(9),
    RAZON_SOCIAL VARCHAR2(200)
);
CREATE TABLE PEDIDOS (
    PEDIDO_ID  NUMBER(12) PRIMARY KEY,
    PEDIDO_NUM VARCHAR2(10) UNIQUE,
    CLIENTE_ID NUMBER(12) REFERENCES CLIENTES (CLIENTE_ID),
    ESTADO     VARCHAR2(20),
    IMPORTE    FLOAT,
    FECHA      DATE
);
