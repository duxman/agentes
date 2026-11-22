---
applyTo: "**/*.sql, **/*.pks, **/*.pkb, **/*.pls, **/*.plb, **/*.trg, **/*.vw, db/**, apex/**, ords/**"
name: "Oracle: premisas y registro"
description: "Use when writing or reviewing Oracle Database code or APEX/ORDS artifacts: premisas propias de Oracle (cabecera de auditoría en paquetes, scripts repetibles, cambios de riesgo en base de datos, versiones fijadas, conexión sin credenciales), registro de prácticas y fuentes de referencia."
---

# Oracle en este repositorio

El proceso de trabajo está en [proceso-comun.instructions.md](proceso-comun.instructions.md). Aquí solo va lo propio de Oracle Database, PL/SQL, APEX y ORDS.

## Premisas propias de Oracle

- **Documentación en código.** Estándar completo de [documentacion-codigo.instructions.md](documentacion-codigo.instructions.md): cada paquete documenta en su especificación qué agrupa y para qué sirve, y cada subprograma sus parámetros, excepciones y si hace `COMMIT`; `COMMENT ON` en tablas y columnas; comentarios dentro del código que explican qué hace y para qué sirve.
- **Versionado y trazabilidad para auditoría.** Cada objeto (paquete, vista, disparador, script de migración) lleva cabecera en su comentario inicial.
  - **Cabecera mínima de todo archivo de código** (decidida por el usuario el 2026-11-14), en el comentario de cabecera:
    1. **Versión del archivo** (SemVer `MAJOR.MINOR.PATCH`): empieza en `1.0.0` y sube cada vez que el archivo cambia: PATCH corrige, MINOR añade sin romper, MAJOR cambia un contrato público.
    2. **Fecha y hora de la última modificación** (`AAAA-MM-DD HH:MM ±HH:MM`). **No las escribes tú**: pones una cualquiera y la estampa el sistema con `py -3 tools/check_cabecera.py --git --estampar` al cerrar la tarea; el validador rechaza una hora futura o que no coincida con la fecha real del archivo.
    3. **Función del archivo**: una o dos líneas que dicen qué hace y para qué sirve.
    4. **Último cambio**: una línea. El historial no se acumula en el archivo: vive en el `CHANGELOG` (o `RELEASE_NOTES`) y en el control de versiones.
  - Un formato que no admite comentarios (JSON, por ejemplo) no lleva cabecera: su cambio se registra en el `CHANGELOG` (o `RELEASE_NOTES`) nombrando el archivo.
- **Registro de decisiones** en la memoria de decisiones del repositorio.
- **Cambios de riesgo en Oracle.** A efectos del punto 4 del proceso común, cuenta:
  - cambiar la firma de un subprograma público, o una columna, una restricción o un índice;
  - borrar o transformar datos;
  - cambiar permisos (`GRANT`, `REVOKE`, roles);
  - cambiar un módulo ORDS publicado, o la autenticación o autorización de APEX.
  
  Un `DROP` o un `TRUNCATE` es un borrado: se avisa antes (`proceso-comun` §3).
- **Todo cambio de esquema es un script versionado y repetible**, nunca una sentencia suelta lanzada a mano ([oracle-proyecto.instructions.md](oracle-proyecto.instructions.md)).
- **Sin credenciales en órdenes ni en archivos**: la conexión es una conexión guardada, una cartera (*wallet*) o variables de entorno. El arnés bloquea las contraseñas en el texto.
- **Entorno:** APEX 26.1 con APEXlang (la aplicación se guarda y se edita como archivos `.apx` y se valida con `apex validate`; ver [oracle-apex.instructions.md](oracle-apex.instructions.md)) y **sin MCP**: ninguna herramienta `mcp__*`. Las órdenes de SQLcl que cambian estado no se autorizan solas ([oracle-proyecto.instructions.md](oracle-proyecto.instructions.md)).
- **Las herramientas del proyecto mandan**: SQLcl (26.1 o posterior para APEXlang), SQL Developer para VS Code, Liquibase o Flyway y utPLSQL.
- **Convenciones**: las del código existente. Si no hay, las de [oracle-plsql.instructions.md](oracle-plsql.instructions.md).

## Instrucciones de Oracle

