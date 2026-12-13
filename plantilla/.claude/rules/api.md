---
paths:
  - "**/*.py"
  - "**/*.java"
  - "**/*.cls"
  - "**/*.pks"
  - "**/*.pkb"
  - "ords/**"
  - "**/openapi*.json"
  - "**/openapi*.yaml"
  - "**/openapi*.yml"
  - "**/*.graphql"
  - "**/*.graphqls"
  - "doc/api/**"
  - "doc/arquitectura/**"
---

# API: todo lo que se construye se ofrece por una API, preparada para MCP

Decidido por el usuario el 2026-12-07: **se apifica siempre**, y las API se hacen **compatibles con MCP en la medida de lo posible**, porque la idea es tener **un MCP interno, nuestro**, por el que los agentes de la empresa usen lo que construimos. Vale para cualquier tecnología del equipo. Lo propio de cada una sigue en su regla (`java-spring.md`, «API REST y errores»; `oracle-ords.md`); aquí va lo común.

## Reglas

1. **Todo lo que se construye se puede usar por una API**, no solo por una pantalla. Lo que una persona hace en la interfaz lo puede hacer otro programa por la API, con los mismos permisos y las mismas reglas.
2. **La lógica vive en un servicio, y la pantalla y la API lo llaman.** Ni la pantalla ni el punto de entrada de la API tienen reglas de negocio propias. Una regla escrita en una página, en un controlador o en un manejador no está apificada.
3. **El contrato está escrito y en el repositorio:** `doc/api/openapi.json` (REST) o `doc/api/schema.graphql`. Se escribe a mano o se exporta del código, pero el archivo se sube y dice lo mismo que responde el servicio. Mejor en JSON: las herramientas del paquete lo leen sin instalar nada (para YAML hace falta PyYAML). Es la documentación de la API: no se escribe otro documento que la repita.
4. **REST con OpenAPI por defecto.** Otro estilo, solo con motivo («Qué estilo»).
5. **Preparada para MCP:** cada operación se puede ofrecer tal cual como herramienta a un agente de IA («Preparada para MCP»).
6. **El MCP es interno y nuestro:** lo que se construye se ofrecerá a los agentes por un servidor MCP propio, no por un servicio de terceros («El MCP interno»).
7. **El contrato no cambia en silencio.** Quitar o renombrar una operación, un campo o un valor, o cambiar un tipo, es un cambio de riesgo (`proceso-comun.md`, punto 4): se pregunta antes, y lo incompatible va en una versión nueva.

## A qué se aplica

| Proyecto | Cómo se cumple |
|---|---|
| Python, Java | El servicio (el caso de uso) y, delante, el punto de entrada de la API. En Java con Spring, `java-spring.md` («API REST y errores»). Si el framework genera el contrato a partir del código, se exporta a `doc/api/` cada vez que cambia. |
| Oracle | El servicio es el paquete PL/SQL. Lo llaman la página de APEX y el manejador de ORDS (`oracle-ords.md`); ninguno de los dos repite la regla. Módulo, plantilla y manejador llevan su comentario (`p_module_comments`, `p_template_comments`, `p_handler_comments`). |
| Salesforce | Lo que ya resuelve la plataforma no se vuelve a exponer. La lógica propia va en una clase de servicio que se ofrece como acción invocable (`@InvocableMethod`) o como Apex REST (`@RestResource`); la llaman igual el componente y los demás sistemas. |
| Frontend | Consume la API del proyecto: no lleva reglas de negocio ni habla con la base de datos. Lo que necesite y la API no dé se pide a quien programa el servidor; no se resuelve en el navegador. |
| Power Automate | Un flujo llama a las API. No es el sitio de la regla de negocio. |
| Firmware | Si el equipo se comunica, su API es el protocolo escrito en «Interfaces y contratos» de la arquitectura. MCP no aplica. |
| C heredado | No se apifica por iniciativa propia: el código que funciona no se moderniza de paso (`c.md`). Si el usuario lo pide, es un programa nuevo que envuelve al antiguo sin tocarlo. |
| PoC | No obliga. Si la PoC pasa a producto, se apifica entonces. |

**No es retroactivo.** En un proyecto que ya existe se apifica lo nuevo; lo que hay no se reescribe de paso (`proceso-comun.md`, punto 1). Si el proyecto ya tiene API, lo nuevo sigue su estilo. Un cambio trivial no añade API.

