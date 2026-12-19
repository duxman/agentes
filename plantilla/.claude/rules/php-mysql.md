---
paths:
  - "**/*.php"
  - "**/migrations/**"
  - "**/mysql/**"
  - "**/database/**"
---

# PHP con MySQL o MariaDB

Reglas de la base de datos de una pila LAMP. Complementan [php.md](php.md) y [php-seguridad.md](php-seguridad.md). Lo que ya use el proyecto (un ORM, un constructor de consultas, un sistema de migraciones) manda: estas reglas son para lo que él no cubra.

## Motor y versión

- MySQL o MariaDB: se pregunta cuál es, porque no son idénticos (tipos, funciones, opciones). La versión del servidor la fija el proyecto o la propone el `arquitecto` con fuente oficial y fecha (dev.mysql.com o mariadb.org), nunca de memoria. No se usa una función que esa versión no tenga.

## Conexión

- **PDO**, no la extensión `mysql_*` (eliminada) ni `mysqli` en código nuevo, salvo que el proyecto ya use `mysqli`. Se crea **una vez** por petición.
- Opciones: `PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION`, `PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC` y `PDO::ATTR_EMULATE_PREPARES => false` (consultas preparadas de verdad, con los tipos del servidor). Juego de caracteres `utf8mb4` en el DSN (`charset=utf8mb4`) y en las tablas.
- Datos de conexión de la configuración (`php.md`), nunca en el código. El usuario de la aplicación tiene solo `SELECT, INSERT, UPDATE, DELETE` sobre **su** base de datos; no `GRANT`, no `DROP`, no `FILE`, no acceso a otras bases. Migraciones con otro usuario con permisos de esquema.
- Error de conexión o de consulta: se registra, y el usuario ve un mensaje genérico. Nunca se vuelca la consulta ni la contraseña.

## Consultas

- **Preparadas siempre**: `prepare` + `execute` con parámetros (`?` o `:nombre`). Un `IN (…)` se arma con tantos marcadores como valores. `LIMIT` y `OFFSET` como enteros validados. Un `ORDER BY` o columna de fuera, de una lista cerrada.
- Se piden **las columnas que se usan**, no `SELECT *`. Todo listado que puede crecer lleva `LIMIT` y paginación.
- **`EXPLAIN`** antes de dar por buena una consulta sobre una tabla grande: un recorrido completo de tabla (`type: ALL`) o `Using filesort` en una ruta frecuente se corrige o se dice.
- Nada de consultas dentro de un bucle cuando una sola con `JOIN` o `IN` basta (el problema de «N+1»).

## Esquema y migraciones

- **Todo cambio del esquema es una migración con nombre y orden**, en el repositorio, nunca un `ALTER` a mano en un servidor. Cada una dice qué hace y cómo se deshace; las que no se pueden deshacer (borrar una columna o una tabla, reducir un tipo, cambiar el juego de caracteres) son **cambio de riesgo con datos**: se pregunta y se copia antes (`proceso-comun.md`, puntos 3 y 4).
- Motor `InnoDB`, `utf8mb4`, clave primaria en toda tabla, claves foráneas donde hay relación, `NOT NULL` salvo que falte de verdad, y los tipos más pequeños que sirvan. Dinero con `DECIMAL`, nunca con `FLOAT`. Fechas con `DATETIME` o `TIMESTAMP` y una zona horaria decidida (se pregunta cuál).
- Un índice por cada consulta frecuente que filtra u ordena; en uno compuesto, el orden de las columnas importa. Índices de más cuestan en escritura: se dice por qué cada uno.
- Una migración que toca una tabla grande puede bloquear escrituras: se avisa antes y la aplica el usuario en el momento acordado.
- Una migración **no se aplica a producción** por el agente: la aplica el usuario (se deja el script y el orden). A la base de desarrollo, la que el proyecto declare; si no está escrito cuál es, es una pregunta.

## Transacciones y concurrencia

- Lo que debe cumplirse junto va en una transacción (`beginTransaction`, `commit`, `rollBack` en el `catch`), corta, sin pausas ni llamadas a otros sistemas dentro. Un error de interbloqueo (`1213`) se reintenta un número acotado de veces.
- Dos peticiones que actualizan lo mismo: `UPDATE … SET n = n + 1` o `SELECT … FOR UPDATE` dentro de la transacción, no leer, calcular en PHP y escribir.

## Datos

- **Nunca** `DELETE` ni `UPDATE` sin `WHERE`, ni `TRUNCATE` o `DROP`, sin preguntar y sin copia (`proceso-comun.md`). Con datos reales, primero un `SELECT` con el mismo `WHERE` que dice cuántas filas toca.
- Datos personales: solo los necesarios, sin registrarlos (`observabilidad.md`). Copias de seguridad y restauración no las hace el agente: se pregunta cómo las tiene el proyecto.
- Las pruebas usan su propia base (`php.md`, «Pruebas»); jamás datos reales.

## Skill externa

El paquete lleva `mysql` (de `planetscale/database-skills`, MIT; proveedor PlanetScale, no Oracle) con guías de esquema, índices, consulta, transacciones y operación. **Trae recomendaciones de alojamiento de su proveedor: no son del equipo**, y no se cambia de alojamiento por ellas. Precedencia: usuario → estas reglas → `composer.json` y el servidor del proyecto → la skill. Donde la skill proponga algo (por ejemplo una operación de esquema pensada para su plataforma) que choque con una regla de aquí o con el servidor real, gana la regla y se dice.
