---
applyTo: 'doc/tareas/**'
name: "Documento de tareas"
description: "Use when creating, reading, executing or updating a task document: formato del documento de tareas que convierte un análisis funcional en fases y tareas atómicas, test de atomicidad, reglas de faseo, estados, quién escribe cada parte y cómo lo sigue un programador. Fuente única para el Faseador, los programadores, el Cuestionador y el Orquestador."
---

# Documento de tareas

Convierte un análisis funcional en fases y tareas atómicas que un programador ejecuta de una en una, sin reinterpretar el análisis ni adivinar qué significa «hecho».

## Dónde vive y quién escribe

- Un documento por análisis funcional: `doc/tareas/AAAA-MM-DD-<nombre-corto>.md`. La ruta no cambia durante su vida; el historial lo dan el control de versiones y la sección «Cambios».

| Parte | Quién la escribe |
|---|---|
| Todo el documento | El Faseador. |
| Columna «Estado» del tablero, criterios marcados y campo «Ejecución» de su ficha | El programador que ejecuta esa tarea. El arnés no le deja cambiar nada más. |
| Columna «Estado» de la tabla de fases, estado del documento y sección «Bitácora» | El Orquestador, al cerrar cada fase y ante cada hito. El arnés no le deja cambiar nada más, y la bitácora solo admite añadir. |
| Aprobación del documento | El usuario. |

**Cómo se actualizan los campos de control: con `tools/gestor_tareas.py`, no editando el Markdown.** Una línea de tabla mal escrita corrompe el estado y rompe el arnés; la orden cambia solo el campo pedido, comprueba rol y transición, escribe de forma atómica y se niega a dejar el documento peor (`check_tareas.py` sobre el resultado):

| Qué | Orden (con `--rol <tu rol>`, que el arnés comprueba) |
|---|---|
| Estado de tu tarea | `py -3 tools/gestor_tareas.py estado <doc> --tarea T-03 --estado "en curso"` (con `--motivo` si es `bloqueada`) |
| Marcar un criterio «Hecho cuando» | `py -3 tools/gestor_tareas.py criterio <doc> --tarea T-03 --n 2` |
| Campo «Ejecución» | `py -3 tools/gestor_tareas.py ejecucion <doc> --tarea T-03 --texto "…"` |
| Estado de una fase (solo el Orquestador) | `py -3 tools/gestor_tareas.py fase <doc> --fase F1 --estado cerrada` |

**Ciclo de una tarea, siempre en este orden y con estos nombres exactos** (`pendiente`, `en curso`, `por verificar`, `hecha`, `bloqueada`; los que llevan espacio, entre comillas; no hay otros ni se salta ninguno):

1. `estado <doc> --tarea T-nn --estado "en curso"` antes de tocar nada.
2. Implementar (y, con TDD, `tools/tdd.py verde`).
3. `criterio <doc> --tarea T-nn --n k` por cada criterio que se cumpla.
4. `ejecucion <doc> --tarea T-nn --texto "…"`.
5. `estado <doc> --tarea T-nn --estado "por verificar"`.
6. Ejecutar la verificación de la ficha (y `tools/check_cabecera.py`).
7. `estado <doc> --tarea T-nn --estado "hecha"`. Si la verificación falla, vuelve a `en curso`, no a `hecha`.

Si no puedes continuar: `--estado "bloqueada" --motivo "…"`, desde cualquier estado de trabajo.

Transiciones del programador: `pendiente → en curso → por verificar → hecha` y a `bloqueada` desde cualquiera; una sola tarea en curso; `hecha` exige todos los criterios marcados, «Ejecución» rellena y cabeceras de archivo correctas (`tools/check_cabecera.py --git`) (y, con TDD, el verde de `tools/tdd.py`). Si la orden rechaza algo, el motivo dice qué falta: se corrige, no se rodea. La edición a mano sigue limitada por campo como defensa de fondo, pero no es la vía normal.