| Archivo | Qué manda |
|---|---|
| [oracle-plsql.instructions.md](oracle-plsql.instructions.md) | Paquetes, tipos, errores, SQL dinámico seguro, transacciones y bloqueos, rendimiento por conjuntos. |
| [oracle-apex.instructions.md](oracle-apex.instructions.md) | APEX 26.1 con APEXlang, APEX delgado, funciones de IA con decisión escrita, seguridad de la aplicación, errores al usuario. |
| [oracle-ords.instructions.md](oracle-ords.instructions.md) | Servicios REST con ORDS. |
| [oracle-pruebas.instructions.md](oracle-pruebas.instructions.md) | Pruebas con utPLSQL. |
| [oracle-proyecto.instructions.md](oracle-proyecto.instructions.md) | Estructura del repositorio, migraciones, versiones, conexión. |
| [observabilidad.instructions.md](observabilidad.instructions.md) | Traza de extremo a extremo hasta la sesión de base de datos. |

## Prácticas declaradas (registro)

| Fecha | Práctica | Dónde vive |
|---|---|---|
| 2026-11-13 | Programador Oracle (PL/SQL, APEX, ORDS) con la metodología declarada del equipo, a partir del manual aportado por el usuario. | Este archivo y los `oracle-*` |
| 2026-11-14 | Crítica y correcciones del Programador Oracle: APEX 24 sin MCP, perfil de órdenes sin SQLcl automático, `dist/releases` protegido, contrato de interfaz para el rojo, puertas `USER_ERRORS`/`PLSQL_WARNINGS`/CODESCAN, integridad declarativa. | `oracle-*`, `politica.json` |
| 2026-11-13 | Se extienden a Oracle las prácticas generales del equipo: documentar, avisar antes de borrar, fases atómicas, autorización ante riesgo, cabecera de auditoría, CHANGELOG, registro de decisiones y TDD. | Premisas y `proceso-comun` |
| 2026-11-21 | Cambio de versión decidido por el usuario: APEX 26.1 con APEXlang (sustituye a «APEX 24 sin APEXlang»). El agente edita los `.apx`, valida con `apex validate` e importar cuenta como desplegar; las funciones de IA de APEX, solo con decisión escrita. Sigue sin MCP. | [oracle-apex.instructions.md](oracle-apex.instructions.md), `seguridad-minimos`, `politica.json` |
| 2026-11-22 | APEX: skills oficiales de Oracle copiadas en el paquete (`--oracle`), inventario de la versión antes de escribir `.apx`, `tools/apex_validar.py` en el perfil y estilo de la empresa con `cencora-apex.css`. | `oracle-apex`, `interfaz-cencora`, `skills/oracle-apex/` |
| 2026-11-18 | Estándar de documentación en el código (PLDoc, `COMMENT ON`, comentarios internos que explican qué hace y para qué sirve), en lenguaje humano. | [documentacion-codigo.instructions.md](documentacion-codigo.instructions.md) |

## Fuentes de referencia

Se consultan solo si hace falta, citando la fuente:
- Documentación oficial de Oracle Database de la versión del proyecto: *PL/SQL Language Reference*, *Database Development Guide*, *SQL Language Reference*.
- Documentación oficial de Oracle APEX y de ORDS de la versión del proyecto.
- Documentación de utPLSQL v3.

## Conocimiento ya extraído

- 2026-11-13: `KNOWLEDGE_ORACLE_PLSQL_APEX` (cuatro versiones, aportado por el usuario). Se ha unido lo útil:
  - estructura de paquetes y `%TYPE`;
  - variables de enlace frente a concatenación;
  - prohibición de `WHEN OTHERS THEN NULL`;
  - procesamiento masivo;
  - APEX delgado;
  - ORDS que delega en paquetes;
  - utPLSQL v3.
  
  **Correcciones**, porque sus ejemplos «correctos» no lo eran:
  - La transferencia solo bloqueaba la cuenta origen (interbloqueo con operaciones cruzadas) y no comprobaba que la cuenta destino existiera.
  - El proceso masivo hacía `COMMIT` dentro del bucle con el cursor abierto (riesgo de ORA-01555) cuando una sola sentencia bastaba.
  - APEX mostraba `SQLERRM` al usuario.
  - Las pruebas dependían de datos ya existentes en la base.
  - La fachada devolvía códigos de error en parámetros de salida mientras el resto lanzaba excepciones.
  
  El manual no es referencia viva.
