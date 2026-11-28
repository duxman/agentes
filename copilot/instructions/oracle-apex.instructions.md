---
applyTo: "apex/**, **/*.apx, **/f*.sql"
name: "Oracle: APEX"
description: "Use when building or reviewing Oracle APEX 26.1 applications: APEXlang (.apx) como código fuente editable y validado, interfaz delgada que delega en paquetes, variables de enlace, escape de salida, protección del estado de sesión, autorización, funciones de IA con decisión escrita y errores al usuario sin datos internos."
---

# APEX (26.1, con APEXlang)

> Este proyecto usa **APEX 26.1** y su lenguaje de definición de aplicaciones, **APEXlang** (decisión del usuario del 2026-11-21). APEXlang es texto legible (archivos `.apx`) pensado para que lo editen personas y agentes de IA, se versione en Git y lo valide el propio APEX. Si la instancia del proyecto es anterior a 26.1, APEXlang **no existe** en ella: no lo uses, dilo en la entrega y aplica la regla de la exportación SQL de más abajo hasta que el usuario decida.

## APEXlang es el código fuente

- **La aplicación vive en el repositorio como APEXlang**, en `apex/<alias>/` (con `application.apx`, las páginas en `pages/` y `.apex/apexlang.json`). Lo que no está en el repositorio no existe.
- **Se obtiene exportando** con SQLcl, conectado al esquema de análisis del espacio de trabajo de **desarrollo**: `apex export -applicationid <id> -exptype APEXLANG -dir apex -force`. El `-force` quita del repositorio los archivos huérfanos de una exportación anterior: revisa el diff antes de dar por buena la exportación, porque un archivo que desaparece puede ser una página que alguien borró en el Generador. También vale la exportación de SQL Developer para VS Code o la del Generador.
- **El agente sí edita los `.apx`.** Es la razón de usar la 26.1. Reglas:
  - Cambios pequeños y de una funcionalidad, como cualquier tarea. Una página por archivo: no reordenes ni reformatees lo que no cambias, para que el diff se lea.
  - **No edites a mano** `.apex/apexlang.json` (guarda la versión de APEXlang con la que se valida e importa) ni los identificadores internos que genera la exportación. Los identificadores estáticos (`staticId`) que tú añadas, sí, y con nombre legible.
  - Si un cambio es más fácil y seguro en el Generador (un asistente, un tema, un componente complejo), lo dices: lo hace el usuario, se vuelve a exportar y tú **revisas el diff**.
- **Validar es la puerta mínima**: tras cada cambio, `py -3 tools/apex_validar.py apex/<alias>` (o `apex validate -input apex/<alias>` en SQLcl). Un error de compilación de APEXlang es un fallo de la tarea; un aviso se corrige o se justifica en la ficha. Validar no prueba el comportamiento: las pruebas siguen siendo las de `oracle-pruebas` y la prueba funcional.
- **Importar es desplegar.** `apex import -input apex/<alias>` (o, para un cambio pequeño, solo los archivos tocados con `-files pages/p00003-....apx`) se propone y **siempre pregunta**, y solo contra **desarrollo**. La importación valida antes; si valida con errores, no se importa nada.
- **Cambio de versión de APEX** (por ejemplo, de 26.1 a 26.2): se instala la versión nueva, se vuelve a exportar con `-force` y el diff, que puede ser grande porque cambia la estructura de archivos, va en un commit propio, sin otros cambios mezclados.
- **Validar en Windows:** `py -3 tools/apex_validar.py apex/<alias>`, tal cual (sin `SQLCL_BIN=` ni `JAVA_TOOL_OPTIONS=` delante: `SQLCL_BIN` la define el usuario en su entorno y la herramienta ya arranca SQLcl en inglés). Arranca SQLcl con `/nolog` (sin conexión) y solo da por buena «Validation successful», porque SQLcl puede informar de errores y salir con 0. Está autorizada en el perfil `oracle`. Los scripts `.sh` de las skills de Oracle no se usan: necesitan bash.
- **Saltos de línea LF.** SQLcl rechaza los `.apx` con CRLF, y en Windows git puede dejar así los ejemplos de las skills. `apex_validar.py` dice qué archivos tienen CRLF; con `--lf` los pasa a LF.
- **Importar desde App Builder** (cuando no hay conexión de SQLcl con el espacio de trabajo, como en apex.oracle.com): `py -3 tools/apex_empaquetar.py apex/<alias>` deja en `dist/` el zip con la aplicación en la raíz y en LF (con `--sql`, también los scripts). Exige `supporting-objects/` y `deployments/default.json`: sin ellos, el importador de 26.2 da «Error processing computation» aunque `apex validate` pase (PoC de APEX, 2026-11-22). Importar lo hace el usuario.
- **Las órdenes van por línea de órdenes o por SQL Developer para VS Code**, nunca por MCP (no está permitido, tampoco el servidor MCP de SQLcl).

