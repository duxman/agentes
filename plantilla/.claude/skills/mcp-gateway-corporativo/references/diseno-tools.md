# Diseño de tools

El usuario real de estas tools es un modelo que solo ve nombre, descripción y esquema de parámetros. Diseña para él.

## Nombres
- Prefijo de la API (lo pone el montaje con namespace) + el `operationId` del contrato: `pedidos_listarPedidos`, `clientes_obtenerFicha`. Las API propias ya traen un `operationId` válido (`rules/api.md`); no se renombran.
- Solo se renombra cuando la API no es nuestra y su `operationId` no sirve (p. ej. `ZSD_GET_ORD_HDR_V2` de una API estándar de SAP). El renombrado va en `renombrados` del catálogo, para que se vea.

## Descripciones
Primera frase: qué devuelve. Segunda: cuándo usarla y cuándo usar otra. Después, el significado de códigos o estados que el modelo necesite para interpretar el resultado.

> Busca pedidos de venta por cliente y rango de fechas y devuelve cabecera, estado e importe. Úsala para listados; para el detalle de líneas de un pedido usa `pedidos_obtener_pedido`. Estados: A=abierto, E=enviado, F=facturado.

## Parámetros
- Tipados y con descripción; enums cuando haya valores cerrados; formato de fecha explícito (ISO 8601).
- Solo los que un usuario de negocio usaría. Parámetros técnicos (`$format`, `sap-client`, cabeceras) los fija el gateway.
- Valores por defecto razonables (últimos 30 días, 50 filas).

## Elegir qué se ofrece
- No publiques endpoints de salud, administración, metadatos o duplicados de versiones antiguas.
- Varias operaciones casi iguales (buscar por número, por cliente, por fecha): publica la que tenga filtros opcionales y deja las demás fuera.
- Un caso de uso que siempre requiere varias llamadas encadenadas no se resuelve en el gateway: se pide una operación nueva al servicio de esa API (la lógica vive en el servicio, `rules/api.md`). Mientras tanto, el modelo encadena las tools.

## Respuestas
- Devuelve los campos útiles, no el objeto entero: elimina metadatos OData (`__metadata`, `d.results`), enlaces y campos técnicos vacíos.
- Límite de filas por defecto y máximo; indica si hay más (`hay_mas`, `siguiente_offset`) para que el modelo pueda paginar.
- Trunca textos largos indicando que se truncaron.
- Nombres de campos comprensibles; si la API usa nombres crípticos, mapea a nombres claros.
- Errores como mensajes útiles: "No existe el pedido 123", "Fechas fuera de rango: máximo 1 año", "No tienes acceso al cliente X". Nunca la traza interna.

## Resources y prompts
- **Resources** para datos de referencia estables que conviene leer como contexto (tablas de códigos, catálogo de tools disponibles por área). Muchos clientes solo usan tools, así que lo esencial debe estar en tools.
- **Prompts** opcionales para flujos frecuentes ("resumen de la situación de un cliente").

## Anotaciones
Todas las tools: `readOnlyHint=true`, `destructiveHint=false`, `idempotentHint=true`, `openWorldHint=false` (son sistemas internos cerrados).