Nadie más reescribe una tarea. Si una tarea está mal definida, el programador no la rehace: la pone `bloqueada` con el motivo y la devuelve al Faseador.

## Estructura

Siempre estas secciones, en este orden y con estos nombres (las lee `tools/check_tareas.py`):

````markdown
# Tareas: <nombre>

- **Análisis de origen:** `doc/…`
- **Estado del documento:** borrador | cuestionado | aprobado | en ejecución | cerrado
- **Creado:** AAAA-MM-DD
- **Cuestionamiento:** <entrada de la memoria de decisiones con el acta>

## Resumen

Qué se construye y para qué, en tres a cinco líneas.

## Alcance

**Incluye:** …
**No incluye:** …

## Requisitos

| ID | Requisito | Origen en el análisis |
|---|---|---|
| RF-1 | … | §… |

## Decisiones técnicas

| ID | Decisión | Alternativa descartada y por qué |
|---|---|---|
| DT-1 | <de arquitectura: «ver DA-n»; del faseo: la decisión> | … |

## Preguntas abiertas

| ID | Pregunta | Bloquea |
|---|---|---|
| PA-1 | … | T-… |

## Fases

| Fase | Objetivo | Entregable comprobable | Verificación de fase | Entregable | Estado |
|---|---|---|---|---|---|
| F1 | … | … | <casos PF-n del plan de pruebas> | no | pendiente |

## Tablero

| ID | Fase | Tarea | Rol | Nivel | Depende de | Estado |
|---|---|---|---|---|---|---|
| T-01 | F1 | <verbo + objeto> | programador-arduino | normal | — | pendiente |

## Fichas

### T-01 · <verbo + objeto>

- **Requisitos:** RF-1
- **Objetivo:** <qué comportamiento existe al terminar que antes no existía, en una frase>
- **Archivos:** crear `…` · modificar `…` · no tocar `…`
- **Hecho cuando:**
  - [ ] <criterio comprobable>
- **Pruebas:** tdd | manual: <casos PF-n> | no aplica: <motivo>
- **Verificación:** <unitaria | compilación | API | placa | manual> · <comando o procedimiento exacto>
- **Riesgo y autorización:** <borrados, cambios de riesgo y comandos que necesita, o «ninguno»>
- **Notas:** <contexto imprescindible, o «—»>
- **Ejecución:** —

## Bitácora

### AAAA-MM-DD · Documento aprobado

- **Siguiente:** F1, primera tarea T-01.

### AAAA-MM-DD · Cierre de F1 · <objetivo de la fase>

- **Disponible:** <qué puede hacer ya el usuario, en una o dos frases>
- **Pruebas:** `doc/pruebas/…/informe-….md` · apto · <n> casos (<n> de regresión)
- **Documentación:** manual (<secciones>) · CHANGELOG <versión> · README · memoria de decisiones (<entrada>) · grafo
- **Decisiones y avisos:** <decisiones del usuario, desviaciones, deuda aceptada; o «ninguno»>
- **Siguiente:** F2, primera tarea T-05.

### AAAA-MM-DD · Cierre de F2 · Entrega · <objetivo de la fase>

- **Disponible:** <qué entregable funcional recibe el usuario>
- **Pruebas:** `…/informe-….md` (nivel fase) y `…/informe-….md` (nivel entrega) · apto
- **Aceptación:** aceptado | aceptado con reservas (<DEF-…>) | rechazado · <fecha>
- **Documentación:** manual publicado (cubre hasta F2) · versión de entrega <…> · CHANGELOG · memoria de decisiones · grafo
- **Decisiones y avisos:** …
- **Siguiente:** F3, primera tarea T-08 · próxima entrega en F4.

## Cambios

| Fecha | Cambio | Motivo |
|---|---|---|
````

