# Modelo de datos · consulta de pedidos para el equipo comercial

**Estado:** cuestionado
**Almacén:** relacional
**Motor y versión:** Oracle Database 19c (la de la empresa; «Plataformas y versiones» de la arquitectura)
**Origen:** ejemplos/analisis-empresarial-seguridad.md · ejemplos/diseno-pedidos.md
**Esquema:** mixto (cliente y pedido ya existen en el sistema de ventas; el resto es nuevo)
**Convención de nombres:** la de §7 de datos-modelado para lo nuevo; lo existente conserva la suya (mayúsculas y plural: `CLIENTES`, `PEDIDOS`)
**Versionado:** Liquibase, SQL formateado, `db/changelog/`, solo para las tablas nuevas (ejemplo en `ejemplos/datos-pedidos-liquibase/`)
**Adoptar versionado:** no (CLIENTES y PEDIDOS siguen como los despliega ventas)

## Elección del almacén

Relacional, en el Oracle de la empresa: los pedidos y las carteras ya viven ahí, la regla de visibilidad («el cliente está en la cartera del comercial el día de la consulta», RN-1) es una unión con una condición de fechas y el registro de accesos necesita integridad con el comercial. Alternativa descartada: guardar el registro de accesos en un almacén documental aparte; no lo pide ningún patrón (AC-3 son 100 escrituras por minuto como mucho) y añadiría un motor que mantener.

`cliente` y `pedido` son del sistema de ventas: la aplicación solo los lee. Se modelan para que el diagrama se entienda y para fijar los índices que necesita la consulta; sus tablas no las crea esta aplicación.

## Patrones de acceso

| ID | Consulta u operación | Frecuencia | Latencia objetivo | Volumen | Entidades |
|---|---|---|---|---|---|
| AC-1 | Un pedido por su número, si su cliente está hoy en la cartera del comercial | 100/min por usuario | < 300 ms | 1 fila | pedido, asignacion_cartera |
| AC-2 | Clientes que un comercial tiene hoy en cartera | 20/min | < 300 ms | hasta 400 | asignacion_cartera |
| AC-3 | Anotar cada consulta y cada acceso denegado | 100/min | < 50 ms | 1 fila | registro_acceso |
| AC-4 | Accesos de un comercial entre dos fechas (responsable) | 10/día | < 2 s | 50 por página | registro_acceso |

## Diagrama entidad-relación

```mermaid
erDiagram
    comercial ||--o{ asignacion_cartera : "tiene"
    cliente ||--o{ asignacion_cartera : "está en"
    cliente ||--o{ pedido : "realiza"
    comercial ||--o{ registro_acceso : "genera"
    comercial {
        number comercial_id PK
        varchar2 cuenta_corporativa UK
        varchar2 nombre
    }
    cliente {
        number cliente_id PK
        varchar2 nif UK
        varchar2 razon_social
    }
    asignacion_cartera {
        number asignacion_id PK
        number comercial_id FK
        number cliente_id FK
        date vigente_desde
        date vigente_hasta "nulo = vigente"
    }
    pedido {
        number pedido_id PK
        varchar2 pedido_num UK "diez cifras"
        number cliente_id FK
        varchar2 estado
        timestamp creado_en
    }
    registro_acceso {
        number registro_id PK
        number comercial_id FK
        varchar2 pedido_num
        varchar2 resultado
        timestamp ocurrido_en
    }
```

## Esquema existente

`CLIENTES` y `PEDIDOS` son del sistema de ventas y **no se cambian**: ni nombres, ni tipos, ni restricciones. La aplicación solo los lee, a través de vistas. En el documento se llaman `cliente` y `pedido` para leer mejor el diagrama; en la base son `VENTAS.CLIENTES` y `VENTAS.PEDIDOS`. Su DDL de referencia está en `ejemplos/datos-pedidos-ddl/heredado/` y no está versionado por este proyecto (la línea base, si se quisiera, la haría ventas).

Observaciones (no se arreglan; solo se tienen en cuenta):
- `PEDIDOS.IMPORTE` es `FLOAT`: la aplicación no lo muestra ni calcula con él.
- `PEDIDOS` no tiene índice por `CLIENTE_ID` (PD-1).

## Entidades

### EN-1 · comercial
Persona de la empresa que consulta pedidos. Origen: actores del análisis.
| Atributo | Tipo | Nulo | Clave | Regla o dominio | Clasificación |
|---|---|---|---|---|---|
| comercial_id | NUMBER(12) identidad | no | PK | | interno |
| cuenta_corporativa | VARCHAR2(64 CHAR) | no | UK | la del directorio de la empresa | personal |
| nombre | VARCHAR2(120 CHAR) | no | | | personal |

### EN-2 · cliente (existente)
Cliente del sistema de ventas (solo lectura). Origen: DE-1.
| Atributo | Tipo | Nulo | Clave | Regla o dominio | Clasificación |
|---|---|---|---|---|---|
| cliente_id | NUMBER(12) | no | PK | | interno |
| nif | VARCHAR2(9 CHAR) | no | UK | formato NIF | confidencial |
| razon_social | VARCHAR2(200 CHAR) | no | | | interno |

