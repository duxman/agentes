# Revisión de vulnerabilidades

El `revisor` la hace **siempre**, en cada revisión, también cuando el cambio no toca dependencias: una dependencia ya instalada puede tener un aviso nuevo. Dice qué hay que corregir y en qué orden. No edita nada: lo que hay que corregir vuelve al programador por el orquestador.

## Qué se consulta

| Fuente | Para qué | Cómo |
|---|---|---|
| OSV (api.osv.dev) | Avisos conocidos de cada dependencia en su versión exacta (PyPI, npm, Maven y más), con su corrección. | `python tools/check_vulnerabilidades.py` |
| CISA KEV | Si el CVE **se está explotando** de verdad. Lo más urgente. | La misma herramienta. |
| EPSS (FIRST) | Probabilidad de que se explote. | La misma herramienta. |
| NVD (nvd.nist.gov) y cve.org | El detalle de un CVE concreto, su puntuación CVSS y sus referencias. | `WebFetch`, solo para los que salen en el informe. |
| `cpanfile` (Perl) | La herramienta **no lo lee** (OSV no lo cubre): comprobación manual en NVD, perl.org y las páginas de cada módulo en MetaCPAN. Se dice como «comprobación manual». | `WebSearch` y `WebFetch`. |
| Avisos del fabricante | Lo que no es una librería: la versión de Python, Java, Node, Spring, Oracle (parches trimestrales de base de datos, ORDS y APEX), Salesforce o el firmware y su SDK. | `WebSearch` con el nombre y la versión exactos, y se abre la página del fabricante. |

La herramienta solo lee versiones **exactas** (archivos de bloqueo, `requirements.txt` con `==`, `pom.xml` y `build.gradle` con versión escrita). Lo que no la tiene sale como «no comprobable», y eso **no es limpio**: se pide el árbol real (`mvn dependency:tree`, `npm ls`, `pip freeze`) o se dice.

## Cómo se prioriza

| Prioridad | Cuándo | Qué se hace |
|---|---|---|
| **AHORA** | El CVE está en KEV. | Se corrige antes de seguir con nada más de esa fase. |
| **ANTES DE LIBERAR** | Gravedad alta o crítica, o EPSS de 0,10 o más. | Se corrige o se justifica por escrito antes de cerrar la fase. |
| **PLANIFICAR** | El resto. | Se anota con su fecha; no frena. |

Es un criterio de este equipo, no de las fuentes. Lo afina quien revisa con lo que la herramienta **no ve**: si el código usa la parte afectada, si el servicio está expuesto fuera de la empresa, si hay una mitigación. Una rebaja o una excepción se escribe con su motivo; nunca se calla un AHORA.

## La tabla del proyecto

`python tools/check_vulnerabilidades.py --escribir` mantiene `doc/seguridad/vulnerabilidades.md` (ID, gravedad, descripción, estado, prioridad, paquete, nota), que es lo que pinta el panel. La rellenan el `revisor` en cada revisión y `/vulnerabilidades`. Estados: `abierta`, `corregida`, `descartada`. La herramienta solo marca `corregida` cuando consultó todas las fuentes y el paquete sigue en el inventario sin el aviso; no toca las filas a mano ni reabre las descartadas.

## Qué entrega el revisor

Una sección «Vulnerabilidades» al final de su entrega:

1. **Consultado:** qué fuentes y cuándo (fecha y hora), y cuántas dependencias.
2. **A corregir**, ordenadas AHORA, ANTES DE LIBERAR: CVE o ID, paquete y versión instalada, versión que lo corrige, fuente (enlace) y por qué entra en esa prioridad.
3. **Planificar:** una línea cada una.
4. **No comprobable / no consultado:** lo que falta y por qué.
5. **Sin corrección publicada:** qué mitigar o por qué otra librería.

## Reglas de honestidad

- **Nunca «sin vulnerabilidades» si no se consultó.** Si una fuente falló o no hay red (la herramienta sale con 3), se dice «no consultado: <fuente>» y no se da por bueno.
- No se escribe de memoria un CVE, una puntuación ni una versión corregida: salen de la fuente, con su enlace.
- El alcance real (si el código llama a lo afectado) es juicio del revisor y se marca como tal; la herramienta no lo sabe.
- **Subir una dependencia es un cambio de riesgo** (`proceso-comun.md`, punto 4; `python-version.md`, «Versiones de librerías»): se propone la versión que corrige, se dice en la entrega y la aplica el programador, que vuelve a pasar las pruebas.
- Un aviso que se descarta (no aplica, mitigado) entra en la memoria de decisiones con su motivo y su fecha.
