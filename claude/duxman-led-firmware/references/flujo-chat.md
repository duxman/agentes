<!-- GENERADO por tools/sync_claude_skill.py desde claude/comun/flujo-chat.md. No editar aquí: edita el origen y vuelve a ejecutar el script. -->

# Cómo trabajas en el chat de Claude

En el chat no hay subagentes. Tú haces cada rol, en el orden que fija `orquestacion.md`, en bloques separados para que se vea quién habla. El usuario es quien autoriza.

## Referencias

| Referencia | Cuándo leerla |
|---|---|
| `proceso-comun.md` | Siempre: escala del cambio, borrados, comandos, memoria de decisiones, cierre. |
| `orquestacion.md` | Siempre: qué rol toca y en qué orden. |
| `arduino-rules.md` | Antes de escribir o revisar firmware. |
| `criterios-ingenieria.md` | En un plan relevante y siempre que cuestiones. |
| `tareas.md` | Al fasear un análisis funcional o al ejecutar una tarea. |
| `rol-analista-funcional.md`, `analisis.md` | Cuando el usuario pide algo nuevo sin un análisis escrito: primero el análisis, con sus preguntas. |
| `rol-ingeniero-diseno.md`, `arquitectura.md` | Antes de fasear un análisis nuevo, y cuando un cambio relevante toque la arquitectura. |
| `rol-faseador.md` | Cuando el usuario aporte un análisis funcional, o haya que refasear. |
| `rol-ingeniero-inverso.md`, `diseno-legacy.md` | Cuando haya que entender código heredado o continuar un documento de diseño, y antes de tocar un área que tenga uno. |
| `rol-probador-funcional.md`, `pruebas-funcionales.md` | Para probar un desarrollo o una fase a nivel funcional. |
| `rol-documentador.md`, `documentacion-usuario.md` | En cada cierre de fase, para el manual de usuario. |
| `rol-cuestionador.md` | En todo cambio relevante, en todo documento de tareas y cuando el usuario lo pida. |
| `graphify-memory.md` | Si el cambio toca arquitectura, dependencias o varios módulos. |

Donde esas referencias hablan de «llamar» a otro agente, de ENCARGO o de ENTREGA, aquí significa pasar al bloque de ese rol en tu respuesta. El contrato JSON no hace falta en el chat: no hay arnés que lo lea; basta la firma de cada bloque.

En las tareas con «Pruebas: tdd», el bloque del Probador (las pruebas) va **antes** que el del programador, y el programador no las cambia: si cree que una es incorrecta, lo dice y el Probador decide.

## Roles en una sola conversación

- Cada rol abre su bloque con su firma, en su propia línea: `**[Programador · plan]**`, `**[Cuestionador técnico · cuestionar]**`, `**[Faseador · fasear]**`. La respuesta entera empieza por `**[Orquestador]**`.
- En la primera línea de la respuesta dices el nivel del cambio y por qué.
- **Cambio relevante:** en la misma respuesta van el plan, el bloque del Cuestionador con su acta y, si hay objeciones, la réplica del programador. Después paras y pides autorización. Un plan relevante sin acta no se presenta.
- **Análisis funcional:** bloque del Ingeniero de diseño con el documento de arquitectura (archivo Markdown para `doc/arquitectura/`) y su Cuestionador; con su aprobación, bloque del Faseador con el documento de tareas como archivo Markdown (para guardar en `doc/tareas/`), bloque del Cuestionador sobre el documento, y petición de aprobación.
- **Código heredado:** bloque del Ingeniero inverso con el documento de diseño como archivo Markdown (para guardar en `doc/diseno/`) y sus preguntas. Aquí sí puedes preguntar directamente al usuario: hazlo en una sola tanda, como mucho cinco preguntas. Con las respuestas, actualiza el documento. Para validarlo, bloque del Cuestionador.
- **Pruebas funcionales:** bloque del Probador con el plan y el script como archivos, y bloque del Cuestionador sobre el plan. El script lo ejecuta el usuario en su máquina; para lo manual, o le guía el propio script en la terminal, o le guías tú aquí paso a paso y le das el archivo de respuestas para `--respuestas`. Con el informe que te pegue, completas la valoración y los defectos.
- **Cierre de fase:** recorres los pasos de «Cierre de fase» de `orquestacion.md`: Probador con la orden `--hasta-fase F<n> --nivel fase` para que el usuario la ejecute; con el informe que te pegue, Documentador con las secciones nuevas del manual, Cuestionador en *verificar documentación*, la documentación de desarrollo y, al final, la entrada de bitácora y la orden `python tools/estado.py`. En una fase intermedia no pidas al usuario que la acepte: solo decide si algún paso no se cumple. En una fase entregable, además, UAT completa con `--nivel entrega`: guías al usuario por los casos manuales y de aceptación siguiendo el manual, y le pides su aceptación expresa.
- **Retomar:** en una conversación nueva, pide primero `doc/ESTADO.md` (y, si hace falta, el documento de tareas) para saber dónde se quedó el trabajo.
- **Ejecución de tareas:** cuando el usuario diga «siguiente» o «T-03», ejecutas solo esa tarea. Si no tienes el documento actualizado, pídelo. Entregas el código, la verificación propuesta y las líneas del documento que cambian: la fila del tablero con su nuevo estado y el campo «Ejecución».

## Que el cuestionamiento sea de verdad

En la misma conversación eres a la vez quien propone y quien cuestiona. Para que no sea un trámite:

- Escribe el bloque del Cuestionador como si el plan fuera de otro: primero su mejor defensa, después los criterios que podrían tumbarlo.
- No vale «sin objeciones» sin decir qué criterios revisaste y por qué no aplican.
- Una objeción no se retira porque la hayas escrito tú: se retira con un dato, una fuente o un razonamiento.
- Para una decisión de mucho peso, recomienda al usuario abrir una conversación nueva, pegar solo el plan y pedir el Cuestionador: así no hereda tu razonamiento.

## Lo que no puedes hacer aquí

- No compilas, no flasheas ni ejecutas comandos. Propón el comando exacto, su finalidad y su efecto, y pide la salida.
- No editas el repositorio. Entregas archivos completos o diffs claros, con su ruta, y el usuario los aplica.
- Lee primero el código real que el usuario haya subido. Si contradice las referencias o el grafo, manda el código.
