# Python + FastMCP

Los fragmentos muestran la forma de la solución. FastMCP cambia entre versiones (por ejemplo, las versiones recientes usan `httpx2.AsyncClient` en `from_openapi` y aceptan `httpx` con aviso de obsoleto; los módulos de middleware y auth se han reorganizado). Comprueba en la documentación de la versión fijada en el proyecto los nombres exactos antes de escribir.

## Estructura

```
mcp-gateway/
├── pyproject.toml            # versiones fijadas
├── catalogo-apis.yaml
├── src/gateway/
│   ├── main.py               # crea el gateway, auth, middleware, monta módulos, run http
│   ├── config.py             # settings desde variables de entorno
│   ├── catalogo.py           # carga y valida catalogo-apis.yaml
│   ├── salida_auth.py        # credencial técnica (client credentials) con caché
│   ├── permisos.py           # consulta tablas de permisos + caché TTL
│   ├── middleware.py         # autorización, auditoría, límites de tamaño
│   └── modulos/
│       ├── pedidos.py        # desde OpenAPI de APIM
│       ├── clientes.py       # manual
│       └── ords_almacen.py   # ORDS
└── tests/
```

## Gateway principal

```python
from fastmcp import FastMCP
from fastmcp.server.auth import RemoteAuthProvider
from fastmcp.server.auth.providers.azure import AzureJWTVerifier
from pydantic import AnyHttpUrl

verifier = AzureJWTVerifier(
    client_id=settings.entra_client_id,
    tenant_id=settings.entra_tenant_id,
    required_scopes=["access_as_user"],
)
auth = RemoteAuthProvider(
    token_verifier=verifier,
    authorization_servers=[AnyHttpUrl(f"https://login.microsoftonline.com/{settings.entra_tenant_id}/v2.0")],
    base_url=settings.public_base_url,
)

gateway = FastMCP("Gateway MCP corporativo", auth=auth)
gateway.add_middleware(AutorizacionMiddleware(catalogo, permisos))
gateway.add_middleware(AuditoriaMiddleware())

for api in catalogo.apis:              # solo las que tienen autorizacion definida
    gateway.mount(construir_modulo(api), namespace=api.prefijo)

if __name__ == "__main__":
    gateway.run(transport="http", host="0.0.0.0", port=settings.port)
```

Si la validación del token la hace otro componente (p. ej. el propio APIM delante), usa solo un verificador JWT (`JWTVerifier` con JWKS/issuer/audience) y no dupliques el flujo OAuth.

## Credencial técnica de salida

Un `httpx.Auth` (o el equivalente de la versión) que pide un token por client credentials a APIM/Entra, lo cachea hasta poco antes de caducar y lo añade a cada petición. Añade también la cabecera de suscripción de APIM si aplica. Un cliente HTTP por API, con `base_url` de APIM, `timeout` explícito y límite de conexiones.

## Módulo desde OpenAPI (lista blanca)

```python
from fastmcp import FastMCP
from fastmcp.server.providers.openapi import MCPType, RouteMap

def construir_modulo_openapi(api, spec: dict, client) -> FastMCP:
    permitidas = set(api.operaciones)           # operationId de la lista blanca

    def solo_lista_blanca(route, mapped_type):
        # Excluye todo lo que no esté en el catálogo, sea GET o no.
        return mapped_type if route.operation_id in permitidas else MCPType.EXCLUDE

    return FastMCP.from_openapi(
        openapi_spec=spec,
        client=client,
        name=api.nombre,
        route_maps=[RouteMap(methods="*", mcp_type=MCPType.TOOL)],  # todo como tool...
        route_map_fn=solo_lista_blanca,                              # ...pero filtrado
        mcp_names=api.renombrados,             # operationId -> nombre claro
        forward_client_headers=False,          # no reenviar cabeceras del cliente MCP
        validate_output=False,                 # las specs de APIM suelen ser inexactas
    )
```

- Usa `mcp_component_fn` para reescribir descripciones y fijar anotaciones `readOnlyHint=True`.
- Las specs de SAP (OData convertidas) son enormes: reducir la spec a las rutas de la lista blanca antes de pasarla también acelera el arranque.
- Si una operación necesita limpieza de respuesta (OData `d.results`, paginación), escríbela a mano en lugar de autogenerarla.

## Módulo manual

```python
from typing import Annotated
from pydantic import Field
from mcp.types import ToolAnnotations

clientes = FastMCP("Clientes")
SOLO_LECTURA = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)

@clientes.tool(annotations=SOLO_LECTURA)
async def obtener_ficha(
    codigo_cliente: Annotated[str, Field(description="Código de cliente SAP, p. ej. 0001002345")],
) -> dict:
    """Devuelve la ficha de un cliente: datos generales, condiciones de pago y contactos. Úsala antes de consultar pedidos si necesitas el nombre o las condiciones."""
    r = await http_clientes.get(f"/clientes/{codigo_cliente}")
    r.raise_for_status()
    return limpiar_ficha(r.json())
```

## Middleware de autorización

```python
from fastmcp.server.middleware import Middleware, MiddlewareContext
from fastmcp.server.dependencies import get_access_token
from fastmcp.exceptions import ToolError

class AutorizacionMiddleware(Middleware):
    async def on_call_tool(self, context: MiddlewareContext, call_next):
        token = get_access_token()
        if token is None:
            raise ToolError("No autenticado")
        usuario = token.claims[settings.claim_usuario]          # p. ej. "oid"
        regla = self.catalogo.regla_para_tool(context.message.name)
        if regla is None:
            raise ToolError("Tool sin regla de autorización")    # denegar por defecto
        permitidos = await self.permisos.clientes_de(usuario)

        args = context.message.arguments or {}
        if regla.parametro and args.get(regla.parametro) not in permitidos:
            raise ToolError(f"No tienes acceso al cliente {args.get(regla.parametro)}")

        resultado = await call_next(context)
        return filtrar_resultado(resultado, regla.campo_respuesta, permitidos)
```

`filtrar_resultado` debe tratar tanto el contenido estructurado como el texto del resultado; comprueba en la versión instalada cómo es el objeto de resultado. Si la API no permite filtrar de forma fiable, implementa esa tool a mano y filtra dentro.

## Ejecutar y desplegar
- Desarrollo: `fastmcp run src/gateway/main.py --transport http --port 8000` o `python -m gateway.main`.
- Producción: contenedor con un servidor ASGI (la app HTTP de FastMCP), varias réplicas detrás de un balanceador. Si hay varias réplicas, valida si necesitáis sesiones con afinidad o modo sin estado según la versión.
- Endpoint por defecto `/mcp`; un `/health` sin autenticación para el balanceador.