## Skills oficiales de Oracle (APEXlang)

- Vienen en el paquete, copiadas de `github.com/oracle/skills` (licencia UPL, origen y fecha en `skills/oracle-apex/LEEME.md`), y se instalan con `instalar_agentes.py --oracle` en `.claude/skills/apex/`, que leen Claude Code y Copilot. No se instalan con `skills sync` ni se editan en el proyecto.
- **Antes de escribir o cambiar un `.apx`, se leen**: `apex/SKILL.md` → `apexlang-router` → el **inventario de la versión** (`apexlang-26-1-inventory`: componentes, propiedades y valores válidos) y, si hace falta un patrón, los **ejemplos** de la misma versión. El inventario manda sobre la memoria del modelo: una propiedad que no está en él no se escribe.
- **Versión:** la dice `mmdVersion` de `.apex/apexlang.json`. Si no se puede saber, se usa **26.1**, la del proyecto (el router de Oracle propone 26.2 por defecto: aquí no). Antes de escribir, se confirma con el usuario la versión de la instancia donde se importará: un APEXlang 26.1 no se importa en 26.2 (apex.oracle.com ya está en 26.2.1). Si no coinciden, se para y se dice. No se mezclan inventarios de versiones distintas. Si falta el de la versión, se para y se dice.
- **Al actualizar APEX** (26.2 o posterior): se actualizan las skills del paquete desde el repositorio de Oracle, se instala con `--oracle --forzar`, se vuelve a exportar con `-force` y se revisa `cencora-apex.css` (`interfaz-cencora`).
- **Exportación SQL (solo si el proyecto no está en 26.1):** se exporta con `apex export` dividida y **no se edita a mano**; el agente revisa el diff. Los archivos que no son de la aplicación (JavaScript, CSS, SQL propios) sí se pueden editar y se prueban.

## Diseño

- **Estilo de la empresa:** Universal Theme con Vita y la capa `cencora-apex.css` cargada en `application.apx`; nada de colores en Theme Roller ni CSS en línea en las páginas. Reglas en `interfaz-cencora.instructions.md` («APEX»).
- **Interfaz delgada.** Procesos de página, validaciones y llamadas AJAX solo convierten los elementos de página y llaman a un paquete. La regla de negocio no vive en APEX (tampoco en un bloque PL/SQL dentro de un `.apx`): va a **paquetes de base de datos** (`db/packages/`), así se prueba con utPLSQL y la reutilizan ORDS y Java.
- **Funciones de IA de la 26.1** (agentes de IA y sus herramientas, informes interactivos con lenguaje natural, asistentes del Generador): se usan **solo con decisión escrita** en la arquitectura, que diga qué servicio de IA, qué datos le llegan y quién puede usarlo. Cada herramienta que expone un agente de IA llama a un paquete que comprueba la autorización como cualquier proceso; el agente de IA no tiene más permisos que el usuario que lo usa. Es una decisión de seguridad: se registra como SEG-n (`seguridad-minimos`).

## Seguridad

- Variables de enlace (`:P10_ITEM`) en SQL y PL/SQL. **Nunca** la sustitución `&P10_ITEM.` dentro de una consulta o un bloque: es inyección y no se puede escapar a posteriori. Vale igual dentro de un `.apx`.
- Salida escapada: `apex_escape.html` (o el escape de la región) para todo valor que llegue del usuario. Desactivar el escape solo con un valor controlado por el desarrollador y dicho en el código.
- **Protección del estado de sesión** activada en páginas, elementos y enlaces (suma de comprobación); los elementos de contraseña, sin estado de sesión.
- Esquemas de autorización en páginas, regiones, botones y procesos. Una autorización solo de interfaz no protege el servicio: el paquete también comprueba.
- Sin credenciales ni URL de entorno en la aplicación ni en los `.apx`: sustituciones o parámetros de aplicación por entorno.

## Errores, depuración y auditoría

- **Errores al usuario:** un mensaje comprensible, sin `SQLERRM` ni nombres internos, mediante la función de tratamiento de errores de la aplicación (`apex_error`). El detalle va al log con la traza.
- Validaciones de formato (obligatorio, número, fecha) en APEX; las reglas de negocio, en el paquete, que las comprueba aunque APEX ya lo haya hecho.
- Depuración con `apex_debug`; nunca el nivel más alto en producción.
- **Auditoría de la aplicación:** APEX-SERT (`oracle-samples/apex-sert`) o la revisión del Generador sirven como **auditoría humana** antes de liberar: el agente no la da por pasada ni la sustituye. Que `apex validate` pase no es una auditoría de seguridad.
- **Versión:** al empezar el proyecto, y en cada liberación mayor, se consulta en la fuente oficial de Oracle el estado de soporte de la versión de APEX en uso y se deja escrito el plan de actualización en la memoria de decisiones. Nunca de memoria.
