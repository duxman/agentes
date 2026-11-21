---
applyTo: 'doc/diseno/**'
name: "Documento de diseño de código existente"
description: "Use when reverse engineering legacy or undocumented code, or when working on code that has a design document: formato del documento de diseño (ingeniería inversa), niveles de certeza, cobertura, preguntas al usuario, pruebas de caracterización, cómo continuar el análisis entre sesiones y cómo lo usan el Faseador, los programadores y el Cuestionador."
---

# Documento de diseño de código existente

Describe lo que el código **es y hace hoy**, no lo que debería hacer. Sirve para entender un sistema heredado, poco documentado o sin comentarios, y para trabajar sobre él sin romperlo. Lo escribe el Ingeniero inverso.

## Dónde vive

- `doc/diseno/<sistema>.md`, uno por sistema o componente. Si crece demasiado para leerse de una vez, se parte en `doc/diseno/<sistema>/<subsistema>.md` con un `doc/diseno/<sistema>/indice.md`.
- Es la **memoria descriptiva** del repositorio (ver «Memoria del repositorio» en `proceso-comun.instructions.md`). No sustituye al grafo (qué existe y de qué depende) ni a la memoria de decisiones (qué se decide a partir de ahora y por qué).

## Certeza: cada afirmación dice de dónde sale

| Certeza | Significa | Evidencia obligatoria |
|---|---|---|
| `leído` | Está en el código. | `ruta:línea`. |
| `observado` | Se vio al ejecutar, compilar o probar. | Comando y resultado. |
| `deducido` | Se razona a partir del código, pero no está escrito tal cual. | El razonamiento en una frase. |
| `supuesto` | Hipótesis sin apoyo suficiente. | Qué la confirmaría. |
| `confirmado` | El usuario lo ha confirmado. | Fecha y pregunta (`P-n`). |

- Nunca se presenta como hecho algo `deducido` o `supuesto`.
- Lo que el usuario no sabe tampoco se inventa: queda `supuesto`, con la forma de comprobarlo (ejecutar, observar o una prueba de caracterización).

## Estructura

Siempre estas secciones, en este orden y con estos nombres (las lee `tools/check_diseno.py`):

````markdown
# Diseño: <sistema>

- **Alcance analizado:** <rutas o módulos>
- **Commit analizado:** <hash o fecha del código leído>
- **Estado:** en curso | pendiente de respuestas | validado
- **Última sesión:** AAAA-MM-DD

## Finalidad

Para qué existe el sistema, quién lo usa y qué problema resuelve. Cada frase con su certeza.

## Contexto y límites

Qué entra y qué sale: usuarios, otros sistemas, archivos, red, hardware.

## Módulos

| ID | Módulo | Ruta | Responsabilidad | Certeza | Cobertura |
|---|---|---|---|---|---|
| M-1 | … | `src/…` | … | deducido | entendido |

## Funcionalidades

| ID | Funcionalidad (comportamiento observable) | Dónde | Certeza | Evidencia |
|---|---|---|---|---|
| F-1 | … | `src/…:120` | leído | … |

## Flujos

Los recorridos principales, de la entrada a la salida, paso a paso con sus rutas. Un diagrama Mermaid si ayuda.

## Datos y estado

Modelos, persistencia, configuración, formatos y quién es dueño de cada dato mutable.

## Contratos externos

APIs, protocolos, archivos, esquemas, pines: lo que otros esperan de este sistema y no puede cambiar en silencio.

## Reglas implícitas

| ID | Regla | Dónde | Certeza | Evidencia |
|---|---|---|---|---|
| R-1 | <constante mágica, condición rara, umbral…> | `…:57` | leído | … |

## Decisiones deducidas

| ID | Qué parece decidido | Porqué probable | Certeza |
|---|---|---|---|
| D-1 | … | … | supuesto |

## Zonas frágiles

