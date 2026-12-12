---
name: mcp-gateway-corporativo
description: Diseña, construye, amplía y revisa el servidor MCP interno por HTTP que agrupa las API de la empresa (OpenAPI publicadas en SAP APIM, API sin especificación, servicios REST de Oracle ORDS), en Python con FastMCP o en Java con Spring AI. Úsala siempre que se hable de crear o modificar un servidor MCP corporativo, añadir una API o un endpoint como tool MCP, exponer servicios de SAP APIM u ORDS a Claude o a agentes, la pasarela o gateway MCP, autenticación Entra ID o permisos por cliente en tools MCP, aunque no se diga literalmente "MCP gateway".
---

# Gateway MCP corporativo

Un único servidor MCP interno, por HTTP (transporte Streamable HTTP), que da a Claude y a los agentes acceso de **solo lectura** a las API de la empresa. Cada API es un módulo independiente que se monta en el gateway con su propio prefijo, de modo que añadir una API nueva no toca las demás.

## Principios que no se negocian (y por qué)

1. **Solo lectura.** En esta fase el gateway solo consulta. Todo lo que no sea una consulta queda excluido por defecto y una operación se publica solo si está en el catálogo. Un modelo que puede escribir en sistemas de negocio necesita aprobaciones que aún no existen.
2. **Doble identidad.** El gateway llama a las API con una **credencial técnica** (vía SAP APIM). La **identidad del usuario** (token de Entra ID) se usa solo para *autorizar*: decidir qué clientes y secciones puede ver, según las tablas internas de permisos. Como la credencial técnica lo ve todo, el gateway es el único punto donde se aplica la seguridad por usuario: si falla, cualquiera vería los datos de cualquier cliente. Por eso la regla es denegar por defecto. Detalle en `references/seguridad-identidad.md`.
3. **Nunca reenviar el token del usuario** a las API de destino ni registrar tokens en logs.
4. **Capa fina y se elige qué se ofrece.** Cada tool es una operación del contrato, con el nombre de su `operationId` (`.claude/rules/api.md`, «El MCP interno»). El gateway no tiene reglas de negocio: solo autoriza, limita y limpia la respuesta. Si hace falta combinar varias llamadas, eso es una operación nueva en el servicio, no lógica en el gateway. Y no se publica todo: un modelo escoge peor entre 300 endpoints que entre 30 bien descritos. Detalle en `references/diseno-tools.md`.
5. **Respuestas acotadas.** Paginación, límite de filas y selección de campos en cada tool, porque una respuesta de 2 MB agota el contexto del modelo y no aporta nada.

## En este paquete de agentes

- La regla `.claude/rules/api.md` manda sobre cómo se preparan las API para MCP; esta skill es cómo se construye el servidor que las agrupa. Si chocan, se pregunta al usuario.
- Las API propias se comprueban con `python tools/check_api.py doc/api/openapi.json` antes de publicarlas en el gateway.
- Desplegar el gateway es caro de deshacer: se consulta antes (`proceso-comun.md`, punto 6).
- Montar o cambiar el gateway es un cambio relevante: pasa por el arquitecto y queda en la memoria de decisiones.

## Flujo de trabajo

### 1. Ver dónde estamos
- Si ya existe el repositorio del gateway, léelo antes de nada (estructura, `catalogo-apis.yaml`, capa de autorización, tests) y **amplíalo siguiendo sus convenciones**; no crees un proyecto paralelo.
- Si no existe, crea el esqueleto según el stack (paso 2).
- Las librerías de MCP cambian rápido (FastMCP y Spring AI han cambiado nombres de clases y clientes HTTP entre versiones). Antes de escribir código, consulta la documentación actual (Context7 si está disponible) de la versión que use el proyecto, y fija versiones en el fichero de dependencias.

### 2. Elegir stack
- **Python + FastMCP**: opción por defecto; la conversión desde OpenAPI (`FastMCP.from_openapi`) ahorra mucho trabajo. Lee `references/python-fastmcp.md`.
- **Java + Spring AI** (starter MCP server WebMVC, protocolo STREAMABLE): si el equipo o el despliegue es Java. Lee `references/java-spring-ai.md`.
Pregunta solo si el usuario no lo ha dicho y no hay repositorio del que deducirlo.

### 3. Registrar la API en el catálogo
Cada API tiene una entrada en `catalogo-apis.yaml` (plantilla en `assets/catalogo-apis.example.yaml`): nombre/prefijo, tipo de origen, URL base de APIM, credencial técnica (referencia al secreto, nunca el valor), operaciones permitidas y **cómo se aplica la autorización** (qué parámetro o campo identifica al cliente/sección). Una API sin la parte de autorización rellenada no se publica.

### 4. Implementar según el origen
| Origen | Cómo |
|---|---|
| OpenAPI/Swagger en SAP APIM | Descarga la spec, ejecuta `scripts/resumen_openapi.py <spec>` para ver operaciones, métodos y parámetros, elige las de lectura y genera las tools desde la spec con lista blanca de operationId. Renombra y redescribe las tools que lo necesiten. |
| API sin especificación | Tools escritas a mano, una por caso de uso, con parámetros tipados y docstring/descripción clara. Si hay documentación suelta, construye primero una mini-spec OpenAPI propia y trátala como el caso anterior: queda documentada y versionada. |
| Oracle ORDS | ORDS puede publicar OpenAPI de sus módulos (catálogo `open-api-catalog`); compruébalo en vuestra instancia y, si existe, trátala como OpenAPI. Si no, a mano. Ojo con la paginación propia de ORDS (`limit`, `offset`, `hasMore`, `items`): normalízala. |
| Mezcla | Un módulo por API con su origen; todos montados en el mismo gateway. |

Algunas API hacen búsquedas con POST. Solo se publican si están explícitamente en la lista blanca del catálogo y marcadas como consulta.

### 5. Autorización por usuario
Aplica la capa descrita en `references/seguridad-identidad.md` a **todas** las tools, incluidas las autogeneradas: validar el token de Entra ID, resolver los permisos del usuario (con caché corta), comprobar los parámetros de cliente/sección antes de llamar y filtrar la respuesta después. Registra una traza de auditoría por llamada.

### 6. Pruebas
Sigue `references/pruebas.md`: tests de la capa de autorización (incluido el caso "usuario intenta ver un cliente ajeno"), prueba con MCP Inspector contra el servidor HTTP y una prueba real desde Claude con preguntas de negocio.

### 7. Antes de dar el trabajo por terminado
- [ ] Ninguna tool hace escrituras; todas llevan `readOnlyHint=true`.
- [ ] Cada tool nueva aplica autorización y tiene un test que demuestra que bloquea a un usuario sin permiso.
- [ ] No se reenvían cabeceras del cliente MCP a las API (solo una lista blanca, p. ej. id de correlación).
- [ ] Secretos fuera del código (variables de entorno o almacén de secretos).
- [ ] Respuestas limitadas en tamaño, con paginación.
- [ ] Nombres de tools con prefijo de la API y descripciones que dicen cuándo usarla.
- [ ] Catálogo actualizado y README con cómo conectar un cliente.
- [ ] Errores devueltos como mensajes comprensibles para el modelo, sin trazas internas ni datos sensibles.

## Forma de entregar
Cuando añadas una API, resume al final: tools nuevas (nombre y para qué), qué operaciones se dejaron fuera y por qué, cómo se aplica la autorización y qué tests se añadieron. Si algo de la autorización no está claro (por ejemplo, qué campo identifica al cliente en una respuesta), pregunta antes de publicar la tool en lugar de suponerlo.
