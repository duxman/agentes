# Modelo de datos · telemetría de los controladores de riego

**Estado:** borrador
**Almacén:** relacional, series temporales
**Motor y versión:** Oracle Database 19c (la de la empresa)
**Origen:** ejemplos/diseno-riego.md
**Esquema:** nuevo
**Convención de nombres:** la de §7 de datos-modelado
**Versionado:** Liquibase, SQL formateado, `db/changelog/`

## Elección del almacén

Oracle con particionado por intervalo diario: los controladores ESP32 envían una lectura por minuto, se consulta siempre por dispositivo y por intervalo, y se agrega por hora. El volumen (AC-1: unos 720 000 puntos al día a diez veces) cabe sin problema y se une con la tabla de dispositivos. Alternativa descartada: InfluxDB; sería un motor nuevo y ningún patrón de acceso lo necesita.

## Patrones de acceso

| ID | Consulta u operación | Frecuencia | Latencia objetivo | Volumen | Entidades |
|---|---|---|---|---|---|
| AC-1 | Insertar el lote de lecturas de un dispositivo | 50 lotes/min | < 100 ms | 1 a 60 puntos | lectura |
| AC-2 | Última lectura de cada dispositivo de una instalación | 30/min | < 300 ms | hasta 50 | lectura |
| AC-3 | Media y máximo por hora de un dispositivo en un intervalo | 10/min | < 1 s | hasta 720 | lectura_hora |

## Diagrama entidad-relación

```mermaid
erDiagram
    dispositivo ||--o{ lectura : "mide"
    dispositivo ||--o{ lectura_hora : "resume"
    dispositivo {
        number dispositivo_id PK
        varchar2 mac UK
        varchar2 instalacion_cod
    }
    lectura {
        number dispositivo_id PK, FK
        timestamp medido_en PK "UTC"
        timestamp recibido_en "UTC"
        number humedad_pct
        number caudal_lmin
    }
    lectura_hora {
        number dispositivo_id PK, FK
        timestamp hora PK "UTC, truncada"
        number humedad_media_pct
        number caudal_max_lmin
        number puntos
    }
```

## Entidades

### EN-1 · dispositivo
Controlador de riego con su instalación (dimensión de la serie).
| Atributo | Tipo | Nulo | Clave | Regla o dominio | Clasificación |
|---|---|---|---|---|---|
| dispositivo_id | NUMBER(9) identidad | no | PK | | interno |
| mac | VARCHAR2(17 CHAR) | no | UK | formato AA:BB:CC:DD:EE:FF | interno |
| instalacion_cod | VARCHAR2(20 CHAR) | no | | | interno |

### EN-2 · lectura
Punto de la serie: una lectura por minuto y dispositivo.
| Atributo | Tipo | Nulo | Clave | Regla o dominio | Clasificación |
|---|---|---|---|---|---|
| dispositivo_id | NUMBER(9) | no | PK, FK | | interno |
| medido_en | TIMESTAMP | no | PK | UTC, del reloj del dispositivo | interno |
| recibido_en | TIMESTAMP | no | | UTC, de llegada | interno |
| humedad_pct | NUMBER(5,2) | sí | | 0 a 100 | interno |
| caudal_lmin | NUMBER(7,2) | sí | | ≥ 0 | interno |

### EN-3 · lectura_hora
Agregado horario de las lecturas, para pantallas e informes.
| Atributo | Tipo | Nulo | Clave | Regla o dominio | Clasificación |
|---|---|---|---|---|---|
| dispositivo_id | NUMBER(9) | no | PK, FK | | interno |
| hora | TIMESTAMP | no | PK | UTC truncada a la hora | interno |
| humedad_media_pct | NUMBER(5,2) | sí | | | interno |
| caudal_max_lmin | NUMBER(7,2) | sí | | | interno |
| puntos | NUMBER(4) | no | | 0 a 60; menos de 60 = hueco | interno |

## Relaciones

| ID | De | A | Cardinalidad | Identificadora | Al borrar | Verbo |
|---|---|---|---|---|---|---|
| RE-1 | dispositivo | lectura | 1:N | sí | restringir | mide |
| RE-2 | dispositivo | lectura_hora | 1:N | sí | restringir | resume |

## Índices

| ID | Tabla | Columnas | Tipo | Justifica |
|---|---|---|---|---|
| IX-1 | lectura | dispositivo_id, medido_en DESC | clave primaria, local | AC-1 (duplicados), AC-2 |
| IX-2 | lectura_hora | dispositivo_id, hora | clave primaria | AC-3 |

## Normalización

Tercera forma normal. `lectura_hora` es un agregado calculado de `lectura` (DM-1).

## Volumen y retención

| Entidad | Filas hoy | Filas/año | Retención | Particionado |
|---|---|---|---|---|
| lectura | 0 | ~26 000 000 | 90 días | intervalo diario de medido_en |
| lectura_hora | 0 | ~440 000 | 2 años | intervalo mensual de hora |

## Series temporales

- Serie: un controlador de riego · Identificador: dispositivo_id · Valores: humedad_pct, caudal_lmin
- Instante: UTC · Precisión: segundo · Origen del reloj: ambos (medido_en manda; recibido_en para detectar relojes desajustados)
- Granularidad: un punto por minuto y dispositivo
- Ritmo de ingesta: ~1 punto/s hoy (50 dispositivos) · a 10×: ~8 puntos/s
- Cardinalidad: 50 series hoy (una por dispositivo), 500 a diez veces
- Particionado: diario en lectura, para quitar un día entero al caducar y que el día en curso quepa en memoria
- Retención: crudo 90 días · agregados horarios 2 años
- Agregados: media y máximo por hora en lectura_hora, refrescados cada hora y recalculados si llegan datos tardíos
- Datos tardíos: se aceptan hasta 48 horas de atraso; recalculan su hora
- Duplicados: clave (dispositivo_id, medido_en); gana el primero que llega (DM-2)

## Seguridad y privacidad

Sin datos personales. El usuario de ingesta solo tiene `INSERT` sobre `lectura`; el de consulta, `SELECT` sobre `lectura_hora` y la vista de última lectura.

## Migración

- Migración de datos: no

Esquema nuevo, en changesets de Liquibase. La purga diaria quita la partición de hace 91 días; la autoriza el usuario la primera vez.

## Decisiones

| ID | Decisión | Alternativa descartada | Motivo | Reversible |
|---|---|---|---|---|
| DM-1 | Tabla de agregados horarios | Calcular al vuelo desde lectura | AC-3 leería hasta 43 200 puntos por consulta | sí |
| DM-2 | Ante un duplicado gana el primero (se ignora el reenvío) | Sobrescribir con el último | los reenvíos del ESP32 repiten la misma lectura (AC-1) | sí |

## Preguntas abiertas

| ID | Pregunta | Propuesta por defecto |
|---|---|---|
| PD-1 | ¿90 días de dato crudo bastan para las reclamaciones de los clientes? | 90 días |
