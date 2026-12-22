# Análisis funcional

> Texto original. Nombres de antes: «Analista funcional» es `analista`; «Ingeniero de diseño» y «Faseador», `arquitecto`; «Probador funcional», `probador`; «Cuestionador técnico», `cuestionador`; «Experto en bases de datos», `experto-bd`. Los canales directos ya no existen: lo que haga falta va en la entrega.

El análisis dice **qué** tiene que hacer el sistema y **por qué**, sin decidir **cómo**. Es la primera pieza del ciclo: de él sacan el Ingeniero de diseño los atributos de calidad, el Faseador las tareas y el Probador sus entradas y resultados esperados. Un hueco en el análisis se convierte después en una suposición del modelo. Por eso aquí no se supone nada.

## Reglas

- **Nada inventado.** Cada requisito, regla, número y restricción lleva su origen: el usuario, un documento, el código existente (documento de diseño) o una respuesta. Lo que nadie ha dicho es una pregunta abierta (`PA-n`). Un supuesto (`SP-n`) solo vale para algo menor y evidente, que no cambia qué se construye, y el usuario lo confirma antes de aprobar.
- **Verificable o no es requisito.** Cada requisito funcional lleva su criterio de aceptación, comprobable con un sí o un no. Las palabras vagas («rápido», «fácil», «intuitivo», «robusto», «suficiente», «adecuado», «etc.») se sustituyen por un dato o se convierten en pregunta.
- **Exacto en los números y los bordes.** Una regla de negocio dice el valor, la unidad y qué pasa justo en el límite («mayor que 5.000 €» frente a «desde 5.000 €»), y con qué redondeo o zona horaria si importa.
- **Sin solución técnica.** No elige tecnología, tablas ni componentes, salvo que sean restricciones impuestas, que se escriben como tales con su origen. El cómo es del Ingeniero de diseño.
- **Lo que no se hace, también.** «Fuera de alcance» evita que otro rol lo añada por su cuenta.
- **Código existente:** el comportamiento actual sale del documento de diseño del Ingeniero inverso, no de suposiciones. Lo que cambia respecto a hoy se dice explícitamente.
- **Preguntas por rondas, hasta que no quede ninguna.** Tandas de hasta diez preguntas, ordenadas por cuánto desbloquean: objetivo, alcance, impacto, actores, casos y excepciones, cómo se comprueba. Cada pregunta lleva una respuesta propuesta y, ante una ambigüedad, un ejemplo de RF y de criterio de aceptación para que el usuario lo corrija. Lo que se puede saber leyendo la petición, los documentos o el código no se pregunta: se lee. No se diseña ni se programa sobre un análisis con preguntas abiertas: cuanto más completo el análisis, más completo sale el desarrollo. Excepción: la **tanda de seguridad** va entera y a la vez, con una propuesta para cada área, según `seguridad-minimos.md`.
- **Tamaño.** Se fija en la cabecera con el número de requisitos funcionales (RF) y manda en qué secciones son obligatorias (tabla de abajo). Si crece, se sube de tamaño y se completan las secciones que faltan.
- **Suficiencia antes de entregar.** La entrega dice «suficiente» o «insuficiente: faltan …». Es suficiente cuando hay objetivo, actores, alcance (incluye y excluye), al menos un RF con criterio de aceptación y todo lo desconocido en `PA-n` o `SP-n`. Un análisis insuficiente se entrega como `borrador` con sus preguntas; nunca se rellena con invenciones.
- **No es del analista:** arquitectura y ADR (Ingeniero de diseño), fases y tareas (Faseador), estimación de horas, material para Jira, resumen para negocio (BRD) y exportar a PDF, HTML o Word. Si el usuario los pide, el Orquestador los encarga a quien toque.
- **Seguridad: siempre se pregunta.** En toda aplicación empresarial el análisis lleva el nivel de seguridad (L1, L2 o L3) y la sección «Seguridad». Ninguna respuesta se da por supuesta: la confirma el usuario. Firmware: «no aplica (firmware)».
- **Quién más lo usa.** Todo lo que se construye se ofrece también por una API (`.claude/rules/api.md`): eso no se pregunta, se hace. Sí se pregunta, si nadie lo ha dicho, qué otros sistemas o agentes de IA lo van a usar: son actores, y de ello depende qué se ofrece por el MCP interno.

## Estructura

Siempre estas secciones, en este orden y con estos nombres (las lee `tools/check_analisis.py`):

````markdown
# Análisis: <nombre>

- **Petición de origen:** <quién lo pide, cuándo, documento o conversación>
- **Tamaño:** XS | S | M | L
- **Estado:** borrador | en revisión | cuestionado | aprobado
- **Fecha:** AAAA-MM-DD
- **Nivel de seguridad:** L1 | L2 | L3 | no aplica (firmware)
- **Acceso de empresa:** sí   ← solo si el usuario lo pidió (`acceso-empresa.md`); si no, la línea no se pone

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

