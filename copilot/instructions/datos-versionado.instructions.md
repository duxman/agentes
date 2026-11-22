---
applyTo: "db/**, **/changelog*.xml, **/changelog*.yaml, **/changelog*.yml, **/changelog*.sql, **/liquibase*.properties, **/flyway*.conf, **/migrations/**, doc/datos/**"
name: "Datos: versionado del esquema con Liquibase"
description: "Use when writing, reviewing or running database migrations or, only on explicit user request, starting to version an existing database: adoptar el versionado solo por petición expresa, línea base de solo estructura con tools/linea_base.py, versionado del esquema con Liquibase (changelog maestro, changesets atómicos con id y autor, nunca editar uno aplicado, rollback explícito, precondiciones, contextos y etiquetas, tags por versión, update-sql para revisar), adopción de una base de datos existente sin cambiarla (generate-changelog y changelog-sync), migraciones de datos solo con autorización, SQLcl lb y Flyway; validado por check_modelo_datos.py --liquibase."
---

# Datos: versionado del esquema con Liquibase

**Adoptar el versionado es solo por petición expresa del usuario** (decisión del 2026-11-22). Un proyecto que ya existe y no usa Liquibase ni otra herramienta **sigue trabajando como hasta ahora** (sus scripts, su forma de desplegar): no se le introduce Liquibase, no se le genera línea base, no se le añade el starter de Spring ni se reorganiza `db/`, porque puede romper lo que ya funciona. Se activa solo cuando el usuario lo pide, y queda escrito en el modelo con «**Adoptar versionado:** sí (petición del usuario, <fecha>)». Si un agente ve que convendría, lo dice una vez como propuesta en `necesito_del_usuario`; nunca lo convierte en tarea.

Donde ya hay versionado, o en un proyecto **nuevo**, todo cambio de esquema o de datos pasa por él. **Liquibase es la del equipo** si el proyecto no tiene otra (SQLcl Projects y `lb` de SQLcl usan Liquibase por debajo; Flyway, al final). Lo propio de Oracle (estructura de `db/`, SQLcl Projects, puertas de calidad) sigue en `oracle-proyecto.instructions.md`; aquí va cómo se versiona en cualquier motor.

## 1. Las tres reglas que no se negocian

1. **La base de datos que ya existe no se cambia ni se reestructura**, aunque no siga el estándar (`datos-modelado`, §0). Lo nuevo se añade al lado, con la forma de desplegar que el proyecto ya tenga; versionarla con Liquibase, solo si el usuario lo pide (arriba).
2. **Migrar datos (copiar, transformar, rellenar, borrar filas) solo con autorización expresa del usuario**, cambio a cambio. Los cambios de datos van en changesets propios, marcados, y **no se ejecutan por defecto**.
3. **Ninguna orden de Liquibase ni de Flyway se ejecuta sin preguntar** (el arnés lo impone), y solo contra **desarrollo**. Producción la despliega el usuario. `drop-all` y `flyway clean` están prohibidos.

## 2. Estructura

Si el proyecto ya tiene estructura de changelogs, manda la suya. Si no, esta:

```
db/changelog/
  changelog-maestro.xml         solo incluye, en orden, los de cada versión
  1.0.0/
    changelog.xml               incluye los archivos de esta versión, en orden
    001-esquema-cartera.xml
    002-indices-cartera.xml
    003-datos-carga-inicial.xml   cambios de datos: etiqueta migracion-datos
  1.1.0/
    changelog.xml
  base/                         línea base de una base existente (§5)
```

- El maestro **solo añade** `include` al final; nunca se reordena ni se quita uno.
- Formato: XML o SQL con formato de Liquibase (`--liquibase formatted sql`). Uno de los dos en todo el proyecto. El SQL formateado se lee mejor; el XML da rollback automático en más cambios.
- Cada versión del producto (SemVer de `version.py`) cierra con un **tag** (`tagDatabase`) para poder volver a ella.

## 3. Changesets

