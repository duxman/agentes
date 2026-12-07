# Adoptar documentos que ya existen

Decidido por el usuario el 2026-12-07. Un proyecto puede llegar con trabajo hecho: análisis, arquitectura, tareas, modelo de datos, pruebas y documentación escritos antes, a mano, con otra herramienta o con una versión anterior de estos formatos. **No se rehacen ni se tiran: se leen, se entienden y, si el equipo va a seguir trabajando con ellos, se pasan al formato que el equipo conoce.**

## Cuándo se reescribe y cuándo no

- **Siempre se leen enteros** antes de empezar el trabajo que dependa de ellos.
- **Primero se pasa el validador** de su tipo (tabla de abajo). Si sale bien, el documento ya está en el formato: no se toca.
- **Se reescribe lo que el equipo va a seguir usando:** el análisis del que se parte, la arquitectura vigente, las tareas que quedan por hacer, el modelo de datos, el plan de pruebas y la documentación que se va a mantener.
- **Lo que solo sirve de consulta** (un manual antiguo de otro sistema, actas, correos, presentaciones) se lee y se cita con su ruta. No se reescribe.
- Solo se adopta lo que hace falta para lo pedido. No se convierte el archivo entero del proyecto de una vez.

## Reglas, para cualquier documento

1. **Se lee entero**, con sus anexos y los documentos que cite. Si está en un formato que no se puede leer (Word, por ejemplo), se pide en Markdown, texto o PDF: no se trabaja con un trozo ni con un resumen.
2. **El original se guarda sin tocar** en la carpeta `original/` de su tipo (`doc/analisis/original/`, `doc/tareas/original/`…), con su nombre. Es la referencia: ante una duda, manda lo que dice el original. Nadie lo edita y ningún validador lo revisa.
3. **Se pasa al formato sin cambiar el contenido.** Cada cosa del original va a su sección con su mismo texto y su mismo sentido. No se resume, no se «mejora» la redacción y no se funde ni se parte nada; si hay que partir algo (un requisito que son varios, una tarea que no es atómica), se parte y se dice. Los identificadores del original se conservan si ya tienen la forma del formato; si no, se numeran y se anota de qué apartado del original sale cada uno («original §3.2»).
4. **Nada se queda fuera.** Lo que no encaja en ninguna sección no se descarta: va a la más cercana o se lista en la entrega para que el usuario diga dónde va. La entrega trae la correspondencia: cada apartado del original y dónde ha quedado.
5. **Lo que al original le falta, según qué sea:**
   - **Un dato o una decisión que no es del agente** (un requisito, una regla, un número, una prioridad, un plazo, quién puede hacer qué): **no se rellena, se pregunta.** Va como pregunta abierta, con una respuesta propuesta si el propio documento da base para ella.
   - **Algo que está en el código o en otro documento:** se saca de ahí, diciendo de dónde.
   - **Trabajo propio del agente que adopta** (las alternativas a una decisión, los criterios «Hecho cuando» de una tarea que aún no se ha hecho, los casos de prueba de un requisito): lo hace ahora y lo marca como **añadido al adoptar**, con la fecha. No se atribuye al original.
   - Nunca se inventa nada para contentar al validador.
6. **Lo que el original ya decide no se vuelve a preguntar ni se reabre.** Su origen es «original» y cuenta como dicho por el usuario. Si al adoptarlo el agente ve un riesgo en una decisión ya tomada, lo dice en su entrega; no la cambia.
7. **Las contradicciones se preguntan.** Si dos documentos no casan, no se elige uno. Si un documento no casa con el código, el código dice lo que hay hoy; lo que debería haber lo dice el usuario.
8. **Lo que ya está construido se comprueba en el código.** Que el original diga «hecho» no basta: se mira. Lo que dice hecho y no se encuentra es una pregunta.
9. **Primero, qué se ha entendido.** La entrega empieza por un resumen corto de lo que dice el documento. El usuario lo corrige si no es eso, antes de seguir.
10. **Lo adoptado pasa el mismo control que lo nuevo:** su validador y, donde es obligatorio, el cuestionador, que además lo coteja con el original (que no falte nada, que nada haya cambiado de sentido y que lo añadido esté marcado). El usuario aprueba lo mismo que aprueba siempre: el análisis. «Cambios» anota de qué original sale el documento y en qué fecha.

## Quién adopta qué

En este orden, porque cada uno se apoya en el anterior. Se salta lo que el proyecto no tenga.