**No es arquitectura especulativa:** la API es una práctica declarada, y se hace la más simple que sirve. Sigue siendo especulativo lo que la rodea sin que nadie lo pida: una pasarela, varias versiones a la vez o lo mismo en dos estilos.

## Qué estilo

- **REST con OpenAPI,** por defecto. Lo leen las herramientas del paquete (`tools/check_api.py`, `tools/generar_pruebas_api.py`) y es lo más directo de ofrecer por MCP.
- **GraphQL,** cuando quien consume necesita componer en una sola petición datos de muchas entidades relacionadas, y con REST harían falta muchas llamadas. Lo decide el arquitecto, con su alternativa descartada.
- **Otros** (gRPC, mensajes, eventos): solo por decisión de arquitectura, con su contrato también en `doc/api/`.
- **Uno por necesidad.** Lo mismo no se ofrece en dos estilos.

## Toda API

- **Versión** en la ruta (`/v1/…`). Un cambio incompatible es una versión nueva, no un cambio en la que ya existe.
- **Errores** como `ProblemDetail` (RFC 9457): estado HTTP correcto, un `code` estable y un `detail` que dice qué corregir. Nunca un 200 con un error dentro, ni trazas, ni SQL.
- **Listas siempre paginadas** y con filtros. Ninguna respuesta sin límite.
- **Leer no cambia nada.** Un GET solo consulta. Lo que se puede reintentar desde fuera (altas, pagos, envíos) admite clave de idempotencia.
- **Sin estado entre llamadas:** cada petición lleva lo que necesita.
- **Autenticación estándar:** token en la cabecera `Authorization: Bearer`, nunca en la dirección. Permisos por operación y con la identidad de quien llama (`seguridad-minimos.md`; `acceso-empresa.md` si el análisis lo pide). La API no se salta ningún control que tenga la pantalla.
- **Lo largo no deja la llamada colgada:** se lanza, devuelve un identificador y se consulta su estado.
- **Traza:** cabecera `traceparent` (`observabilidad.md`).

## Preparada para MCP

MCP (*Model Context Protocol*) es el estándar con el que un agente de IA usa herramientas de otros sistemas. Una herramienta es un nombre, una descripción y un esquema JSON de entrada (y, si se quiere, de salida), con unas marcas que dicen si solo lee, si destruye y si se puede repetir (especificación 2026-07-28, consultada el 2026-12-07). Una API bien descrita ya es casi eso. Para que cada operación se pueda ofrecer como herramienta sin reescribirla:

| En el contrato | Por qué |
|---|---|
| `operationId` único y estable, con forma de verbo y nombre (`listarPedidos`, `anularPedido`). Solo letras sin acento, cifras, `_`, `-` y `.`; 128 caracteres como mucho. | Será el nombre de la herramienta. |
| `summary` y `description` que dicen qué hace, cuándo se usa y qué devuelve, para quien no ve el código. | Es lo único que lee el agente para decidir si la llama. |
| Entrada con esquema: tipo, si es obligatorio, valores permitidos, formato, límites y la descripción de cada parámetro. Ningún objeto sin forma. | Es su esquema de entrada (`inputSchema`). |
| Salida en JSON y con esquema. | Es su esquema de salida (`outputSchema`); un agente lee datos, no HTML. |
| El método dice la verdad: GET no cambia nada, borrar es DELETE, y lo repetible es PUT o lleva clave de idempotencia. | Son las marcas `readOnlyHint`, `destructiveHint` e `idempotentHint`. |
| Respuestas pequeñas: paginación, filtros y solo los campos que hacen falta. | Un agente no puede leer una lista entera. |
| Errores que dicen qué corregir. | El agente lee el error y lo intenta de nuevo, bien. |
| Nada que necesite una pantalla: ni redirecciones a una página, ni captcha, ni sesión de navegador. | Un agente no tiene navegador. |

## El MCP interno

El objetivo, dicho por el usuario el 2026-12-07, es **un MCP interno**: un servidor MCP nuestro, dentro de la empresa, por el que los agentes usan lo que construimos. Por eso toda API se deja preparada.

**Cómo se monta** (decidido por el usuario el 2026-12-12): **uno central**, por HTTP, que agrupa las API de la empresa (OpenAPI de SAP APIM, API sin especificación y ORDS), en **Python o Java**, y de **solo lectura** al principio. Llama a las API con una **credencial técnica** y usa la **identidad del usuario** (token de Entra ID) para autorizar: qué clientes y secciones ve, según las tablas internas de permisos. Cómo se construye está en la skill `mcp-gateway-corporativo`. Dónde corre y la tecnología concreta de cada despliegue siguen siendo una pregunta para el usuario mientras no estén escritas en el `CLAUDE.md` o la arquitectura de ese proyecto. Aparte del central, nadie monta uno por su cuenta: un proyecto ofrece sus API a través del central. Cada proyecto deja hecho lo que no depende de eso: la API preparada y, en «Interfaces y contratos», qué operaciones se ofrecen.

