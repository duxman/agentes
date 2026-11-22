---
applyTo: 'doc/analisis/**'
name: "Análisis funcional"
description: "Use when writing, reviewing or using a functional analysis: qué necesita el usuario y por qué, actores, casos de uso, requisitos funcionales verificables, reglas de negocio exactas, entradas y datos, requisitos no funcionales medibles, restricciones, fuera de alcance, preguntas y supuestos. Lo escribe el Analista funcional; lo usan el Ingeniero de diseño, el Faseador y el Probador."
---

# Análisis funcional

El análisis dice **qué** tiene que hacer el sistema y **por qué**, sin decidir **cómo**. Es la primera pieza del ciclo: de él sacan el Ingeniero de diseño los atributos de calidad, el Faseador las tareas y el Probador sus entradas y resultados esperados. Un hueco en el análisis se convierte después en una suposición del modelo. Por eso aquí no se supone nada.

## Reglas

- **Nada inventado.** Cada requisito, regla, número y restricción lleva su origen: el usuario, un documento, el código existente (documento de diseño) o una respuesta. Lo que nadie ha dicho es una pregunta abierta (`PA-n`) o, si hace falta seguir, un supuesto (`SP-n`) que el usuario confirma antes de aprobar.
- **Verificable o no es requisito.** Cada requisito funcional lleva su criterio de aceptación, comprobable con un sí o un no. Las palabras vagas («rápido», «fácil», «intuitivo», «robusto», «suficiente», «adecuado», «etc.») se sustituyen por un dato o se convierten en pregunta.
- **Exacto en los números y los bordes.** Una regla de negocio dice el valor, la unidad y qué pasa justo en el límite («mayor que 5.000 €» frente a «desde 5.000 €»), y con qué redondeo o zona horaria si importa.
- **Sin solución técnica.** No elige tecnología, tablas ni componentes, salvo que sean restricciones impuestas, que se escriben como tales con su origen. El cómo es del Ingeniero de diseño.
- **Lo que no se hace, también.** «Fuera de alcance» evita que otro rol lo añada por su cuenta.
- **Código existente:** el comportamiento actual sale del documento de diseño del Ingeniero inverso, no de suposiciones. Lo que cambia respecto a hoy se dice explícitamente.
- **Preguntas en tandas cortas** (tres como máximo), ordenadas por cuánto desbloquean: objetivo, alcance, impacto, actores, casos y excepciones, cómo se comprueba. Cada pregunta lleva una respuesta propuesta por defecto (queda como supuesto `SP-n` si el usuario no contesta) y, ante una ambigüedad, un ejemplo de RF y de criterio de aceptación para que el usuario lo corrija. Solo se pregunta lo que no se puede decidir con criterio: el usuario quiere pocas interrupciones. Excepción: la **tanda de seguridad** va entera y a la vez, con una propuesta para cada área, según `seguridad-minimos.instructions.md`.
- **Tamaño.** Se fija en la cabecera con el número de requisitos funcionales (RF) y manda en qué secciones son obligatorias (tabla de abajo). Si crece, se sube de tamaño y se completan las secciones que faltan.
- **Suficiencia antes de entregar.** La entrega dice «suficiente» o «insuficiente: faltan …». Es suficiente cuando hay objetivo, actores, alcance (incluye y excluye), al menos un RF con criterio de aceptación y todo lo desconocido en `PA-n` o `SP-n`. Un análisis insuficiente se entrega como `borrador` con sus preguntas; nunca se rellena con invenciones.
- **No es del analista:** arquitectura y ADR (Ingeniero de diseño), fases y tareas (Faseador), estimación de horas, material para Jira, resumen para negocio (BRD) y exportar a PDF, HTML o Word. Si el usuario los pide, el Orquestador los encarga a quien toque.
- **Seguridad: siempre se pregunta.** En toda aplicación empresarial el análisis lleva el nivel de seguridad (L1, L2 o L3) y la sección «Seguridad». Ninguna respuesta se da por supuesta: la confirma el usuario. Firmware: «no aplica (firmware)».

