---
paths:
  - "**/*Test.cls"
  - "**/*Tests.cls"
  - "**/*_Test.cls"
  - "**/lwc/**/__tests__/**"
---

# Salesforce: pruebas

Las pruebas son una fase del cambio, no un trámite para llegar a la cobertura. Lo que no se automatiza se propone aparte y no se omite en silencio.

## Qué se prueba

- **El comportamiento, con aserciones.** Una prueba sin aserciones que solo «pasa por» el código para sumar cobertura no vale y el revisor la devuelve.
- Por cada comportamiento: el caso normal, el **caso masivo** (200 registros o más, que es como llega un trigger), el caso de error (dato inválido, sin permiso, respuesta mala del otro sistema) y los límites que diga el análisis.
- Los permisos se prueban con `System.runAs(usuario)`, con un usuario de prueba que tenga justo el conjunto de permisos del caso.
- La plataforma exige para desplegar a producción al menos un 75 % de cobertura del código Apex, todas las pruebas en verde y que ningún trigger quede sin probar. Eso es el mínimo legal, no el objetivo: el objetivo es que cada regla del análisis tenga su prueba.

## Cómo se escriben

- Clase con `@IsTest`, métodos `@IsTest static void …`. La palabra `testMethod` no se usa.
- **Datos propios de la prueba.** Los crea la prueba o un método `@TestSetup`, con una fábrica de datos de prueba (`TestDataFactory` o la que ya tenga el proyecto). `SeeAllData=true` no se usa: ata la prueba a los datos de una organización concreta.
- `Test.startTest()` y `Test.stopTest()` rodean **solo** lo que se prueba: dan límites nuevos a ese tramo y hacen que lo asíncrono (`Queueable`, `Batchable`, `@future`) termine antes de comprobar.
- Aserciones con la clase `Assert` (`Assert.areEqual(esperado, real, 'mensaje')`, `Assert.isTrue`, `Assert.isNull`, `Assert.fail`) y **siempre con mensaje**, que diga qué se esperaba. Para comprobar que algo lanza un error: `try`, la llamada, `Assert.fail('debía lanzar …')` y el `catch` de la excepción concreta con su aserción.
- Una prueba por comportamiento, con un nombre que diga el caso (`insert_duplicateEmail_rejects`). Sin dependencias de orden entre pruebas.
- Las llamadas a otros sistemas se simulan con `Test.setMock(HttpCalloutMock.class, …)`; una prueba nunca sale de la organización.
- Nada fijo: ni identificadores de registro ni nombres de usuario o de perfil que solo existen en una organización.
- Las pruebas no dejan datos: la plataforma deshace lo que crean al terminar.

## TDD

Con «Pruebas: tdd» en la ficha, las pruebas las escribe el probador y están en rojo antes de implementar ([tareas.md](../formatos/tareas.md), skill `tdd`).

**Antes del rojo, el esqueleto.** Apex se compila al desplegar: una prueba que nombra una clase o un método que no existe no se puede desplegar, y eso no es un rojo. Por eso, antes de las pruebas, el programador escribe el **esqueleto** de la tarea: las clases con sus firmas públicas y su ApexDoc, y cuerpos que lanzan una excepción propia `NotImplementedException` (o devuelven un valor imposible). Solo entonces el probador escribe las pruebas, y el rojo vale si **el despliegue compila y lo que falla son las pruebas**, por aserción o por esa excepción, no por un error de compilación.

La orden que se registra con `tools/tdd.py` despliega y prueba de una vez, y nombra **solo las clases de la tarea y sus pruebas**:

    python tools/tdd.py rojo doc/tareas/<doc>.md T-01 --pruebas force-app/main/default/classes/PedidoServiceTest.cls -- sf project deploy start --metadata ApexClass:PedidoService --metadata ApexClass:PedidoServiceTest --target-org <alias> --test-level RunSpecifiedTests --tests PedidoServiceTest --wait 20
    python tools/tdd.py verde doc/tareas/<doc>.md T-01 -- sf project deploy start --metadata ApexClass:PedidoService --metadata ApexClass:PedidoServiceTest --target-org <alias> --test-level RunSpecifiedTests --tests PedidoServiceTest --wait 20

- Con `RunSpecifiedTests`, la plataforma exige que las pruebas indicadas cubran al menos el 75 % de **cada** clase y trigger del despliegue, uno por uno (ayuda de `sf project deploy start`). Por eso no se despliega todo `force-app` en esta orden: fallaría por las clases que la tarea no toca.
- Si las pruebas fallan, el despliegue se deshace entero: en rojo no queda nada en la organización, y es lo esperado.
- Siempre contra la organización de **desarrollo** ([salesforce.md](salesforce.md)). Si no hay organización disponible, no se puede dar rojo ni verde: se dice en la entrega y no se marca la tarea como hecha.

## Órdenes

| Qué | Orden |
|---|---|
| Una clase de pruebas | `sf apex run test --class-names PedidoServiceTest --code-coverage --result-format human --wait 10 --target-org <alias>` |
| Un método | `sf apex run test --tests PedidoServiceTest.insert_duplicateEmail_rejects --result-format human --wait 10 --target-org <alias>` |
| Todas las del proyecto | `sf apex run test --test-level RunLocalTests --code-coverage --result-format human --wait 30 --target-org <alias>` |
| Resultado de una ejecución que quedó en curso | `sf apex get test --test-run-id <id> --target-org <alias>` |
| Informe para integración continua | la misma orden con `--result-format junit` |

El cierre dice la orden exacta, cuántas pruebas pasaron y la cobertura de las clases tocadas.

## Componentes (LWC)

- Las pruebas de componentes van con Jest, en `__tests__/` dentro de la carpeta del componente, y se lanzan con la orden que defina el `package.json` del proyecto (en la plantilla estándar, `npm run test:unit`). Si el proyecto no tiene Jest configurado, se dice: añadirlo cambia las dependencias.
- Se prueba lo que ve y hace el usuario: qué se pinta con cada dato, qué evento se lanza, qué pasa cuando el servidor devuelve un error. Los adaptadores `@wire` y las llamadas a Apex se simulan.
- Lo que solo se puede comprobar en la organización (un flujo completo, permisos reales, estilo) va al plan de pruebas funcionales como caso manual ([pruebas-funcionales.md](../formatos/pruebas-funcionales.md)).
