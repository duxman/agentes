# Pruebas

## 1. Tests automáticos (obligatorios para cada API nueva)
- **Autorización, caso permitido:** usuario con permiso sobre el cliente A pide datos de A → la API se llama y devuelve datos.
- **Autorización, caso denegado:** el mismo usuario pide el cliente B → error claro y **la API no se llama** (verificar con mock).
- **Filtrado de respuesta:** la API (mock) devuelve registros de A y B → el resultado solo contiene A.
- **Sin token / token caducado / audiencia incorrecta** → 401.
- **Denegar por defecto:** una tool registrada sin regla en el catálogo hace fallar el arranque o el test de inventario.
- **Solo lectura:** test de inventario que lista todas las tools y comprueba `readOnlyHint=true` y que ninguna procede de una operación no permitida.
- **Tamaño:** una respuesta grande (mock) se trunca y lleva indicador de paginación.

En Python, el cliente en memoria de FastMCP (`fastmcp.Client(gateway)`) permite llamar a las tools sin levantar HTTP; para auth, sustituye el verificador por uno de prueba. En Java, `@SpringBootTest` con JWT de prueba (`spring-security-test`, `jwt()`).

## 2. MCP Inspector contra el servidor HTTP
```
npx @modelcontextprotocol/inspector
```
Transporte Streamable HTTP, URL `http://localhost:8000/mcp`, cabecera `Authorization: Bearer <token de prueba>`. Revisa: lista de tools con nombres y descripciones legibles, esquemas de parámetros, una llamada permitida y una denegada.

## 3. Prueba real con Claude
Conecta el gateway como conector/servidor MCP remoto y haz 3-5 preguntas de negocio reales ("¿qué pedidos abiertos tiene el cliente X este mes?"). Observa si elige la tool correcta a la primera, cuántas llamadas hace y si el resultado cabe bien. Si se equivoca de tool, el problema suele ser la descripción o la existencia de tools solapadas: corrígelo en el diseño, no con más instrucciones.
