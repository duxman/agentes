---
applyTo: "doc/datos/**, db/**, **/*.sql, **/migrations/**, **/changelog*.xml"
name: "Datos: modelado y diseño de bases de datos"
description: "Use when designing, reviewing or changing a data model or a database schema: la base de datos existente manda y no se reestructura, elección del almacén (relacional, documental, clave-valor, columnar, grafo, series temporales), modelo conceptual, lógico y físico, diagrama entidad-relación en notación de pata de gallo con Mermaid, claves, normalización hasta 3FN, nombres, tipos, integridad, índices justificados por patrones de acceso, volumen y retención, privacidad, migraciones y el documento doc/datos/ que valida check_modelo_datos.py."
---

# Datos: modelado y diseño de bases de datos

Cómo se diseña un modelo de datos en este equipo. Lo escribe el **Experto en bases de datos** en `doc/datos/<nombre>.md`; lo construyen los programadores (Oracle, Java, Python…) con sus migraciones. Una regla vive en un solo sitio: lo propio de NoSQL está en `datos-nosql.instructions.md` y lo de series temporales en `datos-series-temporales.instructions.md`; lo de Oracle que no es modelado (estructura del repositorio, SQLcl, Liquibase, versiones) sigue en `oracle-proyecto.instructions.md`.

## 0. Si ya hay una base de datos, manda la que hay

Decisión del usuario (2026-11-22): **una base de datos existente no se cambia ni se reestructura, aunque no siga este estándar.**

- Lo que existe se **documenta tal cual** (entidades marcadas `(existente)` en el documento, §14) y se respeta: sus nombres, tipos, claves, convención y faltas del estándar se quedan como están. No se renombra, no se normaliza, no se cambia un tipo, no se parte ni se une una tabla, no se «añade la PK que falta» ni las restricciones con nombre.
- Lo **nuevo** se añade al lado, siguiendo **la convención de la base existente** (no la de §7) para que el esquema siga siendo coherente; este estándar solo manda donde la base no tiene convención.
- Si lo nuevo necesita **tocar una tabla existente** (añadir una columna, un índice, una restricción), es una **decisión de modelo DM-n** con su motivo, la alternativa sin tocarla (una tabla nueva al lado, una vista) y el impacto en lo que ya la usa; la ratifica el usuario. Por defecto se elige la alternativa que no la toca.
- Una deficiencia de lo existente que el modelo detecta (falta de PK, un importe en coma flotante, un índice que falta) se anota en «Esquema existente» como **observación**, sin proponer arreglarla salvo que el usuario lo pida.
- **Mover, copiar, transformar o borrar datos** existentes solo con **autorización expresa** del usuario, cambio a cambio (`datos-versionado.instructions.md`, §4).
- **Versionar con Liquibase lo existente es solo por petición expresa** del usuario (`datos-versionado`, §5). Sin ella, lo nuevo se despliega como el proyecto ya lo hace, y el documento lo dice («**Adoptar versionado:** no»).

## 1. Primero, el almacén

Se elige **antes** de modelar y se justifica en el documento («Elección del almacén»), con al menos una alternativa descartada.

| Si los datos y las consultas son… | Almacén | Ejemplos |
|---|---|---|
| Entidades con relaciones, integridad fuerte, transacciones, consultas que aún no conoces del todo | **Relacional** (por defecto) | Oracle, PostgreSQL, SQL Server |
| Agregados que se leen y escriben enteros (un pedido con sus líneas), estructura variable por registro | **Documental** | MongoDB, Oracle JSON y vistas de dualidad, Cosmos DB |
| Acceso siempre por una clave conocida, latencia mínima, caché, sesión, contadores | **Clave-valor** | Redis, DynamoDB |
| Escrituras masivas repartidas, consultas fijas y conocidas, sin uniones | **Columnar ancha** | Cassandra, ScyllaDB |
| Lo importante son los caminos entre cosas (redes, jerarquías profundas, recomendaciones) | **Grafo** | Neo4j, grafos de propiedades de Oracle (SQL/PGQ) |
| Medidas con marca de tiempo que llegan en orden, se consultan por intervalos y se agregan | **Series temporales** | Oracle con particionado por intervalo, TimescaleDB, InfluxDB |

Reglas de la elección:

