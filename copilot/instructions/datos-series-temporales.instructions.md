---
applyTo: "doc/datos/**"
name: "Datos: series temporales"
description: "Use when the data model stores time series (medidas de sensores, telemetría, métricas, lecturas de dispositivos ESP32, eventos con marca de tiempo): Oracle con particionado por intervalo, TimescaleDB e InfluxDB; identificador de serie, etiquetas y campos, cardinalidad, granularidad, datos tardíos y duplicados, particiones o bloques por tiempo, retención, agregados y reducción de resolución, compresión, consultas por intervalo y lo que añade el documento doc/datos/."
---

# Datos: series temporales

Complementa a `datos-modelado.instructions.md`. Una **serie temporal** es una secuencia de medidas con marca de tiempo de una misma fuente (un sensor, un dispositivo, un servicio): se escribe casi siempre al final, rara vez se modifica, se consulta por **intervalos de tiempo** y casi siempre **agregada** (media por hora, máximo por día). Si los datos se actualizan a menudo o se consultan por otra cosa que no es el tiempo, no es una serie temporal: es una tabla normal con una fecha.

## 1. Dónde guardarla

| Opción | Cuándo |
|---|---|
| **Oracle con particionado por intervalo** (`PARTITION BY RANGE (instante) INTERVAL (…)`) | Por defecto en la empresa: ya está, se une con el resto de datos, y las particiones se crean solas al llegar datos nuevos y se quitan enteras al caducar |
| **PostgreSQL + TimescaleDB** (hipertablas) | Si el proyecto usa PostgreSQL: bloques por tiempo automáticos, compresión por columnas, agregados continuos y políticas de retención |
| **InfluxDB 3** u otro motor especializado | Ingesta muy alta de métricas sin relación con datos de negocio; es un motor nuevo, así que es una dependencia que ratifica el usuario |
| DynamoDB o Cassandra con cubos de tiempo | Solo si el sistema ya vive ahí (`datos-nosql`, §3 y §4) |

## 2. El modelo de una serie

Cada punto tiene tres partes y se escriben así en el documento:

- **Instante:** en **UTC** (o con zona), con la **precisión** decidida (segundo, milisegundo). Se dice de dónde sale: el reloj del dispositivo o el momento de llegada. En un ESP32 sin hora fiable, se guardan **las dos** (`medido_en` y `recibido_en`) y se documenta cuál manda.
- **Identificador de serie** (dimensiones, *tags* en InfluxDB): qué fuente es (`dispositivo_id`, `sensor`, `ubicacion`). Pocas, estables y por las que se filtra o agrupa.
- **Valores** (*fields*): las medidas, numéricas y con la **unidad en el nombre** (`temperatura_c`, `consumo_w`).

Reglas:

- **Los metadatos de la fuente** (nombre del dispositivo, cliente, instalación, modelo) van en una **tabla de dimensión relacional** (`dispositivo`) referenciada por el identificador; no se repiten en cada punto.
- **Cardinalidad de series = producto de los valores distintos de cada dimensión.** Se estima en el documento (por ejemplo, 500 dispositivos × 4 sensores = 2 000 series). Nunca va como dimensión un valor casi único (un identificador de petición, una marca de tiempo, un *hash*, un texto libre): dispara el número de series. Eso es un valor, no una dimensión.
- **Formato largo o ancho:** ancho (una fila con todas las medidas del instante) si llegan juntas y se consultan juntas; largo (una fila por medida) si cada sensor llega a su ritmo. En formato ancho se evitan las columnas casi siempre vacías.
- **Clave natural** `(identificador de serie, instante)`, declarada única: así un reenvío del mismo punto no duplica (**idempotencia**). Si el dispositivo puede repetir instante con valores distintos, se decide cuál gana (el último, el primero) y se escribe en una DM-n.

## 3. Ingesta: ritmo, datos tardíos y huecos

- **Ritmo:** puntos por segundo hoy y a diez veces. Con eso se dimensionan las particiones y los índices.
- **Datos tardíos o desordenados** (el dispositivo estuvo sin red y envía el lote atrasado): se dice hasta cuánto atraso se aceptan y qué pasa con los agregados ya calculados de ese periodo (se recalculan).
- **Huecos:** un periodo sin datos es información (dispositivo caído). Las consultas de agregados lo muestran como hueco, no lo rellenan sin decirlo.
- Escritura por **lotes**, no punto a punto, si el ritmo es alto.

## 4. Particiones o bloques por tiempo