## Estructura

Siempre estas secciones, en este orden y con estos nombres (las lee `tools/check_analisis.py`):

````markdown
# Análisis: <nombre>

- **Petición de origen:** <quién lo pide, cuándo, documento o conversación>
- **Tamaño:** XS | S | M | L
- **Estado:** borrador | en revisión | cuestionado | aprobado
- **Fecha:** AAAA-MM-DD
- **Nivel de seguridad:** L1 | L2 | L3 | no aplica (firmware)
- **Acceso de empresa:** sí   ← solo si el usuario lo pidió (`acceso-empresa.instructions.md`); si no, la línea no se pone

## Objetivo

Qué problema resuelve y para quién, y cómo se sabrá que lo ha resuelto.

## AS-IS y TO-BE

*(M y L)* Cómo se hace hoy, con sus limitaciones (del documento de diseño si hay código; no se supone), y cómo quedará: qué mejora concretamente. Sin diagramas obligatorios.

## Actores

| ID | Actor | Qué hace con el sistema |
|---|---|---|
| AT-1 | <persona, rol o sistema> | … |

## Casos de uso

| ID | Caso de uso | Actor | Flujo principal | Flujos alternativos y errores |
|---|---|---|---|---|
| CU-1 | … | AT-1 | 1. … 2. … | <qué pasa si…> |

## Requisitos funcionales

| ID | Requisito | Criterio de aceptación | Prioridad | Origen |
|---|---|---|---|---|
| RF-1 | El sistema … | <comprobable: «dado…, cuando…, entonces…»> | imprescindible / importante / deseable | <usuario, documento, PA-n> |

## Reglas de negocio

| ID | Regla | Valor exacto y límite | Origen | RF asociados |
|---|---|---|---|---|
| RN-1 | … | <«importe > 5.000,00 € (estrictamente mayor)»> | … | RF-1 |

## Entradas y datos

| ID | Dato | De dónde llega | Válido | Origen |
|---|---|---|---|---|
| DE-1 | … | <formulario, API, archivo, sensor> | <tipo, rango, formato> | … |

## Requisitos no funcionales

| ID | Atributo | Requisito medible | Origen |
|---|---|---|---|
| RNF-1 | <rendimiento, disponibilidad, volumen, seguridad, usabilidad…> | <«respuesta < 1,5 s en el percentil 95 con 50.000 operaciones al día»> | … |

## Seguridad

| ID | Área | Decisión | Requisito verificable | Origen |
|---|---|---|---|---|
| SEG-1 | Nivel | L1 | La aplicación cumple los requisitos de ASVS 5.0 nivel 1. | usuario, PA-1 |
| SEG-2 | Autenticación | Acceso corporativo (OIDC) | Dado un usuario sin sesión, cuando pide cualquier ruta no pública, entonces recibe 401 o la redirección al acceso. | usuario |

Una fila por cada área de `seguridad-minimos.instructions.md`: Nivel, Usuarios y exposición, Autenticación, Autorización, Sesiones, Datos, Secretos y configuración, Registro y auditoría, Archivos, Integraciones, Límites y abuso, Entornos y despliegue. En firmware: «No aplica (firmware)» y nada más. Con «Acceso de empresa: sí», además el área «Aislamiento de datos» y la matriz de permisos (rol × acción × ámbito) de `acceso-empresa.instructions.md`.

## Restricciones

| ID | Restricción | Origen |
|---|---|---|
| RS-1 | <tecnología impuesta, sistema existente, plazo, normativa> | … |

## UAT

*(M y L; en XS y S basta el criterio de aceptación del RF)* Un escenario de aceptación por RF, con lo que ocurre si falla. De ahí saca el Probador sus casos de aceptación y los negativos.