- **Lo que ya hay gana.** Si el proyecto o la empresa ya tienen un motor (Oracle, en la empresa), antes de proponer otro se comprueba si ese motor cubre el caso: Oracle guarda JSON con su tipo propio y vistas de dualidad JSON-relacional, particiona por intervalo de tiempo y consulta grafos de propiedades. Un motor nuevo es una **dependencia**: decisión de arquitectura del Ingeniero de diseño, carril síncrono de `decision_auto.py`, la ratifica el usuario.
- **La moda no es un motivo.** «Escala mejor» o «es más flexible» no valen sin un número del análisis (RNF-n) o un patrón de acceso (AC-n) que lo pida.
- **Políglota solo con motivo.** Dos almacenes en un sistema son dos copias de la verdad: se dice cuál es la fuente y cómo se sincroniza la otra.

## 2. Tres niveles, en este orden

1. **Conceptual:** qué cosas existen en el negocio y cómo se relacionan. Sale del análisis (actores, CU, RN, DE-n). Sin tipos ni claves técnicas. Lo entiende el usuario.
2. **Lógico:** entidades, atributos, claves, cardinalidades y normalización. Independiente del motor.
3. **Físico:** tablas, tipos del motor, restricciones con nombre, índices, particiones, almacenamiento. Lo que se convierte en DDL.

El documento puede llevar los tres en el mismo diagrama si el modelo es pequeño; en uno mediano o grande, el conceptual va aparte.

## 3. Notación del diagrama entidad-relación