- **Un changeset, un cambio lógico**: una tabla, una columna, un índice, una restricción. Así, si falla, falla solo eso y su rollback es claro.
- **`id` y `author` siempre**, y la pareja única en todo el proyecto. Id legible y ordenado: `1.0.0-001-crear-asignacion-cartera`. Autor: el rol o la persona (`programador-oracle`).
- **Un changeset aplicado no se edita nunca.** Liquibase guarda su suma de comprobación y fallará; y peor, cada entorno quedaría distinto. Para corregir, otro changeset. `clear-checksums` y `validCheckSum` no se usan para tapar una edición.
- **`runOnChange="true"` solo para código reaplicable** (`CREATE OR REPLACE` de vistas, paquetes, funciones), cada objeto en su archivo. Nunca en tablas ni en datos.
- **Rollback explícito en todo changeset** que Liquibase no sabe deshacer solo: `sql`, `sqlFile`, `insert`, `update`, `delete`, `loadData`, `dropTable`, `dropColumn`, `modifyDataType`, `renameColumn`… Si no se puede deshacer (un borrado de datos), el rollback lo dice (`<rollback><comment>irreversible: restaurar de la copia …</comment></rollback>`) y el changeset va precedido de su copia.
- **Precondiciones** para no romper lo que hay: `tableExists`, `columnExists`, `indexExists`, `sqlCheck`. En una base existente, `onFail="MARK_RAN"` solo cuando el objeto ya está como debe; si no, `HALT`.
- `comment` en cada changeset: qué hace y de qué decisión sale (EN-n, DM-n, T-n).
- Transacción: los cambios de DDL de Oracle confirman solos; por eso, un cambio por changeset. `failOnError` y `runInTransaction` se dejan por defecto salvo motivo escrito.

## 4. Cambios de datos: separados, marcados y autorizados

- Todo changeset que toca filas (`insert`, `update`, `delete`, `loadData`, `loadUpdateData`, o `sql` con `INSERT`, `UPDATE`, `DELETE` o `MERGE`) lleva la **etiqueta `migracion-datos`** (`labels="migracion-datos"`) y, si el proyecto usa contextos, el contexto de su entorno.
- La orden normal de despliegue **excluye** esa etiqueta: `liquibase update --label-filter="!migracion-datos"`. Los cambios de datos se lanzan aparte, **cada vez con autorización del usuario**, con su propia orden: `liquibase update --label-filter="migracion-datos"`, y antes `update-sql` para que vea exactamente qué SQL se va a ejecutar.
- Los datos de referencia fijos (catálogos, estados) son cambios de datos también: misma etiqueta.
- Una migración de datos dice en el documento del modelo (§14 de `datos-modelado`) qué filas toca, cuántas, cómo se comprueba el resultado y cómo se vuelve atrás; si borra o transforma, con **copia previa** (tabla de respaldo o exportación) escrita como changeset anterior.
- Lotes grandes: por tramos, con su recuento antes y después, nunca una sola sentencia sin límite sobre millones de filas.

## 5. Adoptar una base de datos existente sin cambiarla: la línea base, solo estructura

**Solo cuando el usuario lo pide expresamente** para ese proyecto y ese esquema (nunca porque falte el versionado, ni como paso de una fase que no lo pide). Entonces se empieza con una **línea base**: el changelog de su
estructura tal como está, anotado como ya aplicado. **No cambia nada en la base y no lleva datos.** Lo guía
`tools/linea_base.py`, que no conecta con la base: prepara las órdenes y revisa lo que genera Liquibase.

1. **Plan:** `py -3 tools/linea_base.py plan --esquema <ESQUEMA> [--sqlcl] [--salida doc/datos/linea-base-<esquema>.md]` escribe los pasos con las órdenes exactas.
2. **Generar** contra **desarrollo**: `liquibase generate-changelog` con `--diff-types=tables,columns,primarykeys,uniqueconstraints,foreignkeys,indexes,views,sequences` (nunca `data`, nunca `--data-output-directory`), `--schemas`, `--author=linea-base` y `--label-filter=linea-base`. Lo autoriza el usuario.
3. **Comprobar** (no escribe): `py -3 tools/linea_base.py comprobar db/changelog/base/linea-base.xml` falla si hay cambios de datos, CSV de datos o cambios que quitan algo, y recuerda lo que queda fuera. Se revisa, **no se «arregla»**: nombres, tipos y faltas del estándar se quedan como están.
4. **Marcar**, antes de sincronizar: `py -3 tools/linea_base.py marcar … --peticion "<quién lo pidió y cuándo>"` (sin `--peticion` no marca) pone etiqueta y autor `linea-base`, un id estable y una precondición `onFail="MARK_RAN"` (si la tabla, vista, índice, secuencia o clave ya existe, se da por ejecutado en vez de fallar o recrearlo) y crea el changelog maestro con la línea base como primer `include`. Es repetible.
5. **Sincronizar** cada entorno, desarrollo primero: `liquibase changelog-sync-sql --label-filter=linea-base` para leer el SQL (solo debe escribir en `DATABASECHANGELOG`) y después `liquibase changelog-sync --label-filter=linea-base`. Lo autoriza el usuario; en los demás entornos lo lanza él.
6. A partir de ahí, solo se **añaden** changesets nuevos detrás de la línea base. La línea base no se edita. `diff-changelog` sirve para ver diferencias entre entornos, nunca para aplicar a ciegas lo que salga.