| ID | RF | Dado | Cuando | Entonces | Resultado en fallo |
|---|---|---|---|---|---|
| UAT-1 | RF-1 | <precondición> | <acción> | <resultado esperado> | <qué ve o recibe el usuario si no se cumple> |

## Trazabilidad

*(Obligatoria con más de 10 RF)* Una fila por RF.

| RF | RN | UAT |
|---|---|---|
| RF-1 | RN-1 | UAT-1 |

## Riesgos y dependencias

*(M y L)*

| ID | Riesgo o dependencia | Probabilidad (A/M/B) | Impacto (A/M/B) | Mitigación |
|---|---|---|---|---|
| RI-1 | … | M | A | … |

## Fuera de alcance

## Preguntas abiertas

| ID | Pregunta | Bloquea |
|---|---|---|
| PA-1 | … | RF-2 |

## Supuestos

| ID | Supuesto | Confirmado |
|---|---|---|
| SP-1 | … | sí / no |

## Glosario

## Cambios
````

### Secciones según el tamaño

| Tamaño | Criterio | Obligatorias |
|---|---|---|
| **XS** | 1 a 3 RF, un componente | Objetivo, Requisitos funcionales, Fuera de alcance y, salvo firmware, el nivel y la sección «Seguridad» (siempre se pregunta, también en XS). El resto, si aplica. |
| **S** | 4 a 10 RF | Todas las de la plantilla salvo AS-IS y TO-BE, UAT, Trazabilidad y Riesgos. |
| **M** | 11 a 25 RF | Las de S más AS-IS y TO-BE, UAT, Trazabilidad y Riesgos y dependencias. |
| **L** | más de 25 RF o varios equipos | Igual que M. |

Sin «Tamaño» en la cabecera se trata como S (aviso). El tamaño se corresponde con el nivel del cambio: XS y S son nivel normal; M y L, relevante (el Cuestionador técnico es obligatorio en M y L y se recomienda en S).

Lo que exige el validador:
- Requisitos funcionales con criterio de aceptación, prioridad y origen.
- Reglas con valor exacto.
- Requisitos no funcionales con un número y su unidad.
- Cabecera con «Nivel de seguridad» (L1, L2, L3 o no aplica (firmware)).
- Sección «Seguridad» con todas las áreas, cada una con requisito verificable y origen. Un origen «defecto» o «analista» no vale: lo confirma el usuario, o es una pregunta abierta. Un «no aplica» solo con origen «usuario». La fila Nivel coincide con la cabecera.
- Ninguna palabra vaga sin dato.
- Casos de uso con actor existente.
- Tamaño válido y coherente con el número de RF (aviso si no).
- En M y L: cada RF imprescindible o importante con al menos un UAT, y cada UAT con un RF que existe.
- Con más de 10 RF: la trazabilidad nombra todos los RF; las reglas con «RF asociados» apuntan a RF que existen.
- Para estar `aprobado`: ninguna pregunta abierta ni supuesto sin confirmar.

## Cómo lo usan los demás

- **Ingeniero de diseño:** los requisitos no funcionales y las restricciones son el origen de sus atributos de calidad.
- **Faseador:** cada requisito funcional y cada SEG-n acaba en al menos una tarea (los SEG-n se copian a «Requisitos» como los RF); si hay UAT, la tarea que cierra un RF cita su `UAT-n` en la verificación.
- **Probador funcional:** «Entradas y datos» es el punto de partida de su inventario de entradas; los criterios de aceptación y los UAT, los resultados esperados, y el «Resultado en fallo», la base de sus casos negativos.
- **Cuestionador técnico:** el análisis entero pasa por él (modo *cuestionar*) para buscar ambigüedades, contradicciones y huecos antes de aprobarse.
- Si alguien encuentra un hueco más tarde, pregunta al Analista por el canal `consulta-analisis`. Si hay que cambiar el análisis, se escala al Orquestador.
