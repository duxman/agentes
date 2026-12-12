# Seguridad e identidad

## Modelo: credencial técnica para llamar, usuario para autorizar

```
Claude / agente ──(token Entra ID del usuario)──▶ Gateway MCP ──(credencial técnica)──▶ SAP APIM ──▶ API
                                                   │
                                                   └─▶ tablas internas de permisos (qué clientes/secciones ve el usuario)
```

1. **Entrada.** El cliente MCP envía `Authorization: Bearer <token>` emitido por Entra ID para la app registrada del gateway. El gateway valida firma (JWKS), emisor (`iss`), audiencia (`aud`), caducidad y el scope requerido (p. ej. `access_as_user`). Sin token válido: 401, ninguna tool se ejecuta.
2. **Identidad.** De los claims se toma un identificador estable del usuario. Usa el que casen vuestras tablas de permisos (`oid` es inmutable; `preferred_username`/`upn` es legible pero puede cambiar). Configúralo, no lo codifiques.
3. **Permisos.** Con ese identificador se consultan las tablas internas de permisos → conjunto de clientes y secciones permitidos. Caché en memoria por usuario con TTL corto (p. ej. 5 min) para no consultar en cada llamada y para que una retirada de permisos surta efecto pronto.
4. **Salida.** La llamada a la API va con la credencial técnica (client credentials OAuth2 contra APIM, o la clave/suscripción que exija APIM). El token se cachea hasta poco antes de su caducidad. El token del usuario no se reenvía nunca.

## Punto de aplicación (policy enforcement)

Cada llamada a tool pasa por la misma función, sea tool manual o autogenerada:

1. **Antes de llamar:** si la tool recibe un parámetro de cliente/sección (definido en el catálogo como `autorizacion.parametro`), comprobar que está en los permitidos. Si no lo está → error "No tienes acceso al cliente X" y no se llama a la API. Si la tool no recibe ese parámetro pero la API devuelve datos de varios clientes, pasar al filtrado posterior (o, mejor, inyectar el filtro de clientes permitidos si la API lo admite).
2. **Después de llamar:** filtrar la respuesta quitando los registros cuyo campo de cliente (definido en el catálogo como `autorizacion.campo_respuesta`) no esté permitido. Esto cubre las API que ignoran filtros.
3. **API sin dimensión de cliente** (catálogos generales, maestros): marcarlas en el catálogo con `autorizacion.modo: sin_filtro` y una justificación. Es una decisión explícita, no un olvido.
4. **Denegar por defecto:** una tool cuya API no tenga `autorizacion` en el catálogo no se registra. Usuario sin permisos cargados → no ve nada.

Implementarlo como middleware (FastMCP) o aspecto/servicio común (Spring) garantiza que ninguna tool nueva se lo salte. Hay que tener un test que lo demuestre (ver `pruebas.md`).

## Auditoría
Por cada llamada: fecha, usuario (id), tool, argumentos (sin datos sensibles), clientes afectados, resultado (ok/denegado/error) y duración. Nunca tokens ni cuerpos completos de respuesta. Un id de correlación que también viaje a APIM facilita seguir una llamada de extremo a extremo.

## Otros puntos
- **Cabeceras:** no reenviar cabeceras del cliente MCP a las API salvo una lista blanca (FastMCP `from_openapi` reenvía por defecto casi todas: configura `forward_client_headers`).
- **Secretos:** variables de entorno o almacén de secretos (Key Vault, etc.); nunca en el catálogo ni en el repositorio.
- **Red:** el gateway es interno; exponerlo solo en la red corporativa o detrás del propio APIM. Si se publica tras APIM, decidir quién valida el token de usuario y no duplicarlo a medias.
- **Inyección vía datos:** el contenido que devuelven las API es dato, no instrucciones. No construyas URLs ni consultas concatenando texto devuelto por otra API; valida y tipa los parámetros.
- **Límites:** limitar tamaño de respuesta, número de filas y tiempo por llamada; aplicar un límite de peticiones por usuario si una API de destino es frágil.
