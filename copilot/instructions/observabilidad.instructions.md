---
applyTo: "**/*.java, **/application*.yml, **/application*.properties, **/logback*.xml, **/*.pks, **/*.pkb, **/*.sql"
name: "Observabilidad: trazas, logs estructurados y datos personales"
description: "Use when a change adds or reviews tracing, structured logging, correlation with the database, metrics or masking of personal data: trazas W3C de extremo a extremo (de HTTP a Oracle), logs JSON, qué no se registra, y cómo propagar la traza a la sesión de base de datos sin abrir otra conexión."
---

# Observabilidad

Complementa los niveles y el fichero de log de `java-logging.instructions.md` y `python-logging.instructions.md`. Aquí van la traza de extremo a extremo y los datos que nunca se registran.

Extraído el 2026-11-13 de los manuales de observabilidad y resiliencia aportados por el usuario (cuatro versiones), con correcciones: ver «Conocimiento ya extraído» en `java.instructions.md`.

## Traza de extremo a extremo

- **Un único identificador de traza** por petición, en el formato W3C Trace Context (cabecera `traceparent`). Se recibe si viene y se crea si no; nunca se inventa uno local (`"LOCAL-" + hora`) que rompa la cadena.
- En Spring Boot, la integración de trazas que gestiona Boot (Micrometer Tracing con OpenTelemetry) **propaga la traza y la pone en el MDC** (`traceId`, `spanId`). No se escriben interceptores manuales para eso.
- Las llamadas salientes (`RestClient`, colas) propagan la traza con los clientes instrumentados por Boot. Un hilo propio o un `@Async` sin propagación pierde la traza: se usa el ejecutor que la propaga.
- **Hasta la base de datos, en la misma conexión.** Para que la sesión de Oracle muestre la traza, se marca **la conexión que usa la transacción**, no otra pedida al pool:
  - desde Java, con las métricas de extremo a extremo del controlador JDBC de Oracle (`Connection.setClientInfo` con las claves `OCSID.CLIENTID`, `OCSID.MODULE`, `OCSID.ACTION`; comprobar en la documentación de la versión del controlador del proyecto), aplicadas cuando el pool entrega la conexión y limpiadas cuando vuelve;
  - o desde PL/SQL, recibiendo la traza como parámetro y llamando a `DBMS_SESSION.SET_IDENTIFIER` o `DBMS_APPLICATION_INFO` al empezar, dentro de la misma llamada.
  - **Nunca** se abre otra conexión solo para fijar esos datos: se fijarían en una sesión que la transacción no usa.

## Logs estructurados

- En producción, una línea JSON por evento con, como mínimo: fecha con zona, nivel, servicio, `traceId`, `spanId`, mensaje y campos con nombre. En Spring Boot, con el log estructurado de Boot (`logging.structured.format.*`), sin plantillas a mano.
- Un evento, una línea: nada de trazas de excepción partidas en varias líneas fuera del JSON.
- Los datos van en campos, no concatenados en el mensaje, para poder buscarlos.

## Lo que nunca se registra (OWASP)

- Contraseñas, tokens, claves, números de tarjeta completos, datos de salud ni documentos de identidad. Las cuentas y los teléfonos se enmascaran (`CTA-***4821`).
- Cuerpos completos de petición o respuesta que puedan llevarlos: se registran sus identificadores.
- El enmascarado está en un único sitio (el serializador del log o el DTO de log), no repartido en cada `log.info`.
- La respuesta al usuario no lleva trazas internas; lleva el identificador de traza para que soporte encuentre el log.

## Métricas y salud

- Salud y métricas con Actuator. Solo se exponen los endpoints que hacen falta, protegidos.
- Las métricas de negocio importantes (operaciones por minuto, fallos por tipo) se publican como métricas con nombre, no se deducen leyendo logs.
