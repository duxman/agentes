---
name: tdd
description: Desarrollo guiado por pruebas con registro de rojo y verde (tools/tdd.py). Usar al escribir pruebas antes del código o al implementar contra ellas.
---

# TDD

1. **Rojo.** Se escriben las pruebas, que fallan porque falta el comportamiento, y se registra:

       python tools/tdd.py rojo doc/tareas/<doc>.md T-01 --pruebas tests/test_x.py -- python -m pytest tests/test_x.py -q

2. **Verde.** Se implementa hasta que pasan, sin tocar las pruebas:

       python tools/tdd.py verde doc/tareas/<doc>.md T-01 -- python -m pytest tests/test_x.py -q

- Una prueba por comportamiento, con un nombre que diga el caso. Sin reloj, red ni orden entre pruebas.
- Un rojo por error de importación o de compilación no demuestra nada: debe fallar la comprobación.
- Mientras hay un rojo sin su verde, los programadores no pueden editar esas pruebas. Si una está mal, la corrige el probador y registra el rojo de nuevo.
- Sin documento de tareas (cambio pequeño), vale con escribir la prueba, verla fallar y verla pasar.

## La orden de pruebas en cada tecnología

Lo que va detrás de `--` es la orden que ejecuta **solo las pruebas de la tarea**. Si el proyecto ya tiene la suya (un `Makefile`, un script de `package.json`, un perfil de Maven), manda esa.

| Tecnología | Orden habitual | Dónde está el detalle |
|---|---|---|
| Python | `python -m pytest tests/test_x.py -q` | `python-pruebas.md` |
| Java con Maven | `mvn -q test -Dtest=PedidoServiceTest` | `java-pruebas.md`, `java-junit.md` |
| Java con Gradle | `gradle test --tests "*PedidoServiceTest"` (o `./gradlew`, si el proyecto lo trae) | `java-pruebas.md`, `java-junit.md` |
| Oracle (utPLSQL) | la orden de `utplsql run` del proyecto, contra desarrollo | `oracle-pruebas.md` |
| Web | la del `package.json` del proyecto (`npm test -- <archivo>`) | `frontend.md` |
| Firmware | `pio test -e native -f <prueba>` | `arduino.md` |
| Salesforce (Apex) | `sf project deploy start --metadata ApexClass:<Clase> --metadata ApexClass:<ClaseTest> --target-org <alias> --test-level RunSpecifiedTests --tests <ClaseTest> --wait 20` | `salesforce-pruebas.md` |
| C heredado | la del proyecto (`make test` o su script), en la máquina de desarrollo | `c-pruebas.md` |

- **Oracle y Salesforce compilan en el servidor, y C tiene que enlazar:** una prueba que nombra algo que no existe no llega a ejecutarse. Antes del rojo, el programador deja el esqueleto que compila (firmas sin lógica); el rojo vale cuando lo que falla es la prueba.
- Si falta la herramienta (Maven, `sf`, `pio`…) o el entorno donde probar, no hay rojo ni verde: se dice en la entrega y la tarea no se da por hecha.