**Queda fuera de la línea base:** los datos (siempre); procedimientos, funciones, paquetes y disparadores (en Liquibase Community no entran en `generate-changelog`; se versionan después como código reaplicable, un archivo por objeto con `runOnChange`, sin cambiar lo que hay); permisos, sinónimos, tablespaces y particiones, que se revisan a mano. Si distintos entornos tienen estructuras distintas, la línea base se genera del de desarrollo y las diferencias se anotan como PD-n: no se igualan sin decisión del usuario.

## 6. Antes de ejecutar

- `liquibase validate` (estructura y sumas) y `liquibase update-sql` (el SQL exacto que se ejecutaría) se proponen primero; el usuario revisa el SQL.
- `liquibase status` dice qué falta por aplicar.
- Credenciales nunca en `liquibase.properties` del repositorio ni en la orden: variables de entorno o el almacén de la empresa (el arnés bloquea secretos).
- `rollback-count`, `rollback <tag>` y `rollback-to-date` son cambios de estado: se preguntan como `update`.

## 7. SQLcl, Spring y Flyway

- **Spring Boot con el starter de Liquibase:** aplica el changelog al arrancar la aplicación, así que arrancar es desplegar. Por eso: `spring.liquibase.label-filter=!migracion-datos` siempre, y en los entornos que no son de desarrollo `spring.liquibase.enabled=false` (despliega el usuario) salvo decisión suya escrita. Hibernate no toca el esquema: `ddl-auto` en `validate` o `none`.

- **SQLcl:** `lb update`, `lb rollback`, `lb generate-schema`, o `project stage/release/deploy` si el proyecto usa SQLcl Projects (`oracle-proyecto`). Las mismas reglas: changesets atómicos, rollback, datos con etiqueta y autorización.
- **Flyway** (si el proyecto ya lo usa): versionadas `V<versión>__<descripción>.sql` que nunca se editan, repetibles `R__<objeto>.sql` solo para código reaplicable, `baseline` para adoptar una base existente, y los cambios de datos en versionadas propias, autorizadas una a una. `flyway clean` prohibido; `repair` solo lo decide el usuario.

## 8. Lo que comprueba el validador

`py -3 tools/check_modelo_datos.py --liquibase db/changelog/` revisa changelogs XML y SQL formateado:

`py -3 tools/linea_base.py comprobar <linea-base.xml>` revisa además que la línea base sea solo estructura (§5).

- ERROR: changeset sin `id` o sin `author`; pareja `id`/`author` repetida; cambio sin rollback automático y sin `rollback`; cambio de datos sin la etiqueta `migracion-datos`; `dropAll`.
- AVISO: más de un cambio en un changeset; `runOnChange` en algo que no es código reaplicable; `dropTable` o `dropColumn`; YAML o JSON (no se revisan).

## 9. Fuentes de referencia

Consultadas el 2026-11-22.

- Liquibase, buenas prácticas (estructura por versión, changelog raíz, un cambio por changeset): https://docs.liquibase.com/concepts/bestpractices.html
- Liquibase, etiquetas y `--label-filter`: https://docs.liquibase.com/concepts/labels.html
- Liquibase, contextos y `--context-filter`: https://docs.liquibase.com/concepts/contexts.html
- Liquibase, generar el changelog de una base existente y `changelog-sync`: https://docs.liquibase.com/workflows/liquibase-community/migrate-with-sql.html
- Liquibase, `generate-changelog`: https://docs.liquibase.com/commands/snapshot/generate-changelog.html
- Oracle SQLcl 26.1, órdenes de Liquibase (`lb`): https://docs.oracle.com/en/database/oracle/sql-developer-command-line/26.1/sqcug/liquibase.html
- Flyway, migraciones versionadas, repetibles y de deshacer: https://documentation.red-gate.com/fd/migrations-271585107.html
- Flyway, migraciones de línea base: https://documentation.red-gate.com/fd/baseline-migrations-273973336.html
