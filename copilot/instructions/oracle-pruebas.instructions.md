---
applyTo: "db/tests/**, **/ut_*.sql, **/ut_*.pks, **/ut_*.pkb"
name: "Oracle: pruebas con utPLSQL"
description: "Use when writing or reviewing unit tests for PL/SQL with utPLSQL v3: contrato de interfaz previo para que el rojo falle por aserción, anotaciones, datos propios, excepciones esperadas, aislamiento sin COMMIT y ejecución."
---

# Pruebas con utPLSQL

> **Autoría (TDD).** Las escribe el Probador funcional **antes** de implementar (`tareas.instructions.md`, `pruebas-funcionales.instructions.md`). El Programador Oracle las hace pasar y no las crea ni las toca: viven en `db/tests/`, que es zona del Probador.

## Antes del rojo: contrato de interfaz

En PL/SQL no se puede probar contra un paquete que no compila. Por eso el TDD lleva un paso previo, de la tarea **Programador Oracle** (no del Probador):

1. **Especificación** del paquete (`.pks`) con las firmas acordadas en la arquitectura.
2. **Cuerpo esqueleto** (`.pkb`) que compila y cuyos subprogramas lanzan `RAISE_APPLICATION_ERROR(-20999, 'no implementado')`.
3. Comprobación: `USER_ERRORS` vacío para esos objetos y sin advertencias de `PLSQL_WARNINGS` (`ENABLE:ALL`).

Solo entonces el Probador escribe las pruebas, y el **rojo** solo vale si los paquetes de prueba están `VALID` y las pruebas **fallan por aserción o por `-20999`**, no por «objeto inválido» ni «no existe». Si fallan por compilación, no es rojo: es una prueba (o una firma) mal escrita.

## Reglas

- Un paquete de pruebas por paquete probado (`UT_<PAQUETE>`), con anotaciones de utPLSQL v3: `--%suite`, `--%suitepath`, `--%test(descripción que dice el caso)`.
- **Versión:** utPLSQL 3.2.3 o posterior sobre una base de datos que la soporte; se comprueba la que declare el proyecto.
- **Cada prueba crea sus datos** (`--%beforeeach` o al inicio) y no depende de lo que haya en la base. utPLSQL deshace los cambios de cada prueba por defecto, así que **no se hace `COMMIT`** ni en la prueba ni en el código probado en ese contexto; si el código probado confirma por diseño, se dice en su especificación y se prueba con datos que se limpian explícitamente.
- Una prueba, un comportamiento; `ut.expect(…)` sobre el resultado y el estado que debe quedar.
- **Excepciones esperadas** con `--%throws(-20001)` o por su nombre. Una prueba que espera un error y no lo recibe falla.
- Límites, inválidos y hostiles también aquí (`pruebas-funcionales`): nulos, cero, negativos, longitudes máximas, fechas imposibles, filas que no existen, dos operaciones cruzadas.
- **Ejecución:** con la orden del proyecto (utPLSQL-cli o el ejecutor de SQLcl) contra una conexión de **desarrollo** guardada, sin credenciales en la orden. La orden no se autoriza sola: se pregunta. Informes `junit` y de cobertura si el proyecto los usa.
- Para TDD: `tools/tdd.py rojo|verde … -- <esa orden>`. Antes del rojo, el Programador Oracle revisa las pruebas (modo *revisar pruebas*): es donde se detectan las que usan una API de utPLSQL, un mock o un dato que Oracle no admite.