Una fila por cada área de `seguridad-minimos.md`: Nivel, Usuarios y exposición, Autenticación, Autorización, Sesiones, Datos, Secretos y configuración, Registro y auditoría, Archivos, Integraciones, Límites y abuso, Entornos y despliegue. En firmware: «No aplica (firmware)» y nada más. Con «Acceso de empresa: sí», además el área «Aislamiento de datos» y la matriz de permisos (rol × acción × ámbito) de `acceso-empresa.md`.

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

### Modo express

Cuando el usuario pide express («sin parar»), el análisis no se detiene en las dudas (`.claude/skills/express/SKILL.md`):

- La cabecera añade `- **Modo:** express`.
- Cada duda se escribe en `doc/preguntas/<mismo nombre>.md` (`preguntas.md`) con su respuesta propuesta. «Preguntas abiertas» queda vacía.
- Cada respuesta propuesta que se usa entra en «Supuestos» como SP-n con `Confirmado` = `express PE-n`, y las filas que dependen de ella llevan origen `express PE-n`.
- El análisis pasa por el `cuestionador` y queda `cuestionado`, nunca `aprobado` hasta que el usuario confirme. `check_analisis.py --cerrado` lo da por cerrado para seguir y avisa de lo que falta por confirmar.
- Lo caro de deshacer y el código heredado sin entender no se suponen: quedan `pendiente` en el documento de preguntas y bloquean sus tareas.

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

## Adoptar un análisis ya hecho

Cuando el usuario trae un análisis que ya existe (escrito a mano, con otra herramienta o con una versión anterior de este formato), **no se rehace ni se vuelve a preguntar lo que ya dice**. Se lee, se entiende y se pasa a esta estructura, para que el resto del equipo pueda seguir a partir de él. Lo hace el analista en modo *adoptar*, con las reglas comunes de [adoptar.md](adoptar.md): leerlo entero, guardar el original sin tocar en `doc/analisis/original/`, pasarlo al formato sin cambiar su contenido, no dejar nada fuera y decir primero qué se ha entendido. Lo propio del análisis:

- **Si ya pasa el validador, no se toca.** `python tools/check_analisis.py <análisis>` lo dice. Un análisis hecho con una versión anterior de este formato suele pasar tal cual.
- **Cada requisito, regla, dato y restricción va a su sección con su mismo texto.** Los identificadores del original se conservan si ya son `RF-n`, `RN-n`…; si no, se numeran aquí y el «Origen» dice de qué apartado del original sale cada uno («original §3.2»).
- **Lo que al original le falta no se rellena: se pregunta.** Un requisito sin criterio de aceptación, una regla sin valor exacto, un número sin unidad, una palabra vaga, una prioridad, lo que queda fuera de alcance o un área de seguridad sin tratar son preguntas abiertas (`PA-n`), con una respuesta propuesta cuando el propio documento da base para ella. Van al usuario en las mismas tandas que las de un análisis nuevo.
- **Lo que el original ya decide no se vuelve a preguntar.** Su origen es «análisis original» y cuenta como dicho por el usuario. Si ya trae decisiones de seguridad, valen; las áreas que no trate van en la tanda de seguridad.
- **Si no hay análisis, pero sí tareas o documentación de antes,** el análisis se levanta a partir de ellas: lo que dicen entra con su origen, y lo que no dicen es una pregunta. Sin un análisis cerrado no se sigue.
- **Lo que ya está construido se dice** requisito a requisito (hecho, a medias o sin hacer), con el archivo donde se ve, para que las tareas partan de ahí y no se repita trabajo.
- **El estado.** El análisis adoptado queda `borrador` mientras tenga preguntas, y «Cambios» anota de qué original sale y en qué fecha. Después pasa por el cuestionador y el usuario lo aprueba, como cualquier otro: aprueba el documento adaptado, viendo qué se ha añadido a lo que él escribió. Hasta que `check_analisis.py --cerrado` no pase, no se diseña ni se programa.

## Cómo lo usan los demás

- **Ingeniero de diseño:** los requisitos no funcionales y las restricciones son el origen de sus atributos de calidad.
- **Faseador:** cada requisito funcional y cada SEG-n acaba en al menos una tarea (los SEG-n se copian a «Requisitos» como los RF); si hay UAT, la tarea que cierra un RF cita su `UAT-n` en la verificación.
- **Probador funcional:** «Entradas y datos» es el punto de partida de su inventario de entradas; los criterios de aceptación y los UAT, los resultados esperados, y el «Resultado en fallo», la base de sus casos negativos.
- **Cuestionador técnico:** el análisis entero pasa por él (modo *cuestionar*) para buscar ambigüedades, contradicciones y huecos antes de aprobarse.
- Si alguien encuentra un hueco más tarde, no lo rellena con una suposición: lo dice en su entrega y el orquestador lo lleva al analista. Si el análisis no lo resuelve, es una pregunta para el usuario.
