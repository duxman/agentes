---
applyTo: "db/**, apex/**, ords/**, dist/**, **/liquibase*.xml, **/changelog*.xml, **/flyway*.conf"
name: "Oracle: proyecto, migraciones y versiones"
description: "Use when organizing an Oracle project or changing its schema: estructura del repositorio, SQLcl Projects o Liquibase/Flyway, versiones liberadas inmutables, puertas de calidad (USER_ERRORS, PLSQL_WARNINGS, CODESCAN), usuario de mínimo privilegio y conexión sin credenciales."
---

# Proyecto Oracle

## Estructura

En un proyecto existente manda la suya. Si no hay, esta:

| Carpeta | Contenido | Escribe |
|---|---|---|
| `db/packages/` | Especificación (`.pks`) y cuerpo (`.pkb`) de cada paquete | Programador Oracle |
| `db/migrations/` | Cambios de esquema y de datos, versionados | Programador Oracle |
| `db/views/`, `db/triggers/` | Otros objetos de código | Programador Oracle |
| `db/tests/` | Paquetes de prueba utPLSQL | Probador funcional |
| `apex/` | Exportación de las aplicaciones APEX (no se edita a mano; ver `oracle-apex`) | Generador + exportación |
| `ords/` | Definición de los módulos REST | Programador Oracle |
| `dist/releases/<versión>/` | Liberación generada. **Solo lectura**: el arnés bloquea escribirla | Nadie (la genera la herramienta) |

## Herramientas y migraciones

- Si el proyecto usa **SQLcl Projects** (`project init/export/stage/verify/release/gen-artifact`, con Liquibase por debajo), esa es la vía: el esquema se exporta al repositorio, los cambios se preparan (`stage`) y se liberan (`release`) generando `dist/releases/<versión>`. Una versión liberada **no se edita**: se hace otra.
- Si no, Liquibase (la del equipo) o Flyway si el proyecto ya lo usa. **Si no hay ninguna, se sigue como el proyecto lo hace hoy** (sus scripts y su forma de desplegar): introducir Liquibase es solo por petición expresa del usuario, porque puede romper lo que ya funciona. Changesets, rollback, etiqueta `migracion-datos` y línea base de una base existente: `datos-versionado.instructions.md`.
- **El esquema existente no se cambia ni se reestructura** aunque no siga el estándar (`datos-modelado`, §0); lo nuevo se añade al lado con su convención. Migrar datos, solo con autorización del usuario cada vez.
- Una migración publicada no se edita: se escribe otra. Todo cambio es un script versionado y repetible, nunca una sentencia suelta.
- El código (paquetes, vistas) se puede reaplicar sin efectos (`CREATE OR REPLACE`). Las migraciones de datos dicen si se pueden deshacer y cómo; las que borran o transforman datos llevan copia previa o vuelta atrás escrita, y se autorizan.
- **Integridad declarativa primero:** `NOT NULL`, `CHECK`, `UNIQUE`, claves ajenas y columnas virtuales antes que un disparador. Un disparador solo para lo que no se puede declarar (auditoría, valores derivados), documentado, sin lógica de negocio ni `COMMIT`.
- Se usan las órdenes del proyecto. **Ninguna** de las que cambian estado (`project deploy|release|stage`, `lb update|rollback`, `apex import`, ejecución de scripts, `utplsql run`) se autoriza sola: se propone, se pregunta, y solo contra conexiones de **desarrollo**. Producción la despliega el usuario.
- **MCP no está permitido** en este entorno: ninguna herramienta `mcp__*` (tampoco el servidor MCP de SQLcl). Todo va por línea de órdenes, con las reglas de arriba.

## Puertas de calidad (antes de dar la tarea por hecha)

1. Compila: `USER_ERRORS` sin filas para los objetos tocados.
2. `PLSQL_WARNINGS` con `ENABLE:ALL` en desarrollo: sin advertencias nuevas.
3. Análisis estático con **CODESCAN de SQLcl** (reglas de la guía de Trivadis, versión 4.4 congelada: el repositorio original está archivado). Un hallazgo nuevo se corrige o se justifica en la ficha.
4. Pruebas utPLSQL de la tarea en verde (`oracle-pruebas`).
5. En APEX: exportación regenerada y su diff revisado.

## Versiones

- Manda la versión de base de datos, APEX (24.x) y ORDS que declare el proyecto. No se usa nada que esa versión no tenga.
- Si hay que elegir o actualizar, se consulta la fuente oficial de Oracle en ese momento, citando fuente y fecha. **Nunca de memoria.** La decisión va a la memoria de decisiones.

## Conexión y privilegios

- Conexiones guardadas de SQLcl, carteras o variables de entorno. Ninguna orden ni archivo del repositorio lleva usuario y contraseña (el arnés lo bloquea).
- Cada entorno con su conexión. Las órdenes que propone el agente apuntan a desarrollo salvo que el usuario diga otra cosa.
- El usuario de base de datos del agente tiene **mínimo privilegio**: solo su esquema de desarrollo, sin `DBA`, sin `DROP ANY`, sin acceso a otros esquemas. Es la defensa de fondo: el arnés no sustituye a los privilegios de la base.
