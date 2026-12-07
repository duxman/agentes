---
paths:
  - "**/*.cls"
  - "**/*.trigger"
  - "**/*.apex"
---

# Salesforce: Apex

## Todo se escribe para muchos registros

Un trigger recibe hasta 200 registros de una vez y una carga de datos lanza miles. El código que funciona con uno y falla con doscientos está mal.

- **Ninguna consulta SOQL ni operación DML dentro de un bucle.** Se reúnen los identificadores en un `Set`, se consulta una vez, se indexa el resultado en un `Map` y se recorre en memoria. Las escrituras se acumulan en una lista y se hacen una sola vez al final.
- Los métodos reciben y devuelven **colecciones** (`List`, `Set`, `Map`), no un registro suelto, salvo que el caso sea de verdad unitario.
- Las consultas piden solo los campos que se usan y filtran por campos indexados cuando el objeto es grande. Nada de traer el objeto entero «por si acaso».
- Para recorrer muchos registros, bucle `for` sobre la consulta (`for (Account a : [SELECT …])`), que los trae por tandas, en vez de cargarlos todos en una lista.

## Límites de la plataforma

Cada transacción tiene límites que, al superarse, la abortan sin posibilidad de capturar el error. Los de una transacción síncrona, como orden de magnitud: 100 consultas SOQL, 150 operaciones DML, 10 000 registros por DML, 6 MB de memoria y 10 segundos de CPU. Los valores vigentes están en la documentación oficial («Execution Governors and Limits»): se consultan allí, no se citan de memoria.

- Si el volumen no cabe en una transacción, el trabajo se parte: `Queueable` para encadenar, `Batchable` para grandes volúmenes, `Schedulable` para lo periódico. `@future` solo si el proyecto ya lo usa.
- La clase `Limits` (`Limits.getQueries()`, `Limits.getLimitQueries()`…) sirve para medir en una prueba o registrar un margen, no para rodear un diseño que consulta de más.

## Triggers

- **Un trigger por objeto**, que recoge todos los eventos que hagan falta.
- **Sin lógica en el trigger:** solo reparte a una clase manejadora según `Trigger.operationType`. La lógica vive en clases que se pueden probar sin disparar el trigger.
- La clase manejadora no asume el orden entre triggers, flujos y reglas del mismo objeto. Si el orden importa, está escrito en la arquitectura.
- Protección contra la reentrada (un trigger que actualiza el mismo objeto se vuelve a disparar): con una marca estática por transacción o comparando `Trigger.oldMap` con `Trigger.newMap`, y explicada en un comentario.
- Si el proyecto tiene un interruptor para desactivar triggers en las cargas (ajuste o permiso personalizado), el trigger nuevo lo respeta.

## Acceso a datos: modo usuario

- **Toda clase declara su `sharing`**: `with sharing` por defecto; `inherited sharing` en utilidades que deben heredar el de quien las llama; `without sharing` solo con su porqué escrito en el ApexDoc de la clase.
- **Los permisos de objeto y de campo se aplican en modo usuario:**
  - en SOQL, `WITH USER_MODE`;
  - en SOQL dinámico y en los métodos de `Database`, el parámetro `AccessLevel.USER_MODE`;
  - en DML, `insert as user …`, `update as user …`.
- El modo sistema (`WITH SYSTEM_MODE`, `AccessLevel.SYSTEM_MODE`, `as system`) es una decisión de seguridad: se usa solo donde la arquitectura lo dice, y el motivo se escribe junto al código.
- `WITH SECURITY_ENFORCED` no se escribe en código nuevo. Desde la versión 67.0 de la API el modo usuario y la colaboración son el comportamiento por defecto y esa cláusula deja de admitirse (Apex Developer Guide, consultada el 2026-12-06): al subir de versión un archivo que la tenga, se sustituye por `WITH USER_MODE` y se dice.
- **SOQL dinámico, solo si no hay otra forma**, y nunca concatenando lo que escribe el usuario: variables de enlace, o `Database.queryWithBinds(consulta, mapaDeValores, AccessLevel.USER_MODE)`. Los nombres de campo u objeto que vengan de fuera se validan contra el esquema (`Schema`) antes de usarlos.
- Un método `@AuraEnabled` es una puerta pública: valida su entrada y comprueba permisos en el servidor, aunque el componente ya lo haga.

## Errores

- **Nunca un `catch` vacío** ni uno que solo escribe en `System.debug`. Se captura la excepción concreta (`DmlException`, `QueryException`, `CalloutException`) y se hace algo con ella: se traduce, se registra o se deja subir.
- Excepciones propias (`class PedidoException extends Exception {}`) para los errores de negocio.
- En un método `@AuraEnabled`, el error que debe ver el usuario se lanza como `AuraHandledException` con un mensaje que no revele consultas, nombres internos ni trazas.
- En DML parcial (`Database.insert(registros, false, …)`) se recorre **siempre** el resultado y se trata cada fallo; ignorarlo es perder datos en silencio.
- Los mensajes para el usuario van en etiquetas personalizadas, no escritos en el código.
- `System.debug` no es un registro de producción: si el proyecto tiene su mecanismo de registro (objeto propio, evento de plataforma), se usa ese. Nunca se registran datos personales, credenciales ni tokens ([observabilidad.md](observabilidad.md)).

## Llamadas a otros sistemas

- Con credenciales con nombre (`callout:Nombre/ruta`); nunca la dirección ni la clave en el código.
- Tiempo límite explícito y tratamiento del código de respuesta: una respuesta 500 no es una excepción, hay que mirarla.
- No se llama a fuera con una transacción de DML a medias: primero la llamada y luego la escritura, o la llamada va a un `Queueable` que implemente `Database.AllowsCallouts`.

## Forma del código

- Una clase, una responsabilidad. Capas habituales cuando el proyecto las tiene: selector (consultas), dominio o servicio (reglas) y controlador (lo que llama el componente). No se inventa una capa que el proyecto no usa.
- Métodos cortos, retorno temprano antes que anidar, y nada de números ni textos sueltos: constantes con nombre.
- Comprobación de nulos explícita, o el operador de navegación segura (`cuenta?.Owner?.Name`) donde un nulo es un caso normal.
- `static` solo para lo que de verdad no tiene estado: una variable estática vive toda la transacción y la comparten todos los triggers.
- Llaves en la misma línea, sangría de cuatro espacios y líneas de 120 columnas como máximo, salvo que el formateador del proyecto diga otra cosa.
