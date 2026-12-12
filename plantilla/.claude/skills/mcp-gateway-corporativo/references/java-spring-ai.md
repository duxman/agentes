# Java + Spring AI

Versiones de Java y Spring Boot: las de `.claude/rules/java-version.md` y `java-spring.md` (Spring Boot 4, Java 25 preferido); elige la versión de Spring AI compatible con ellas. Comprueba en la documentación de la versión de Spring AI fijada en el proyecto los nombres exactos: las anotaciones y la seguridad MCP han cambiado entre versiones (SSE está obsoleto desde 2.0.0; usar STREAMABLE).

## Dependencias y configuración

```xml
<dependency>
  <groupId>org.springframework.ai</groupId>
  <artifactId>spring-ai-starter-mcp-server-webmvc</artifactId>
</dependency>
<dependency>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-starter-oauth2-resource-server</artifactId>
</dependency>
<dependency>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-starter-oauth2-client</artifactId>   <!-- credencial técnica de salida -->
</dependency>
```

```properties
spring.ai.mcp.server.name=gateway-mcp-corporativo
spring.ai.mcp.server.protocol=STREAMABLE
spring.ai.mcp.server.capabilities.tool=true
spring.security.oauth2.resourceserver.jwt.issuer-uri=https://login.microsoftonline.com/${ENTRA_TENANT_ID}/v2.0
spring.security.oauth2.resourceserver.jwt.audiences=${ENTRA_CLIENT_ID}
# credencial técnica hacia APIM (client credentials)
spring.security.oauth2.client.registration.apim.client-id=${APIM_CLIENT_ID}
spring.security.oauth2.client.registration.apim.client-secret=${APIM_CLIENT_SECRET}
spring.security.oauth2.client.registration.apim.authorization-grant-type=client_credentials
spring.security.oauth2.client.registration.apim.scope=${APIM_SCOPE}
```

## Estructura

```
gateway/
├── catalogo-apis.yaml
└── src/main/java/.../gateway/
    ├── seguridad/        # SecurityFilterChain (resource server), PermisosService (+ caché), AutorizacionAspect
    ├── salida/           # RestClient por API con OAuth2 client credentials
    ├── catalogo/         # carga y valida catalogo-apis.yaml
    └── modulos/
        ├── pedidos/      # cliente generado desde OpenAPI + tools
        ├── clientes/
        └── ordsalmacen/
```

## Seguridad de entrada
`SecurityFilterChain` con `oauth2ResourceServer(jwt)` y `anyRequest().authenticated()` (dejando `/actuator/health` libre). Si usáis la librería de seguridad MCP de la comunidad de Spring AI (configurador OAuth2 para servidores MCP), sigue su documentación para publicar los metadatos de recurso protegido. Usuario actual dentro de la tool: `SecurityContextHolder.getContext().getAuthentication()` → `Jwt` → claim configurado (`oid`).

## OpenAPI en Java
No hay conversión automática spec→tools equivalente a FastMCP. Opciones:
1. **Recomendada:** generar el cliente con `openapi-generator` (solo las rutas de la lista blanca) y escribir las tools a mano encima. Más código, pero nombres, descripciones y respuestas cuidados.
2. Un "dispatcher" genérico que lea la spec y registre `McpServerFeatures.SyncToolSpecification` programáticamente. Útil para muchas operaciones homogéneas; aplica la misma lista blanca del catálogo.

## Tool

```java
@Service
public class ClientesTools {

    @McpTool(name = "clientes_obtener_ficha",
             description = "Devuelve la ficha de un cliente: datos generales, condiciones de pago y contactos. Úsala antes de consultar pedidos si necesitas el nombre o las condiciones.",
             annotations = @McpTool.McpAnnotations(readOnlyHint = true, destructiveHint = false,
                                                   idempotentHint = true, openWorldHint = false))
    @RequiereCliente(parametro = "codigoCliente")       // anotación propia leída por AutorizacionAspect
    public FichaCliente obtenerFicha(
            @McpToolParam(description = "Código de cliente SAP, p. ej. 0001002345", required = true) String codigoCliente) {
        return clientesApi.ficha(codigoCliente);
    }
}
```

## Autorización
Un aspecto (`@Around` sobre métodos con `@McpTool`) que: obtiene el usuario del `SecurityContext`, carga sus clientes permitidos (`PermisosService` con caché Caffeine, TTL corto), comprueba el parámetro anotado, ejecuta y filtra la respuesta por el campo de cliente. Si un método `@McpTool` no tiene `@RequiereCliente` ni `@SinFiltroCliente(justificacion = "...")`, el aspecto lo rechaza: denegar por defecto. Un test de arranque que recorra todos los beans con `@McpTool` y falle si alguno no tiene regla.

## Salida
`RestClient` por API con un interceptor de `OAuth2AuthorizedClientManager` (registro `apim`), timeouts explícitos y cabecera de correlación. Nunca propagar el `Authorization` entrante.
