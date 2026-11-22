---
applyTo: "doc/datos/**"
name: "Datos: bases de datos no relacionales"
description: "Use when the data model uses a non-relational store or a JSON document store: documental (MongoDB, Oracle JSON y vistas de dualidad), clave-valor (Redis, DynamoDB), columnar ancha (Cassandra) y grafo (Neo4j, SQL/PGQ). Diseño por patrones de acceso, incrustar o referenciar, claves de partición, tamaños máximos, consistencia, validación de esquema y lo que añade el documento doc/datos/."
---

# Datos: bases de datos no relacionales

Complementa a `datos-modelado.instructions.md`: la elección del almacén, los nombres, la privacidad, la retención y el formato del documento siguen allí. Aquí va solo lo que cambia cuando el almacén no es relacional. Si el motor de la empresa (Oracle) puede hacerlo con JSON o grafos de propiedades, eso se valora primero (§1 de `datos-modelado`).

## 1. La regla que cambia todo: primero las consultas

En relacional se modela la realidad y después se consulta como haga falta. En NoSQL **se modela para las consultas**: sin la tabla de **patrones de acceso** (AC-n) completa no hay modelo.

1. Lista **todas** las lecturas y escrituras: qué se pide, con qué filtro, en qué orden, cuántas veces por minuto, con qué latencia y cuánto devuelve.
2. Ordénalas por frecuencia y criticidad.
3. Diseña las claves, los documentos o las tablas para que **cada patrón crítico se resuelva con una sola lectura** por clave o por partición.
4. Lo que no esté en la lista no se podrá consultar bien después. Un patrón nuevo es un cambio de modelo (*evaluar impacto*), no una consulta más.

El documento sigue llevando el `erDiagram` conceptual (documental y grafo), porque las entidades del negocio existen aunque el almacén las agrupe distinto.

## 2. Documental (MongoDB, Oracle JSON, Cosmos DB)

**Incrustar o referenciar**, decidido por relación y escrito en la tabla de relaciones (columna «Al borrar» → «incrustada» o «referencia»):

| Incrusta cuando… | Referencia cuando… |
|---|---|
| El hijo no vive sin el padre («contiene», «tiene») | El hijo existe por sí mismo y lo comparten varios padres |
| Se leen juntos casi siempre | Se leen por separado o el hijo es grande |
| Se actualizan juntos (atomicidad de un documento) | El hijo cambia mucho y por su cuenta |
| El número de hijos tiene **tope conocido y pequeño** | El número de hijos **crece sin límite** (comentarios, eventos, lecturas) |

- **Nada de arrays que crecen sin límite.** Un documento tiene tamaño máximo (16 MB en MongoDB) y cada actualización reescribe el documento: un array sin tope es un fallo aplazado. Se parte con el patrón de **cubo** (*bucket*: un documento por día o por cada N elementos) o se referencia.
- **Duplicar está permitido**, pero con regla: datos inmutables o que cambian poco (el nombre del producto en la línea del pedido, como era al comprar) se pueden copiar; lo que cambia a menudo se referencia. Cada copia dice en una DM-n quién la actualiza y cuándo.
- Patrones con nombre que se pueden citar en una DM-n: **subconjunto** (los N elementos recientes incrustados y el resto aparte), **referencia extendida** (copiar 2 o 3 campos del referenciado para no unir), **calculado** (guardar el total precalculado), **atributo** (muchos campos parecidos convertidos en un array de pares clave-valor indexable), **versión de esquema** (campo `esquema_version` en cada documento), **atípico** (*outlier*: marcar los pocos documentos que se salen de lo normal).
- **Esquema validado.** «Sin esquema» no quiere decir sin reglas: cada colección tiene su validación (`$jsonSchema` en MongoDB; validación con JSON Schema en Oracle) con los campos obligatorios y sus tipos, y un campo `esquema_version` para migrar documentos poco a poco.
- **Oracle:** columnas de tipo `JSON` con validación, índices sobre rutas JSON, y **vistas de dualidad JSON-relacional** cuando la aplicación quiere documentos pero el dato debe estar normalizado y con integridad: las tablas siguen siendo la fuente y cada vista expone el documento.
- Índices: los mismos criterios que en relacional (cada uno con su AC-n); en arrays, índices multiclave con cuidado, porque crecen con el array.

## 3. Clave-valor (Redis, DynamoDB)

- **Nombres de clave con jerarquía y separador fijo:** `dominio:entidad:id[:atributo]` (`pedidos:carrito:8812`). Nada de datos personales en el nombre de la clave: aparece en monitorización y registros.
- **Caducidad (TTL) en todo lo que es caché o sesión.** Una clave sin caducidad en una caché es una fuga de memoria.
- **Redis no es la fuente de la verdad** salvo decisión escrita sobre persistencia y recuperación. Si se cae y se vacía, la aplicación debe reconstruirla desde la fuente.
- **DynamoDB:**
  - **Clave de partición de alta cardinalidad**, que reparta la carga; nunca un valor con pocos valores posibles (estado, fecha del día, tipo) como única clave: crea particiones calientes.
  - **Clave de ordenación jerárquica** (`PEDIDO#2026-11-22#000123`) para resolver rangos y «los N más recientes» con una sola consulta.
  - **Índices secundarios globales** (GSI) solo para patrones listados; cada uno se paga en escrituras.
  - Tamaño máximo de elemento (400 KB): lo grande va a almacenamiento de objetos con la referencia.
  - **Tabla única o varias:** varias tablas, una por entidad, es válido si ningún patrón necesita leerlas juntas; tabla única solo si hay patrones que leen varias entidades a la vez y se documenta el mapa de claves por entidad.
  - Nunca `Scan` en un camino de usuario.