| Documento de antes | Quién (modo *adoptar*) | Dónde queda | Validador | Lo propio |
|---|---|---|---|---|
| Análisis, requisitos, especificación funcional | `analista` | `doc/analisis/` | `check_analisis.py` | Ver «Adoptar un análisis ya hecho» en `analisis.md`. Si hay tareas o documentación pero **no hay análisis**, el analista lo levanta a partir de ellas, con lo que falte como preguntas: sin análisis cerrado no se sigue. |
| Documentación del código que ya existe | `ingeniero-inverso` | `doc/diseno/` | `check_diseno.py` | Es una fuente más, no la verdad: lo que dice entra como `deducido` hasta verlo en el código o hasta que el usuario lo confirme. |
| Arquitectura, diseño técnico, decisiones | `arquitecto` | `doc/arquitectura/`; las decisiones sueltas, a la memoria de decisiones | `check_arquitectura.py` | Las decisiones tomadas se respetan. Si no consta qué alternativas se descartaron, las valora ahora y las marca como añadidas al adoptar. Versiones y plataformas: las que hay instaladas, no las que tocarían hoy. |
| Modelo de datos, esquema, diccionario de datos | `experto-bd` | `doc/datos/` | `check_modelo_datos.py` | La base que existe manda: el documento describe lo que hay, y se coteja con el esquema real (`--heredado`). Adoptar el documento no cambia ni una tabla. |
| Pantallas, maquetas, guía de la interfaz | `disenador-interfaz` | `doc/interfaz/` | — | Cada pantalla, con el requisito que cubre. Los textos y mensajes del original, tal cual. |
| Tareas, plan de trabajo, lista de pendientes | `arquitecto` (segunda parte: fasear) | `doc/tareas/` | `check_tareas.py` | Ver «Tareas de antes», abajo. |
| Plan o casos de prueba | `probador` | `doc/pruebas/<nombre>/plan.md` | `check_plan_pruebas.py` | Los casos se conservan. Un resultado antiguo no cuenta como ejecutado hoy: se vuelve a ejecutar. |
| Documentación funcional, técnica y manual de usuario | `documentador` | `doc/funcional/`, `doc/tecnica/`, `doc/usuario/` | `check_documento.py`, `check_manual.py` | Lo que el documento antiguo afirma y no se ha comprobado en el código queda marcado «sin comprobar»: ni se da por cierto ni se borra. |

README, CHANGELOG y notas de versión se dejan como están y se siguen ampliando.

## Tareas de antes

Es lo más delicado: de ellas depende por dónde se sigue.

- **Hace falta su análisis.** Un documento de tareas cuelga de un análisis cerrado («Análisis de origen»). Si el original no lo tiene, primero se adopta o se levanta el análisis (tabla de arriba).
- **El estado de cada tarea se comprueba, no se copia.**
  - Dice hecha y se ve en el código: queda `hecha`, con sus criterios marcados, «Pruebas: no aplica: hecha antes de adoptar el documento» y «Ejecución: hecha antes de la adopción; <dónde se ve>». No se le exige el registro de rojo y verde que no pudo tener; si el original decía «Pruebas: tdd» y ese registro no está, «Notas» lo dice y nombra las pruebas que existan.
  - Dice hecha y no se encuentra, o está a medias: es una pregunta, y mientras tanto queda `pendiente` o `bloqueada` con el motivo.
  - Sin hacer: queda `pendiente`, con su ficha completa en el formato de hoy. Lo que pide (qué hay que construir) es lo del original; los criterios «Hecho cuando», las pruebas y la verificación los escribe el arquitecto a partir del análisis, como en cualquier faseo.
- **Una tarea antigua que no es atómica se parte**, y «Notas» dice de qué tarea del original sale cada una. El orden y las fases del original se respetan salvo que impidan trabajar; si se cambian, se dice en «Cambios».
- **Las fases que el original da por cerradas** llevan su entrada de cierre en la bitácora, marcada como cerrada antes de la adopción. Lo que entonces no se hizo (pruebas, documentación) no se da por hecho: se anota en esa entrada como pendiente.
- **La bitácora empieza con «Documento adoptado»:** de qué original sale, qué estaba hecho, qué quedaba y cuál es la siguiente tarea. A partir de ahí el documento se lleva como cualquier otro (`tools/gestor_tareas.py`, `tools/estado.py`).