**Estándar del equipo: pata de gallo** (*crow's foot*, notación de Ingeniería de la Información), escrita en **Mermaid `erDiagram`** dentro del documento, porque vive en el repositorio como texto, se revisa en un *diff* y la pinta VS Code, GitHub y Claude. La notación de Chen (rombos) solo sirve para explicar un concepto. La de **Barker** (la de las herramientas CASE de Oracle y la que muestra por defecto SQL Developer Data Modeler en el modelo lógico) dice lo mismo con otros trazos: obligatoriedad con línea continua, opcionalidad con discontinua y la pata de gallo para «muchos»; se puede usar si el proyecto ya la tiene, pero el documento lleva el `erDiagram`.

| En Mermaid | Lado izquierdo / derecho | Significa |
|---|---|---|
| `\|o` / `o\|` | cero o uno | opcional, como mucho uno |
| `\|\|` / `\|\|` | exactamente uno | obligatorio, uno |
| `}o` / `o{` | cero o muchos | opcional, varios |
| `}\|` / `\|{` | uno o muchos | obligatorio, varios |
| `--` | línea continua | relación **identificadora**: el hijo no existe sin el padre y su clave incluye la del padre |
| `..` | línea discontinua | relación **no identificadora** |

Cada atributo es `tipo nombre`, con `PK`, `FK` o `UK` (separadas por coma) y un comentario entre comillas. Ejemplo:

```mermaid
erDiagram
    cliente ||--o{ pedido : "realiza"
    pedido ||--|{ linea_pedido : "contiene"
    producto ||--o{ linea_pedido : "aparece en"
    cliente {
        number cliente_id PK
        varchar2 nif UK "clave natural"
        varchar2 razon_social
    }
    linea_pedido {
        number pedido_id PK, FK
        number linea_num PK
        number producto_id FK
        number cantidad "CHECK > 0"
    }
```

Cada relación se lee en voz alta en los dos sentidos («un cliente realiza cero o muchos pedidos; un pedido lo realiza exactamente un cliente») y lleva un **verbo** como etiqueta. Si no se puede leer así, está mal.

## 4. Entidades, atributos y relaciones

- **Una entidad, una cosa del negocio**, con un nombre en singular que el usuario reconoce. Si dos entidades tienen las mismas columnas y el mismo ciclo de vida, son una.
- **Atributos atómicos.** Nada de listas separadas por comas, columnas numeradas (`telefono1`, `telefono2`…) ni el valor y su unidad mezclados: eso es otra tabla, o una columna por valor con la unidad en el nombre (`peso_kg`).
- **Muchos a muchos** (N:M) se resuelve siempre con una **entidad asociativa** con nombre de negocio (`matricula`, no `alumno_asignatura`), que suele tener atributos propios (fecha, estado).
- **Supertipo y subtipo** (persona física / jurídica): una tabla con discriminador si comparten casi todo; tabla por subtipo con la clave del supertipo si difieren mucho. Se decide y se anota (DM-n).
- **Prohibido sin decisión escrita:** tablas genéricas entidad-atributo-valor (EAV); claves foráneas «polimórficas» (una columna que apunta a tablas distintas según otra columna); partir una tabla lógica en varias físicas por fecha o por cliente (para eso está el particionado).
- **Historia y auditoría.** Se decide por entidad: ¿basta con quién y cuándo (columnas de auditoría), hace falta la historia de valores (tabla de historia o validez temporal `vigente_desde`/`vigente_hasta`) o un borrado lógico? El borrado lógico obliga a que todas las consultas y las claves únicas lo tengan en cuenta: no se pone por costumbre.

## 5. Claves

- **Toda tabla tiene clave primaria.** Sin excepción.
- Por defecto, **clave subrogada** numérica generada por la base (`GENERATED … AS IDENTITY` en Oracle 12c+ y PostgreSQL 10+), sin significado de negocio, y **la clave natural también se declara**, como `UNIQUE` (el NIF, el código de producto). Una clave natural estable y corta puede ser la primaria; se anota.
- La clave primaria **no cambia** y no lleva datos que puedan cambiar.
- El **mismo tipo** para la misma clave en todo el esquema: si `cliente_id` es `NUMBER(12)`, lo es en todas las tablas que lo referencian.
- **Toda relación es una clave foránea declarada** en la base, con su acción al borrar escrita (`ON DELETE` restringir por defecto; `CASCADE` solo en relaciones identificadoras de composición, como las líneas de un pedido; `SET NULL` solo si la columna es opcional). La integridad no se confía solo al código.
- Identificadores que salen a la calle (URL, API): no se expone la secuencia si permite enumerar registros de otros; se usa un identificador público aparte (UUID) y se comprueba el permiso igualmente.

## 6. Normalización

**Tercera forma normal (3FN) por defecto**, y forma normal de Boyce-Codd cuando no cuesta.

| Forma | Se cumple cuando | Lo que evita |
|---|---|---|
| 1FN | Cada celda tiene un valor atómico y no hay grupos repetidos; hay clave primaria | Columnas numeradas, listas en una celda |
| 2FN | 1FN y cada atributo depende de **toda** la clave (importa con claves compuestas) | Repetir datos del padre en cada línea |
| 3FN | 2FN y ningún atributo depende de otro que no es clave | Que la dirección de la provincia viva en cada cliente |
| FNBC | Todo determinante es clave candidata | Anomalías raras con varias claves candidatas solapadas |

**Desnormalizar** (copiar un dato, guardar un total calculado, aplanar) solo con una **decisión de modelo DM-n** que diga: el patrón de acceso que lo pide (AC-n) con su número, cómo se mantiene coherente la copia (restricción, disparador, vista materializada, proceso) y quién lo comprueba. Desnormalizar sin medir es la alarma de «optimizar sin medir» de `criterios-ingenieria.instructions.md`.

## 7. Nombres

Si el proyecto o la base existente ya tienen convención, **manda la suya**, también para lo nuevo, y se escribe en el documento (§0). Si no, esta:

- **minúsculas_con_guion_bajo**, sin comillas, sin espacios, sin tildes ni eñes, sin camelCase, sin prefijos de tipo (`tbl_`, `t_`) ni notación húngara. Un nombre entre comillas dobles obliga a escribirlo igual para siempre.
- **Idioma:** el del negocio y del resto del código (aquí, español), sin mezclar.
- **Longitud:** hasta **30 caracteres** (cabe en cualquier motor y en Oracle anterior a 12.2; Oracle 12.2+ admite 128 bytes, pero 30 se lee mejor).
- **Nada de palabras reservadas** (`user`, `date`, `level`, `size`, `comment`, `order`, `number`, `group`, `type`…): `usuario_alta`, `fecha_alta`, `nivel`.
- **Tablas:** sustantivo; singular o plural, **uno de los dos en todo el esquema**. El equipo usa **singular** si no hay convención (`cliente`, `pedido`). Nunca una columna con el nombre de su tabla.
- **Columnas:** singular. Sufijos uniformes: `_id` (identificador), `_cod` (código de negocio), `_num` (número de orden), `_fecha` (fecha de calendario), `_en` (instante: `creado_en`), `_importe`, `_cant` o `cantidad`, `_estado`; booleanos con `es_` o `tiene_` (`es_activo`).
- **Restricciones e índices, siempre con nombre:** `pk_<tabla>`, `fk_<tabla>_<tabla_ref>`, `uk_<tabla>_<columnas>`, `ck_<tabla>_<regla>`, `ix_<tabla>_<columnas>`. Así el error de la base dice qué regla falló.
- Secuencias `sq_<tabla>` (si no hay identidad), vistas `v_<nombre>`, vistas materializadas `mv_<nombre>`.

## 8. Tipos

- **Dinero y cantidades exactas:** `NUMBER(p,s)` / `NUMERIC(p,s)`. **Nunca** `FLOAT`, `REAL`, `BINARY_DOUBLE` ni el tipo `money` de PostgreSQL. La moneda, en su columna si hay más de una.
- **Instantes** (cuándo pasó algo): con zona horaria (`TIMESTAMP WITH TIME ZONE`, o `TIMESTAMP WITH LOCAL TIME ZONE` en Oracle; `timestamptz` en PostgreSQL), o UTC declarado en el documento. **Fechas de calendario** (nacimiento, vencimiento): `DATE` sin hora (en Oracle, `DATE` lleva hora: se trunca y se comprueba).
- **Texto:** en Oracle, `VARCHAR2(n CHAR)` (longitud en caracteres, no en bytes) con un `n` que sale de una regla del análisis, no de la costumbre; en PostgreSQL, `text` o `varchar` con `CHECK` si hay límite de negocio. `CHAR(n)` solo para códigos de longitud fija, con `CHECK`.
- **Booleanos:** `BOOLEAN` donde exista (PostgreSQL; Oracle 23ai y posteriores); si no, `NUMBER(1)` con `CHECK (col IN (0,1))` o `CHAR(1)` con `CHECK (col IN ('S','N'))`, uno solo en todo el esquema.
- **Enumerados:** tabla de referencia con clave foránea si los valores cambian o tienen descripción; `CHECK (col IN (…))` si son fijos y pocos.
- **JSON:** el tipo JSON del motor, con validación de esquema si la estructura es conocida. Lo que se filtra o se une a menudo sale a una columna propia.
- **Binarios grandes** (ficheros): fuera de la tabla principal (tabla aparte o almacenamiento de objetos con la referencia), salvo decisión escrita.

## 9. Integridad en la base

- `NOT NULL` **por defecto**; un atributo opcional lo es porque el análisis lo dice.
- Las reglas de negocio simples (rangos, formatos, estados permitidos, «fecha fin posterior a fecha inicio») son `CHECK` con nombre. Las que cruzan filas o tablas se documentan y se implementan donde decida el programador (restricción, disparador o paquete), nunca solo en la pantalla.
- Valores por defecto del tipo de la columna, y solo si tienen sentido de negocio.

## 10. Índices y consultas

- **Cada índice se justifica con un patrón de acceso** (AC-n) de la tabla de patrones del documento. Un índice sin consulta que lo use es coste en cada escritura.
- **Toda clave foránea lleva índice** que empiece por sus columnas (evita bloqueos al borrar el padre y uniones lentas), salvo decisión escrita en una tabla muy pequeña.
- Índice compuesto: primero las columnas de igualdad, después la de rango u orden; el orden lo dicta la consulta, no la costumbre.
- Las claves únicas ya crean su índice: no se duplica.
- En las consultas que el modelo propone o revisa: sin `SELECT *` en código y vistas; `NOT EXISTS` en lugar de `NOT IN` con subconsulta (los nulos la vacían); intervalos de tiempo **semiabiertos** (`>= inicio AND < fin`), nunca `BETWEEN` con instantes; variables de enlace siempre; toda lista con límite y paginación (`FETCH FIRST`, o por clave para listas largas); una consulta frecuente nueva revisa su plan de ejecución.

## 11. Volumen, crecimiento y retención

Por cada entidad que crece: filas hoy, filas al año, tamaño de fila aproximado y qué pasa a **diez veces** ese volumen (`criterios-ingenieria`, «Datos»). Con eso se decide:

- **Retención:** cuánto se guarda, qué se archiva y qué se borra, según el análisis o la normativa. Sin dato del análisis, es una pregunta (PD-n), no una suposición.
- **Particionado** (por intervalo de fecha, por lista de cliente): solo si el volumen o el borrado por ventanas lo pide. Se borra o se archiva quitando particiones, no con `DELETE` masivos.

## 12. Seguridad y privacidad de los datos

- **Cada atributo tiene una clasificación** en el diccionario: `público`, `interno`, `confidencial` o `personal` (dato de carácter personal). Los `personal` y `confidencial` aparecen en «Seguridad y privacidad» con su tratamiento.
- **Lo mínimo:** no se guarda un dato personal que el análisis no necesita, ni más tiempo del que dice la retención.
- Credenciales: nunca en claro; contraseñas con *hash* adaptativo (lo dice `seguridad-minimos`). Datos sensibles: cifrado en reposo del motor o de columna, enmascarado en entornos no productivos y en los registros.
- **Aislamiento por cliente o por sección:** si el análisis lo pide (y siempre que el proyecto declare las reglas de acceso de empresa), el modelo dice qué columna separa los datos (`cliente_id`, `seccion_id`), que está en **todas** las tablas que lo necesitan, y cómo se aplica (políticas de la base como VPD, o vistas con el contexto de la sesión). El ámbito nunca sale de lo que envía la pantalla.
- El usuario de la aplicación tiene **mínimo privilegio**: no es el dueño del esquema y no tiene `DROP` ni DDL.

## 13. Migraciones

Las escribe el programador; el modelo dice **qué** cambia y en qué orden. **Cómo** se versionan (Liquibase por defecto: changesets, rollback, etiquetas, línea base de una base existente) está en `datos-versionado.instructions.md`.

- Todo cambio de esquema es un **changeset versionado**; uno aplicado no se edita (en Oracle, además, `oracle-proyecto.instructions.md`).
- **Ampliar y después contraer** (*expand/contract*): primero se añade lo nuevo compatible con lo viejo (columna opcional, tabla nueva, vista de compatibilidad), se migran los datos, se cambia el código y solo después se quita lo viejo, en otra entrega. Así cada paso se puede desplegar y deshacer. **Contraer** (quitar o renombrar) solo se hace sobre lo que creó el propio desarrollo; sobre una tabla existente, nunca sin decisión del usuario (§0).
- **Cualquier migración de datos** (copiar, rellenar, transformar o borrar filas) va en su propio changeset con la etiqueta `migracion-datos`, no se ejecuta en el despliegue normal y la autoriza el usuario cada vez; si borra o transforma, con copia previa o vuelta atrás escrita (el arnés pregunta siempre las órdenes de Liquibase y `DROP TABLE`).
- Añadir una columna `NOT NULL` a una tabla con datos: con valor por defecto o en dos pasos (añadir opcional, rellenar, restringir).

## 14. El documento del modelo: `doc/datos/<nombre>.md`

Lo valida `py -3 tools/check_modelo_datos.py doc/datos/<nombre>.md`. Identificadores: **EN-n** entidades, **RE-n** relaciones, **IX-n** índices, **AC-n** patrones de acceso, **DM-n** decisiones de modelo, **PD-n** preguntas de datos abiertas.

````markdown
# Modelo de datos · <nombre>

**Estado:** borrador | cuestionado | aprobado
**Almacén:** relacional        (o documental, clave-valor, columnar, grafo, series temporales; varios separados por comas)
**Motor y versión:** <el de «Plataformas y versiones» de la arquitectura>
**Origen:** doc/analisis/<…>.md · doc/arquitectura/<…>.md
**Esquema:** nuevo | existente | mixto        (mixto: hay tablas que ya existen y otras nuevas)
**Convención de nombres:** la de §7 de datos-modelado | la de la base existente: <cuál>
**Versionado:** Liquibase (<XML o SQL formateado>, `db/changelog/`) | SQLcl Projects | Flyway | <la del proyecto, también «ninguno: scripts manuales»>
**Adoptar versionado:** no | sí (petición del usuario, <fecha>)        (obligatorio si el esquema es existente o mixto)

## Elección del almacén
<por qué este almacén, con qué AC-n o RNF-n; la alternativa descartada y por qué>

## Patrones de acceso
| ID | Consulta u operación | Frecuencia | Latencia objetivo | Volumen | Entidades |
|---|---|---|---|---|---|
| AC-1 | Pedidos de un cliente, del más reciente al más antiguo | 200/min | < 200 ms | 50 por página | pedido |

## Diagrama entidad-relación
```mermaid
erDiagram
    …
```

## Esquema existente
<solo si Esquema es existente o mixto: qué tablas ya existen, que no se cambian, su convención y las observaciones sobre lo que no sigue el estándar (sin proponer arreglarlo)>

## Entidades
### EN-1 · cliente (existente)
<qué es, en una frase del negocio> · Origen: <RF-n, DE-n>
| Atributo | Tipo | Nulo | Clave | Regla o dominio | Clasificación |
|---|---|---|---|---|---|
| cliente_id | NUMBER(12) identidad | no | PK | | interno |
| nif | VARCHAR2(9 CHAR) | no | UK | formato NIF (RN-3) | personal |

## Relaciones
| ID | De | A | Cardinalidad | Identificadora | Al borrar | Verbo |
|---|---|---|---|---|---|---|
| RE-1 | cliente | pedido | 1:N | no | restringir | realiza |

## Índices
| ID | Tabla | Columnas | Tipo | Justifica |
|---|---|---|---|---|
| IX-1 | pedido | cliente_id, creado_en DESC | normal | AC-1, FK de RE-1 |

## Normalización
<forma normal alcanzada; cada desnormalización con su DM-n>

## Volumen y retención
| Entidad | Filas hoy | Filas/año | Retención | Particionado |
|---|---|---|---|---|

## Seguridad y privacidad
<atributos personal y confidencial y su tratamiento; aislamiento; privilegios>

## Migración
- Migración de datos: no | sí · Autorización: pendiente | <quién y cuándo>
- Cambios en tablas existentes: ninguno | <DM-n que lo decide>
<orden de los cambios (ampliar → migrar → contraer), en la forma de desplegar del proyecto; línea base solo si «Adoptar versionado: sí»; vuelta atrás>

## Decisiones
| ID | Decisión | Alternativa descartada | Motivo | Reversible |
|---|---|---|---|---|

## Preguntas abiertas
| ID | Pregunta | Propuesta por defecto |
|---|---|---|
````

Lo que el validador hace fallar: falta una sección o la cabecera (con «Esquema» y «Versionado»); en un esquema existente o mixto, falta «Esquema existente», falta «Adoptar versionado», se planea una línea base sin «Adoptar versionado: sí», o hay un cambio sobre una entidad `(existente)` sin su DM-n; una migración de datos sin línea de autorización; no hay diagrama `erDiagram` (relacional, documental o grafo); una entidad relacional sin `PK`; una relación N:M sin resolver en un modelo relacional; un índice que no cita un AC-n existente; un importe en coma flotante; un modelo `aprobado` con preguntas abiertas. A las entidades `(existente)` **no** se les aplican las reglas del estándar: lo que no cumplen sale como observación, nunca como error. Las secciones de NoSQL y series temporales las exige su instrucción.

## 15. Fuentes de referencia

Consultadas el 2026-11-22. Se leen solo si hace falta un detalle que aquí no está, y se cita la fuente.

- Mermaid, diagramas entidad-relación: https://mermaid.js.org/syntax/entityRelationshipDiagram.html
- Microsoft, descripción de la normalización: https://learn.microsoft.com/en-us/office/troubleshoot/access/database-normalization-description
- Guía de estilo SQL (nombres, claves, restricciones): https://www.sqlstyle.guide/
- PostgreSQL, «Don't Do This» (tipos y construcciones a evitar): https://wiki.postgresql.org/wiki/Don't_Do_This
- Oracle, estrategias de particionado: https://docs.oracle.com/en/database/oracle/oracle-database/21/vldbg/recommendations-partition-strategy.html
- Oracle, vistas de dualidad JSON-relacional (26ai): https://docs.oracle.com/en/database/oracle/oracle-database/26/jsnvu/overview-json-relational-duality-views.html
- Oracle SQL Developer Data Modeler, conceptos y notaciones (Barker y Bachman): https://docs.oracle.com/en/database/oracle/sql-developer-data-modeler/23.1/dmdug/data-modeler-concepts-usage.html
- Notación de Barker: https://en.wikipedia.org/wiki/Barker%27s_notation
