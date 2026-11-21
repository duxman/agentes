---
applyTo: "**/*.sql, **/*.pks, **/*.pkb, **/*.pls, **/*.plb, **/*.trg, db/**"
name: "Oracle: PL/SQL"
description: "Use when writing or reviewing PL/SQL and SQL for Oracle: paquetes (especificación y cuerpo), tipos anclados, excepciones, SQL dinámico con variables de enlace, transacciones y quién hace COMMIT, bloqueos en orden, rendimiento por conjuntos y BULK COLLECT/FORALL."
---

# PL/SQL

## Paquetes

- Toda la lógica vive en **paquetes**: especificación (lo público, documentado) y cuerpo (lo privado). Nada de procedimientos sueltos ni de bloques anónimos que se ejecutan en producción.
- La especificación es un contrato: cambiarla es un cambio de riesgo. Lo que no necesita nadie de fuera queda en el cuerpo.
- Tipos anclados a la tabla (`T_CUENTAS.SALDO%TYPE`, `%ROWTYPE`) para que un cambio de columna no rompa en silencio.
- Nombres según el código existente. Si no hay convención, prefijos claros: `p_` parámetros, `l_` locales, `g_` del paquete, `c_` constantes, `e_` excepciones. Sin abreviaturas crípticas.
- Un subprograma, una responsabilidad. Si su comentario necesita «y», son dos.
- Sin estado global del paquete salvo constantes: las variables de paquete viven toda la sesión y, con un pool de conexiones, se comparten entre peticiones.

## Errores

- Errores de negocio con **excepciones con nombre** y un código propio (`RAISE_APPLICATION_ERROR(-20xxx, …)`, con su `PRAGMA EXCEPTION_INIT`), documentados en la especificación, y un único criterio en todo el proyecto. No se mezclan excepciones y códigos de error en parámetros de salida.
- **Nunca** `WHEN OTHERS THEN NULL`. `WHEN OTHERS` solo para registrar con contexto (con la librería de log que ya use el proyecto) y **volver a lanzar** (`RAISE`).
- El mensaje para el usuario no lleva `SQLERRM` ni nombres internos: eso va al log, con la traza (`observabilidad.instructions.md`).
- Se comprueba lo que una sentencia no avisa: un `UPDATE` que no toca ninguna fila no falla; si la fila debía existir, se comprueba `SQL%ROWCOUNT` y se lanza el error que toca.

## SQL dinámico y seguridad

- SQL estático siempre que se pueda: lo comprueba el compilador y no admite inyección.
- Si hace falta dinámico, **variables de enlace** (`EXECUTE IMMEDIATE … USING`, `OPEN … FOR … USING`). Nunca se concatena un valor del usuario. Si un nombre de objeto es variable, se valida con `DBMS_ASSERT` contra una lista permitida.
- Privilegios mínimos. `AUTHID` decidido a propósito (`DEFINER` o `CURRENT_USER`) y escrito en la especificación.

## Transacciones y bloqueos

- **Quién hace COMMIT se decide una vez**: por defecto, quien llama (la aplicación, el proceso APEX o el módulo ORDS). Un subprograma de negocio no hace `COMMIT` ni `ROLLBACK` salvo que su especificación lo diga.
- Transacciones autónomas solo para registrar errores o auditoría, nunca para esquivar un fallo de la transacción principal.
- **Varias filas bloqueadas, siempre en el mismo orden** (por ejemplo, por identificador ascendente) y con espera acotada (`FOR UPDATE WAIT n`). Bloquear solo una de las dos filas que se modifican deja la operación a medias ante la concurrencia.

## Rendimiento

- **Primero una sola sentencia SQL** (`UPDATE`, `MERGE` o `INSERT … SELECT` sobre el conjunto). Después, `BULK COLLECT … LIMIT` con `FORALL` si hace falta lógica fila a fila. Lo último, un bucle fila a fila.
- Nada de `COMMIT` dentro de un bucle que recorre un cursor abierto (riesgo de ORA-01555 y de dejar el trabajo a medias). Si el volumen obliga a confirmar por lotes, el proceso es reanudable y se deja escrito.
- Las consultas usan índices que existen. Un cambio que añade una consulta frecuente revisa su plan de ejecución.

## Disparadores y restricciones

- La integridad se declara (`NOT NULL`, `CHECK`, `UNIQUE`, claves ajenas) antes que en un disparador. Un disparador no contiene reglas de negocio ni hace `COMMIT`; si hace falta, solo auditoría o valores derivados, y se documenta.

## Compilación

- Un objeto no está terminado si `USER_ERRORS` tiene filas para él o `PLSQL_WARNINGS` (`ENABLE:ALL`) da advertencias nuevas. Detalle de las puertas en `oracle-proyecto`.