- El tamaño del intervalo de partición (Oracle) o de bloque (*chunk*, TimescaleDB) se elige para que **la partición más reciente, con sus índices, quepa en memoria** y que el número total de particiones siga siendo manejable. Como orientación: por día si entran millones de puntos al día; por mes si son miles. Se calcula y se escribe.
- La **retención y la compresión actúan por partición entera**: un intervalo demasiado grande hace que se conserven datos de más; uno demasiado pequeño multiplica las particiones.
- Índices **locales** a la partición, empezando por el identificador de serie y después el instante (descendente si se pide lo más reciente). No hace falta un índice solo por el instante: lo cubre la poda de particiones.

## 5. Retención, agregados y reducción de resolución

Se decide por escrito, con el análisis (sin dato, es una PD-n):

- **Retención del dato crudo** (por ejemplo, 90 días).
- **Agregados** (media, mínimo, máximo, recuento por hora y por día) que se conservan **más tiempo** que el crudo (por ejemplo, horarios dos años, diarios para siempre). En Oracle, vistas materializadas o tablas de resumen por partición; en TimescaleDB, agregados continuos, que pueden encadenarse (de hora a día a mes).
- La retención del crudo debe ser **más larga que la ventana de recálculo** de los agregados: si se borra antes, el recálculo ve el hueco y puede vaciar el agregado.
- **Borrar = quitar particiones** (`DROP PARTITION` en Oracle, política de retención en TimescaleDB), nunca `DELETE` masivos. Es una operación de datos irreversible: la orden se autoriza (el arnés pregunta).
- **Compresión** de las particiones que ya no reciben escrituras, si el motor la tiene; se dice a partir de qué antigüedad.

## 6. Consultas

- Siempre **acotadas en el tiempo** y con intervalo **semiabierto** (`>= inicio AND < fin`). Una consulta sin límite de tiempo sobre una serie es un error.
- Las pantallas y los informes leen el **agregado** de la resolución que muestran, no el crudo: una gráfica de un año no pide treinta millones de puntos.
- Agrupación por cubos de tiempo (`TRUNC(instante, 'HH24')` en Oracle, `time_bucket` en TimescaleDB) en UTC, y se convierte a la hora local al mostrar. Ojo con los días de cambio de hora: un día local puede tener 23 o 25 horas.
- «Último valor de cada dispositivo» es un patrón de acceso frecuente: se resuelve con índice por `(dispositivo, instante DESC)` o con una tabla de último estado que se actualiza al ingerir; se decide (DM-n).

## 7. Lo que añade el documento `doc/datos/`

Si el **Almacén** incluye `series temporales`, el documento lleva `## Series temporales` con estas líneas (el validador las exige):

```markdown
## Series temporales
- Serie: <qué fuente> · Identificador: <dimensiones> · Valores: <medidas con unidad>
- Instante: <UTC o zona> · Precisión: <segundo | milisegundo> · Origen del reloj: <dispositivo | llegada | ambos>
- Granularidad: <cada cuánto llega un punto por serie>
- Ritmo de ingesta: <puntos/s hoy> · a 10×: <puntos/s>
- Cardinalidad: <n.º de series estimado y cómo se calcula>
- Particionado: <intervalo y por qué>
- Retención: crudo <periodo> · agregados <resoluciones y periodo>
- Agregados: <qué se calcula, con qué resolución y cómo se refresca>
- Datos tardíos: <atraso aceptado y recálculo>
- Duplicados: <clave natural y quién gana>
```

## 8. Fuentes de referencia

Consultadas el 2026-11-22.

- Oracle, elegir estrategia de particionado (rango e intervalo para fechas, ventana móvil): https://docs.oracle.com/en/database/oracle/oracle-database/21/vldbg/recommendations-partition-strategy.html
- Oracle, particionado para desarrolladores (AskTOM): https://asktom.oracle.com/partitioning-for-developers.htm
- TimescaleDB (Tiger Data), ciclo de vida del dato: agregados continuos, niveles y retención: https://www.tigerdata.com/docs/learn/data-lifecycle
- TimescaleDB, cómo elegir el intervalo de bloque: https://timescale.com/forum/t/choosing-the-right-chunk-time-interval-value-for-timescaledb-hypertables/116
- InfluxDB 3, recomendaciones de diseño de esquema (etiquetas y campos, esquemas anchos): https://docs.influxdata.com/influxdb3/core/write-data/best-practices/schema-design/
- InfluxDB 1.x, diseño de esquema y cardinalidad de series: https://docs.influxdata.com/influxdb/v1/concepts/schema_and_data_layout/
- Amazon DynamoDB, series temporales (en la lista de buenas prácticas): https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/BestPractices.html