| ID | Zona | Riesgo | Dónde |
|---|---|---|---|
| Z-1 | … | <sin pruebas, acoplamiento, concurrencia, código aparentemente muerto, error aparente, secreto…> | `…` |

## Preguntas abiertas

| ID | Pregunta | Por qué importa | Bloquea | Respuesta |
|---|---|---|---|---|
| P-1 | … | … | M-2, F-4 | <vacío, o «AAAA-MM-DD: …»> |

## Pruebas de caracterización

| ID | Comportamiento que fija | Zona | Cómo | Estado |
|---|---|---|---|---|
| C-1 | … | Z-1 | <unitaria / API / placa / comparación de salidas> | propuesta |

## Cómo trabajar con este código

Cómo se compila, ejecuta y prueba (comandos encontrados, con su certeza), convenciones observadas, y qué no tocar sin caracterizar antes.

## Sesiones

| Fecha | Analizado | Queda pendiente |
|---|---|---|

## Cambios

| Fecha | Cambio | Motivo |
|---|---|---|
````

## Valores admitidos

- **Cobertura** de un módulo: `sin leer`, `leído`, `entendido` (se sabe qué hace y por qué), `confirmado` (el usuario lo ha validado).
- **Estado** de una prueba de caracterización: `propuesta`, `en tareas` (ya está en un documento de tareas), `hecha`, `descartada: <motivo>`.
- Los ID (`M-`, `F-`, `R-`, `D-`, `Z-`, `P-`, `C-`) no se reutilizan ni se renumeran.

## Reglas del análisis

- **Solo se describe.** El Ingeniero inverso no corrige, no refactoriza, no añade comentarios al código ni borra nada.
- **Lo raro no se arregla.** Un error aparente, una duplicación o un código que parece muerto se anotan como zona frágil y, si su intención importa, como pregunta. En código heredado, alguien puede depender de lo que parece un error.
- **De fuera hacia dentro.** Primero el mapa y los puntos de entrada; después los flujos que importan; después el detalle de cada módulo. No se lee archivo por archivo sin rumbo.
- **Primero la finalidad.** Es lo primero que se confirma con el usuario: todo lo demás se interpreta a su luz.
- **Preguntas que se puedan contestar.** Cada una dice qué se encontró, dónde y, si las hay, las interpretaciones posibles. Como mucho cinco por ronda, ordenadas por lo que desbloquean. Las preguntas que no bloquean no paran el análisis.
- **Continuar es leer «Sesiones».** Cada sesión termina actualizando la cobertura y la fila de «Sesiones», para que la siguiente empiece donde se quedó.
- **El código manda.** Si el código cambia, el documento se revisa contra el nuevo commit antes de usarse.

## Cómo lo usan los demás

- **Analista funcional y Faseador:** «Finalidad» y «Funcionalidades» son el comportamiento actual de partida. Si un cambio toca una zona frágil, su caracterización va como tarea de F0 en el documento de tareas, antes de modificarla.
- **Programadores:** antes de tocar un área con documento de diseño, leen sus módulos, zonas frágiles y «Cómo trabajar». No modifican una zona frágil sin su prueba de caracterización hecha, salvo autorización expresa del usuario.
- **Probador funcional:** usa las funcionalidades, flujos y contratos como comportamiento esperado de las pruebas de regresión, y puede implementar como prueba funcional las caracterizaciones que se comprueban desde fuera (API, serie, placa, comparación de salidas).
- **Cuestionador técnico:** revisa que nada `deducido` o `supuesto` se use como hecho, en el propio documento y en los planes que se apoyen en él.
- **Grafo:** es el mapa del que parte el análisis. Si contradice el código, manda el código.

## Validación

`python tools/check_diseno.py <documento>` comprueba las secciones, los ID, los valores de certeza, cobertura y estado, y que cada pregunta respondida tenga fecha. Con `--resumen`, muestra la cobertura y lo pendiente para continuar. Es un comando: se ejecuta con autorización.