Se monte como se monte, cumple esto:

- **Es interno:** se llega a él solo desde dentro de la empresa. No se publica en internet ni se apoya en un servicio de terceros.
- **Es una capa fina sobre el mismo servicio,** sin reglas de negocio propias: solo autoriza, limita el tamaño y limpia la respuesta. Cada herramienta es una operación del contrato, con su mismo nombre.
- **Se elige qué se ofrece.** Las lecturas, por defecto. Lo que escribe, borra o cuesta dinero, solo con decisión escrita y marcado como tal.
- **Con los permisos de quien usa el agente.** El servidor llama a las API con una credencial técnica, pero cada llamada se autoriza con la identidad del usuario: antes de llamar comprueba que puede ver el cliente o la sección pedidos, y después filtra lo que no puede ver. Como la credencial técnica lo ve todo, se deniega por defecto: una herramienta sin regla de autorización no se ofrece. (Sustituye, el 2026-12-12, a «nunca con un usuario de servicio que lo ve todo».) Por HTTP, el token del usuario va en `Authorization: Bearer` y tiene que estar emitido para ese servidor: no se acepta el de otro ni se reenvía a las API.
- **El error de una herramienta va en su resultado** (`isError`), con un texto que dice qué corregir.
- **Transporte:** los de la especificación, `stdio` (el agente lo lanza en el mismo equipo) o HTTP. Cuál, y la versión del SDK, los propone el arquitecto con su fuente oficial; nunca de memoria.
- **Se prueba y se documenta como el resto,** y lo que un agente hace por él queda en el registro, con su traza.

**MCP de terceros, no; el nuestro, sí.** Las reglas de Oracle y de Power Automate dicen «sin MCP» (`oracle-proyecto.md`, `power-automate.md`): hablan de las herramientas MCP que usa **el agente que programa** para trabajar, y siguen en pie. No impiden que **lo que se construye** en esos entornos se ofrezca por el MCP interno.

## GraphQL

- El esquema, en `doc/api/schema.graphql`, con su descripción (`"""…"""`) en cada tipo, campo y argumento.
- Una consulta no cambia nada. Lo que cambia algo es una mutación, con nombre de verbo.
- Listas con paginación por cursor, y límite de profundidad y de coste de consulta en el servidor.
- Los errores van en `errors`, cada uno con un `code` estable en `extensions`. Aquí «nunca un 200 con un error» no vale: una respuesta con parte de los datos llega con estado 2xx, y siempre hay que mirar `errors`.
- Para MCP se ofrecen operaciones con nombre y argumentos fijos, no «cualquier consulta»: una herramienta necesita una entrada cerrada.

## Quién hace qué

- **Analista:** no pregunta si se hace API: se hace. Pregunta, si nadie lo ha dicho, qué otros sistemas o agentes van a usar lo que se construye.
- **Arquitecto:** en «Interfaces y contratos», el estilo, dónde está el contrato, cómo se autentica y qué operaciones se ofrecen por el MCP interno.
- **Programador:** el servicio, la API y el contrato al día. Antes de dar la tarea por hecha, `check_api.py` sin errores.
- **Probador:** las pruebas de la API salen del contrato (`python tools/generar_pruebas_api.py doc/api/openapi.json`).

## Cómo se comprueba

- `python tools/check_api.py doc/api/openapi.json` (o la dirección del servicio en marcha). **Error:** operación sin `operationId`, repetido o que no vale como nombre de herramienta; sin `summary` ni `description`; entrada o salida JSON sin esquema o con un objeto sin forma; GET con cuerpo o que no dice qué devuelve. **Aviso:** descripción demasiado corta, parámetro sin descripción, lista sin paginar, operación sin ningún error declarado o que no dice cómo se autentica.
- Al terminar, el verificador lo pasa solo cuando ha cambiado algo de `doc/api/`.
- La herramienta no ve que el contrato coincida con lo que responde el servicio, que la regla no esté en la pantalla ni que el esquema de GraphQL esté descrito. Eso lo mira quien revisa.
