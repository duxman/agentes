# Documento de diseño: consulta de pedidos para el equipo comercial

- **Estado:** verificado
- **Fecha:** 2026-11-18
- **Versión documentada:** 1.0.0
- **Fuentes:** análisis, arquitectura, memoria de decisiones (D-3, D-5) y código de `src/main/java/pedidos`
- **Cubre:** fases 1 y 2

## Resumen en una página

La aplicación es un servicio web que consulta los pedidos en la base de datos de ventas (en modo solo lectura) y se los enseña al comercial que tiene permiso. Tiene cuatro piezas. Una capa web recibe las peticiones. Un servicio aplica las reglas, por ejemplo «¿es tuyo este pedido?». Un acceso a datos habla con la base de datos. Una capa de seguridad decide quién entra y qué puede hacer. Se ha elegido que cada pieza solo conozca a la siguiente para poder cambiarlas por separado.

## Mapa de componentes

```mermaid
flowchart LR
  Navegador --> Web --> Servicio --> Datos --> BD[(Base de datos de ventas)]
  Seguridad -. protege .-> Web
```

| Pieza | Qué hace | Para qué sirve | Depende de |
|---|---|---|---|
| `PedidoController` | Recibe la búsqueda y devuelve el estado | Ser la única puerta de entrada | `PedidoService` |
| `PedidoService` | Comprueba la cartera y decide si el pedido se muestra | Que un comercial no vea pedidos ajenos | `PedidoRepository` |
| `PedidoRepository` | Lee los pedidos con consultas parametrizadas | Aislar la base de datos del resto | Base de datos de ventas |
| `SecurityConfig` | Exige acceso corporativo y reparte los roles | Que solo entre personal autorizado | Directorio de la empresa |

## Cómo funciona por dentro

Cuando un comercial busca un pedido, pasa esto. Primero la capa de seguridad comprueba su sesión. Después el controlador valida que el número tenga diez cifras. El servicio pide el pedido y la cartera del comercial. Si el cliente del pedido no está en la cartera, devuelve «no encontrado» y escribe un evento de acceso denegado. Si lo está, el controlador devuelve el estado. Cada paso añade el mismo identificador de traza al registro, para seguir una consulta de principio a fin.

## Los datos

La aplicación no tiene base de datos propia para los pedidos: solo lee las tablas de pedidos y de cartera comercial. Tiene una tabla propia, `REGISTRO_ACCESO` (quién, qué, cuándo y resultado), que guarda un año.

## Interfaces y contratos

Ofrece la consulta `/pedidos/{numero}` (diez cifras; devuelve estado y fechas) y la consulta `/admin/accesos` (solo responsable). Los errores salen en el formato estándar de errores web, con un código estable y el identificador de traza, nunca con trazas internas.

## Seguridad

Entra con el acceso corporativo de la empresa, sin contraseñas propias (`SecurityConfig`). Las rutas se deniegan por defecto y los roles se comprueban también en el servicio. La sesión caduca a los 15 minutos sin actividad (configuración de sesión). Las peticiones se limitan a 100 por minuto y usuario, y los intentos de entrar a 20 por hora y origen (`LimiteInvocacionesFilter`). Las consultas llevan siempre parámetros, así que no hay inyección SQL.

## Decisiones y alternativas descartadas

Se guardan las sesiones en memoria y no en la base de datos (D-3): con una sola instancia no hace falta compartirlas y no depende de la base de datos para entrar. Si algún día hay dos instancias, habrá que decidirlo de nuevo.

## Configuración y entornos

Todo lo que cambia entre entornos (dirección de la base de datos, usuario de solo lectura, proveedor de acceso) viene de variables de entorno. No hay credenciales en el repositorio.

## Cómo se construye, se prueba y se despliega

Se construye y se prueba con `mvn verify`. El despliegue lo hace el equipo de sistemas con el paquete que genera esa orden.

## Qué mirar cuando falla

Mira primero el registro de la aplicación buscando el identificador de traza que ve el usuario en el error. Si el fallo es «el sistema de ventas no responde», comprueba la conexión a su base de datos.

## Puntos delicados y deuda conocida

El límite de invocaciones vive en la memoria de cada instancia: con dos instancias el límite real se duplicaría. No se debe tocar `LimiteInvocacionesFilter` sin revisar el apartado de seguridad.

## Cómo ampliarlo

Para añadir un rol nuevo: se declara en `SecurityConfig`, se usa en `@PreAuthorize` del servicio que corresponda y se añade su caso de prueba de acceso denegado.

## Glosario

| Término | Significado |
|---|---|
| Traza | Identificador que acompaña una petición por todas las piezas |
| Cartera | Clientes que atiende un comercial |

## Trazabilidad

| Sección | Requisitos y decisiones | Código |
|---|---|---|
| Seguridad | SEG-3 a SEG-5, SEG-12, D-3 | `SecurityConfig`, `LimiteInvocacionesFilter` |
| Cómo funciona por dentro | RF-1, RF-2, RN-1 | `PedidoController`, `PedidoService` |

## Cambios

| Fecha | Cambio |
|---|---|
| 2026-11-18 | Primera versión, con las fases 1 y 2. |