### EN-3 · asignacion_cartera
Un cliente está en la cartera de un comercial durante un periodo. Resuelve la relación N:M entre comercial y cliente, con historia (RN-1). Origen: RN-1.
| Atributo | Tipo | Nulo | Clave | Regla o dominio | Clasificación |
|---|---|---|---|---|---|
| asignacion_id | NUMBER(12) identidad | no | PK | | interno |
| comercial_id | NUMBER(12) | no | FK | | interno |
| cliente_id | NUMBER(12) | no | FK | | interno |
| vigente_desde | DATE | no | | sin hora | interno |
| vigente_hasta | DATE | sí | | nulo = vigente; > vigente_desde | interno |

### EN-4 · pedido (existente)
Pedido del sistema de ventas (solo lectura). Origen: DE-2.
| Atributo | Tipo | Nulo | Clave | Regla o dominio | Clasificación |
|---|---|---|---|---|---|
| pedido_id | NUMBER(12) | no | PK | | interno |
| pedido_num | VARCHAR2(10 CHAR) | no | UK | diez cifras (RN-2) | interno |
| cliente_id | NUMBER(12) | no | FK | | interno |
| estado | VARCHAR2(20 CHAR) | no | | lista del sistema de ventas | interno |
| importe_total | FLOAT (columna IMPORTE) | no | | | confidencial |
| creado_en | TIMESTAMP WITH TIME ZONE | no | | | interno |

### EN-5 · registro_acceso
Quién consultó qué, cuándo y con qué resultado; se guarda doce meses. Origen: RNF de auditoría.
| Atributo | Tipo | Nulo | Clave | Regla o dominio | Clasificación |
|---|---|---|---|---|---|
| registro_id | NUMBER(15) identidad | no | PK | | interno |
| comercial_id | NUMBER(12) | no | FK | | interno |
| pedido_num | VARCHAR2(10 CHAR) | no | | lo que se pidió, exista o no | interno |
| resultado | VARCHAR2(12 CHAR) | no | | CHECK: mostrado, denegado, no_existe | interno |
| ocurrido_en | TIMESTAMP | no | | en UTC; clave de partición (DM-2) | interno |

## Relaciones

| ID | De | A | Cardinalidad | Identificadora | Al borrar | Verbo |
|---|---|---|---|---|---|---|
| RE-1 | comercial | asignacion_cartera | 1:N | no | restringir | tiene |
| RE-2 | cliente | asignacion_cartera | 1:N | no | restringir | está en |
| RE-3 | cliente | pedido | 1:N | no | restringir | realiza |
| RE-4 | comercial | registro_acceso | 1:N | no | restringir | genera |

## Índices

| ID | Tabla | Columnas | Tipo | Justifica |
|---|---|---|---|---|
| IX-1 | asignacion_cartera | comercial_id, cliente_id, vigente_desde | normal | AC-1, AC-2, FK de RE-1 |
| IX-2 | asignacion_cartera | cliente_id | normal | FK de RE-2 (AC-1 desde el pedido) |
| IX-3 | registro_acceso | comercial_id, ocurrido_en | normal | AC-4, FK de RE-4 |

`pedido_num` ya tiene índice por su clave única (AC-1). El índice de `pedido.cliente_id` es del sistema de ventas; se comprueba que existe (PD-1).

## Normalización

Tercera forma normal. `registro_acceso.pedido_num` guarda el número pedido tal cual, sin clave foránea a `pedido`, a propósito: hay que anotar también los números que no existen (DM-1).

## Volumen y retención

| Entidad | Filas hoy | Filas/año | Retención | Particionado |
|---|---|---|---|---|
| asignacion_cartera | 12 000 | +3 000 | indefinida (historia de carteras) | no |
| registro_acceso | 0 | ~2 000 000 | 12 meses | por intervalo mensual de ocurrido_en (DM-2) |

## Seguridad y privacidad

- `cuenta_corporativa` y `nombre` (personal): solo los ve el responsable comercial en AC-4; enmascarados en entornos de prueba.
- `nif` e `importe_total` (confidencial): la aplicación no los muestra ni los anota en el registro.
- Aislamiento: la visibilidad sale de `asignacion_cartera` con el comercial de la sesión, nunca de un dato que envíe la pantalla.
- Usuario de la aplicación: `SELECT` sobre las vistas de pedido, cliente y cartera; `INSERT` y `SELECT` sobre `registro_acceso`; sin DDL ni `DELETE`.

## Migración

- Migración de datos: no
- Cambios en tablas existentes: ninguno

Tres tablas nuevas, `comercial`, `asignacion_cartera` y `registro_acceso`, en changesets de Liquibase de la versión 1.0.0 (uno por tabla y uno por índice). No se toca `CLIENTES` ni `PEDIDOS`. La carga de las carteras desde ventas, si un día se pide, sería una migración de datos aparte con la etiqueta `migracion-datos` y su autorización. Vuelta atrás: quitar las tres tablas mientras no haya datos de producción. La purga mensual de `registro_acceso` quita la partición de hace trece meses (DM-2) y la autoriza el usuario la primera vez.

## Decisiones

| ID | Decisión | Alternativa descartada | Motivo | Reversible |
|---|---|---|---|---|
| DM-1 | `registro_acceso.pedido_num` sin clave foránea | FK a `pedido` | hay que anotar números inexistentes (AC-3) | sí |
| DM-2 | `registro_acceso` particionado por mes | `DELETE` mensual | purgar doce meses quitando una partición, sin bloquear la tabla (AC-3) | sí |

## Preguntas abiertas

| ID | Pregunta | Propuesta por defecto |
|---|---|---|
| PD-1 | ¿Existe en el sistema de ventas un índice por `pedido.cliente_id`? | Pedirlo a ventas si no existe |