## 4. Columnar ancha (Cassandra, ScyllaDB)

- **Una tabla por consulta.** No hay uniones ni claves foráneas: si dos consultas necesitan los mismos datos ordenados distinto, son dos tablas, y la aplicación escribe en las dos (con lotes o de forma idempotente).
- **Clave primaria = clave de partición + columnas de agrupación** (*clustering*). La partición decide dónde vive el dato y debe venir en **cada** consulta; la agrupación decide el orden dentro.
- **Cada consulta lee una sola partición**, y la partición tiene **tamaño acotado**: como orientación, por debajo de 100 MB y de unos cientos de miles de filas. Si crece sin límite (todas las lecturas de un sensor), se parte por cubo de tiempo: `((sensor_id, dia), instante)`.
- Prohibido en producción: `ALLOW FILTERING`, índices secundarios sobre columnas de alta cardinalidad y borrados masivos (dejan lápidas que frenan las lecturas); para caducar datos, TTL.
- El documento lleva, por tabla, el **cálculo del tamaño de partición** (filas por partición × tamaño de fila) a 1 y a 10 veces el volumen.

## 5. Grafo (Neo4j, grafos de propiedades de Oracle con SQL/PGQ)

- **Nodos = sustantivos** (con etiqueta en singular y mayúscula inicial, `Cliente`); **relaciones = verbos**, con **un solo tipo** en mayúsculas (`COMPRA`, `TRABAJA_EN`) y una dirección con sentido de negocio. Propiedades = datos de nodos o relaciones.
- Correspondencia con relacional, para explicarlo al usuario: tabla → etiqueta, fila → nodo, columna → propiedad, clave foránea o tabla de unión → relación.
- **Nodo intermedio** cuando una relación necesita relacionarse con algo o unir más de dos cosas (un `Empleo` entre `Persona`, `Empresa` y `Cargo`).
- **Cuidado con los supernodos** (un nodo con millones de relaciones, como `País: España`): convierte el valor en propiedad o reparte por un nodo intermedio.
- **Restricciones de unicidad** sobre la clave de negocio de cada etiqueta y de existencia sobre lo obligatorio; índices para encontrar el nodo de partida de cada recorrido (AC-n).
- Propiedades simples: nada de estructuras complejas en una propiedad; si se consulta por dentro, es un nodo.

## 6. Consistencia, transacciones e idempotencia

- Se escribe en el documento qué **consistencia** da el almacén en cada patrón (fuerte, de sesión, eventual) y qué pasa si una lectura ve un dato viejo. Si el análisis no lo admite, ese patrón necesita lectura fuerte o va al relacional.
- Las escrituras que se repiten (reintentos, colas) son **idempotentes**: clave determinista o identificador de operación.
- Una operación que toca varios documentos o particiones dice si usa transacción (y su coste) o si acepta estados intermedios, y cómo se reparan.

## 7. Lo que añade el documento `doc/datos/`

Además de las secciones de `datos-modelado`, si el **Almacén** incluye `documental`, `clave-valor`, `columnar` o `grafo`:

- **Patrones de acceso** con al menos un AC-n por cada lectura o escritura crítica (el validador lo exige).
- `## Diseño físico no relacional` con, según el almacén: colecciones y su forma de documento (con un ejemplo JSON por colección), mapa de claves (patrón de clave → entidad → AC-n), tablas Cassandra con su clave primaria y su tamaño de partición, o etiquetas y tipos de relación del grafo.
- `## Consistencia` con lo de §6.

## 8. Fuentes de referencia

Consultadas el 2026-11-22.

- MongoDB, incrustar o referenciar y buenas prácticas de modelado: https://mongodb.com/docs/manual/data-modeling/concepts/embedding-vs-references/
- MongoDB, operaciones sobre el modelo de datos: https://www.mongodb.com/docs/manual/core/data-model-operations/
- Amazon DynamoDB, buenas prácticas (claves de partición y de ordenación, índices, series temporales, relaciones N:M): https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/BestPractices.html
- Amazon DynamoDB, diseño de la clave de partición: https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/bp-partition-key-design.html
- Apache Cassandra, modelado guiado por consultas: https://cassandra.apache.org/doc/4.0/cassandra/data_modeling/intro.html
- Apache Cassandra, evaluar y refinar (tamaño de partición): https://cassandra.apache.org/doc/4.0/cassandra/data_modeling/data_modeling_refining.html
- Neo4j, modelado de grafos: https://neo4j.com/docs/getting-started/data-modeling/
- Neo4j, conceptos (nodos, relaciones, propiedades): https://neo4j.com/docs/getting-started/appendix/graphdb-concepts/
- Oracle, vistas de dualidad JSON-relacional: https://docs.oracle.com/en/database/oracle/oracle-database/26/jsnvu/overview-json-relational-duality-views.html