- Cada dato vive en un solo sitio. Rol, nivel, dependencias y estado están solo en el tablero; el detalle, solo en la ficha. El título de la tarea es el mismo en el tablero y en la ficha.
- Las preguntas abiertas que no queden se escriben como «Ninguna».
- **Bitácora:** solo crece. Una entrada por hito: aprobación del documento, cierre de cada fase, refaseo, bloqueo largo o decisión del usuario que cambie el rumbo. Cada entrada termina en «Siguiente», para que quien llegue sepa por dónde seguir. No se anota cada tarea: eso ya lo dice el tablero.
- **Estado de una fase:** `pendiente`, `en curso` o `cerrada`. Una fase solo está `cerrada` cuando todas sus tareas están `hecha` o `descartada` y la bitácora tiene su entrada «Cierre de F<n>»; si es entregable, con su línea «Aceptación».
- **Entregable:** `sí` si al cerrar la fase el usuario recibe algo funcional que puede usar por sí solo; `no` en las intermedias. Las entregables llevan UAT completa al cerrarse.

Las decisiones de arquitectura vienen del documento de arquitectura (`DA-n`, `arquitectura.instructions.md`) y aquí solo se citan. El documento de tareas solo añade las decisiones propias del faseo: orden, cortes de fase y tareas habilitadoras.

## Pruebas de cada tarea (TDD)

- **«Pruebas: tdd»** en toda tarea que cambia comportamiento: el Probador funcional escribe sus pruebas unitarias **antes** de implementar, a partir del «Hecho cuando», y registra el rojo con `tools/tdd.py`; el programador implementa hasta el verde sin tocarlas.
- **«Pruebas: manual: <casos>»** solo cuando lo que se construye no se puede ejecutar desde el equipo, como un flujo de Power Automate (`power-automate.instructions.md`): el Probador funcional escribe el guion paso a paso de esos casos, el usuario lo ejecuta en su entorno y devuelve lo que vio, y el Probador lo valora. La tarea no está `hecha` sin ese informe en «apto».
- **«Pruebas: no aplica: <motivo>»** solo en tareas sin comportamiento propio que probar: configuración, documentación, un pin declarado.
- Una tarea con TDD no está `hecha` sin su registro de rojo y verde; `check_tareas.py` lo comprueba.

## Test de atomicidad

Una tarea es atómica si cumple todo esto:

1. **Un objetivo.** Produce un único comportamiento observable, o una única pieza habilitadora que otra tarea necesita.
2. **Una verificación propia.** Se puede comprobar al terminarla, sin esperar a otras tareas.
3. **Un rol.** La hace un solo programador.
4. **Integrable sola.** Al terminarla, el sistema compila y lo que ya funcionaba sigue funcionando.
5. **Sin mezclas.** No mezcla refactor y funcionalidad: el refactor necesario es una tarea anterior.
6. **Autosuficiente.** Se entiende con su fila y su ficha; lo imprescindible del análisis está en «Notas».
7. **Del tamaño de una funcionalidad.** Manda la funcionalidad, no el recuento: una tarea es una funcionalidad completa y verificable. El límite numérico es solo una **orientación configurable por proyecto** (`.agentes/politica.json`, sección `tareas`: `limite_archivos` y `limite_lineas`, por defecto 5 archivos de producción y 200 líneas cambiadas, más sus pruebas; `null` quita el límite). Se supera sin problema si partir la funcionalidad dejaría trozos que no se pueden verificar solos: se justifica en «Notas». Al empezar un proyecto o en un cambio complejo se sube o se quita el límite en la política. Lo que no se hace es partir una funcionalidad solo para cumplir la cifra, ni mezclar dos funcionalidades por no llegar a ella.

Señales para **dividir** (por funcionalidad, no por tamaño): una «y» en el título que une dos objetivos; criterios de «Hecho cuando» que se comprueban de formas distintas; dos roles; más de cinco criterios; una verificación que solo es posible al final de la fase.

Señales para **unir**: una tarea sin comportamiento comprobable propio, como «crear la clase vacía» o «añadir el import».

## Faseo

