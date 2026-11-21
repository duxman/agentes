---
applyTo: "apex/**, **/f*.sql"
name: "Oracle: APEX"
description: "Use when building or reviewing Oracle APEX 24.x applications: interfaz delgada que delega en paquetes, exportación como código fuente, variables de enlace, escape de salida, protección del estado de sesión, autorización y errores al usuario sin datos internos."
---

# APEX (24.x)

> Este proyecto usa **APEX 24.x**. No existen en esta versión APEXlang ni las utilidades de validación de la 26.x: no se proponen. Si el proyecto cambia de versión, manda la que declare y se revisa este archivo.

- **Interfaz delgada.** Procesos de página, validaciones y llamadas AJAX solo convierten los elementos de página y llaman a un paquete. La regla de negocio no vive en APEX: así se prueba con utPLSQL y la reutilizan ORDS y Java.
- **La exportación es el código fuente.** Se exporta con la herramienta del proyecto (SQLcl `apex export` con exportación dividida, o la de SQLcl Projects) tras cada cambio hecho en el Generador. Lo que no está exportado no existe.
  - **No se edita a mano** la exportación SQL de la aplicación: el formato no es un contrato estable y un cambio a mano puede no importarse o importarse distinto. Los cambios se hacen en el Generador (o los hace el usuario) y se vuelven a exportar; el agente **revisa el diff** de la exportación, no lo escribe.
  - Los archivos de la exportación que no son de la aplicación (JavaScript, CSS, SQL propios) sí se pueden editar y se prueban.
  - Si hay que escribir lógica, va a **paquetes de base de datos** (`db/packages/`), no a bloques PL/SQL dentro de la página.
- **Seguridad:**
  - Variables de enlace (`:P10_ITEM`) en SQL y PL/SQL. **Nunca** la sustitución `&P10_ITEM.` dentro de una consulta o un bloque: es inyección y no se puede escapar a posteriori.
  - Salida escapada: `apex_escape.html` (o el escape de la región) para todo valor que llegue del usuario. Desactivar el escape solo con un valor controlado por el desarrollador y dicho en el código.
  - **Protección del estado de sesión** activada en páginas, elementos y enlaces (suma de comprobación); los elementos de contraseña, sin estado de sesión.
  - Esquemas de autorización en páginas, regiones, botones y procesos. Una autorización solo de interfaz no protege el servicio: el paquete también comprueba.
  - Sin credenciales ni URL de entorno en la aplicación: sustituciones o parámetros de aplicación por entorno.
- **Errores al usuario:** un mensaje comprensible, sin `SQLERRM` ni nombres internos, mediante la función de tratamiento de errores de la aplicación (`apex_error`). El detalle va al log con la traza.
- Validaciones de formato (obligatorio, número, fecha) en APEX; las reglas de negocio, en el paquete, que las comprueba aunque APEX ya lo haya hecho.
- Depuración con `apex_debug`; nunca el nivel más alto en producción.
- **Auditoría de la aplicación:** APEX-SERT (`oracle-samples/apex-sert`) o la revisión del Generador sirven como **auditoría humana** antes de liberar: el agente no la da por pasada ni la sustituye.
- **Versión:** al empezar el proyecto, y en cada liberación mayor, se consulta en la fuente oficial de Oracle el estado de soporte de la versión de APEX en uso y se deja escrito el plan de actualización en la memoria de decisiones. Nunca de memoria.
