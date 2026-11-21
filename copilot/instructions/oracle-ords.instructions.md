---
applyTo: "ords/**"
name: "Oracle: ORDS"
description: "Use when publishing or reviewing REST services with Oracle REST Data Services: módulos que delegan en paquetes, códigos HTTP y errores, paginación, protección con privilegios y OAuth, y versionado de la API."
---

# ORDS

- Cada manejador (*handler*) llama a un paquete y traduce su resultado. La lógica no vive en el bloque del manejador.
- Los módulos se definen con scripts versionados (`ORDS.DEFINE_MODULE`, `DEFINE_TEMPLATE`, `DEFINE_HANDLER`), no a mano en una consola.
- **Respuestas HTTP correctas:** 201 al crear (con la ubicación), 404 si no existe, 400 o 422 si los datos no valen, 409 ante un conflicto. Los errores, en el mismo formato `ProblemDetail` que el resto de APIs del proyecto, sin `SQLERRM`.
- **Seguridad:** todo módulo que no sea público se protege con un privilegio de ORDS y OAuth (credenciales de cliente o el flujo que use el proyecto). Habilitar el acceso automático a una tabla (*AutoREST*) es un cambio de riesgo.
- Listas paginadas siempre. Ninguna consulta sin límite expuesta por REST.
- La API lleva versión en la ruta (`/v1/…`). Un cambio incompatible es una versión nueva, no un cambio en la que ya existe.
- La traza: el manejador recibe la cabecera `traceparent` y la pasa al paquete (`observabilidad.instructions.md`).