- **Cortes verticales.** Cada fase termina en un entregable comprobable de punta a punta, no en una capa («toda la base de datos»), que además se puede documentar para el usuario: al cerrarla se prueba, se documenta y queda en la bitácora.
- **Primero el riesgo.** Antes lo incierto: hardware, integración con terceros, lo que el análisis deja menos claro.
- **F0 solo si hace falta,** para lo habilitador: entorno de pruebas, configuración, refactors previos y las pruebas de caracterización de las zonas frágiles (`doc/diseno/`) que el trabajo va a tocar.
- **Entregables.** Se marcan las fases tras las que el usuario puede usar algo completo y útil. Puede haber varias; la última siempre lo es. Entre dos entregas no debería haber muchas fases: cuanto antes llega algo usable, antes se detectan los malentendidos.
- **Tamaño orientativo:** de 3 a 8 tareas por fase (también configurable en el sentido de que manda la funcionalidad: una fase con una sola funcionalidad grande puede tener menos).
- **Orden.** Una tarea no depende de otra de una fase posterior. Una fase no empieza hasta que la anterior está `cerrada`, salvo que el usuario autorice adelantar tareas sin dependencias pendientes.
- **Pruebas dentro de la tarea.** La prueba unitaria de una tarea va en la misma tarea. Las pruebas que abarcan varias tareas (integración, carga, placa) van en la «Verificación de fase», que cita los casos `PF-n` del plan de pruebas funcionales cuando lo haya (`pruebas-funcionales.instructions.md`).

## Requisitos y trazabilidad

- Cada requisito del análisis tiene al menos una tarea, y cada tarea cita al menos un requisito o se marca `habilitadora`. Si el análisis trae UAT, la verificación de la tarea que cierra un RF cita su `UAT-n`.
- **Los SEG-n de la sección «Seguridad» son requisitos** como los RF: se copian a «Requisitos» y cada uno tiene su tarea (la autenticación, los roles, el registro de seguridad… no se dejan «para después»). La primera fase incluye la tarea que arranca la aplicación con su seguridad mínima, para que la prueba de humo tenga algo que probar.
- Los requisitos se copian del análisis sin cambiar su sentido. Lo que el análisis no dice no se rellena: va a «Preguntas abiertas», y las tareas afectadas quedan `bloqueadas` hasta la respuesta.

## Estados

| Estado de la tarea | Significa |
|---|---|
| `pendiente` | Sin empezar. |
| `en curso` | Un programador trabaja en ella. Solo una tarea a la vez, salvo autorización. |
| `por verificar` | Implementada; falta ejecutar su verificación. |
| `hecha` | Verificación pasada, todos los criterios marcados `[x]` y el campo «Ejecución» relleno. |
| `bloqueada: <motivo>` | No se puede continuar. El motivo es obligatorio. |
| `descartada: <motivo>` | No se hará. La fila no se borra. |

- Los ID (`T-01`, `RF-1`, `DT-1`, `PA-1`) no se reutilizan ni se renumeran. Una tarea nueva toma el siguiente número libre.
- El campo «Ejecución» recoge fecha, archivos tocados, resultado de la verificación y cualquier desviación respecto a la ficha.

## Cambios tras la aprobación

- Refasear lo hace el Faseador. Toca solo las tareas afectadas y lo anota en «Cambios».
- Si cambia una decisión técnica, el cambio pasa por el Cuestionador técnico. Si cambia el alcance, lo aprueba el usuario.
- El documento pasa a `cerrado` con el cierre de su última fase («Cierre de fase» en `orquestacion.instructions.md`).

## Validación

`python tools/check_tareas.py <documento>` comprueba la estructura, los estados, las dependencias (sin ciclos ni saltos hacia fases posteriores), la trazabilidad y que cada tarea `hecha` tenga sus criterios marcados y su ejecución. Con `--siguiente`, dice qué tarea toca. Es un comando: se propone y se ejecuta con autorización, como cualquier otro.
