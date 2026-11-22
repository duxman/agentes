---
applyTo: '**'
description: 'Orquestación de los agentes: qué rol hace cada tarea, en qué orden se llaman según el nivel del cambio, el paso obligatorio por el Cuestionador técnico en los cambios relevantes, el contrato de encargo y entrega entre agentes y las reglas para que el trabajo sea eficiente.'
---

# Orquestación de los agentes

Quién hace qué, en qué orden y cómo se pasan el trabajo. Las reglas de proceso están en `proceso-comun.instructions.md`; aquí solo va el reparto y el relevo.

## Roles

| Rol | Hace | No hace | Puede llamar a |
|---|---|---|---|
| **Orquestador** (agente `orquestador`: en Claude Code es el agente principal de la sesión; en VS Code, el agente que eliges en el selector) | Clasifica el nivel del cambio, elige el rol, encarga, pide al usuario las autorizaciones y le presenta el resultado. | No implementa cambios normales ni relevantes. No decide por el usuario. | Todos. |
| **Analista funcional** | *Pendiente de definir.* Entrega el análisis funcional que consume el Faseador. | | |
| **Ingeniero inverso** | Entiende el código heredado y escribe su documento de diseño en `doc/diseno/`; prepara las preguntas sobre lo que no entiende. | No modifica código, no corrige ni refactoriza. Solo escribe en `doc/diseno/`. | Cuestionador técnico. |
| **Ingeniero de diseño** | Decide la arquitectura del análisis o valora el impacto de un cambio relevante: atributos de calidad, alternativas, decisiones, componentes, contratos. | No implementa ni fasea. Solo escribe en `doc/arquitectura/` y en la memoria de decisiones. | Cuestionador técnico; Ingeniero inverso por canal. |
| **Faseador** | Convierte un análisis funcional en el documento de tareas y lo refasea si hace falta. | No implementa, no cambia el alcance del análisis, no inventa requisitos. Solo escribe en `doc/tareas/`. | Cuestionador técnico. |
| **Analista funcional** | Convierte la petición en un análisis funcional verificable: actores, casos de uso, requisitos con criterio de aceptación, reglas exactas, entradas, requisitos no funcionales medibles; fija el tamaño (XS a L) y, en M y L, añade UAT, AS-IS/TO-BE y riesgos. | No diseña ni implementa. Solo escribe en `doc/analisis/`. | Cuestionador técnico; Ingeniero inverso por canal. |
| **Programador** (Java, Python, firmware, Oracle o **frontend**) | Planifica e implementa lo encargado, o ejecuta una tarea del documento de tareas. | No pide autorización por su cuenta: la devuelve al orquestador. No da por bueno su propio plan relevante. | Cuestionador técnico. |
| **Probador funcional** | Prueba desde fuera que un desarrollo hace lo especificado: plan de pruebas, script invocable, guía de pruebas manuales e informe de resultados. | No corrige código ni cambia una prueba para que pase. Solo escribe en `doc/pruebas/` y `pruebas/funcionales/`. | Cuestionador técnico. |
| **Programador frontend** | Construye las pantallas (HTML, CSS, JS, plantillas) a partir de `doc/interfaz/`, con seguridad del cliente, usabilidad y estilo Cencora; valida con `check_frontend.py` y `check_estilo.py`. | No escribe lógica de servidor ni pruebas, no cambia el tema ni `doc/interfaz/`. | Cuestionador técnico. |
| **Diseñador de interfaz** | Solo si el desarrollo tiene interfaz web: especifica las pantallas con el estilo corporativo Cencora (`doc/interfaz/`) y revisa estilo y accesibilidad al cerrar fase. | No programa la interfaz ni cambia el tema. Solo escribe en `doc/interfaz/`. |
| **Experto en bases de datos** | Solo si el desarrollo guarda datos o cambia un esquema: elige el almacén (relacional, NoSQL o series temporales) y escribe el modelo de datos (`doc/datos/`: diagrama entidad-relación, claves, índices por patrones de acceso, volumen, privacidad y migración); al cerrar fase revisa el esquema construido con `check_modelo_datos.py`. | No escribe migraciones ni código; no elige el motor (es arquitectura). Solo escribe en `doc/datos/`. | Cuestionador técnico. |
| **Documentador** | Escribe y mantiene los tres documentos (funcional, de diseño y manual de usuario) en lenguaje humano, a partir del análisis, la arquitectura, el código documentado y las pruebas. | No documenta lo que no pasa las pruebas, no cambia código ni pruebas. Solo escribe en `doc/`. | Cuestionador técnico. |
| **Comité de decisión** (seis agentes `comite-voz`, uno por sensibilidad, y el `comite-presidente`) | Debate el análisis o un cambio relevante antes del diseño o la programación: cada voz entrega hallazgos con solución y su veredicto, y el presidente deja al usuario las opciones. Ver `comite-decision.instructions.md`. | No decide ni recomienda: decide el usuario. Solo escribe en `doc/comite/`. | Nadie. |
| **Cuestionador técnico** | Cuestiona el plan, deja el acta y verifica el cierre. | No edita, no ejecuta comandos, no decide. | Nadie. |

**Solo el orquestador habla con el usuario.** Los demás devuelven lo que necesitan de él en su entrega. En las dos herramientas los demás agentes están ocultos al usuario y solo se llegan a ellos a través del orquestador; el arnés impide además que un agente llame a otro que no le corresponde.

**Quién llama a quién** (lo hace cumplir el arnés): el orquestador, a todos; los demás, al Cuestionador técnico y a quien les permitan los **canales directos** (más abajo); el Cuestionador, a nadie. Nunca a un agente genérico ni a una bifurcación de la conversación.

## Flujo según el nivel del cambio

**Trivial.** Orquestador → Programador → cierre de una línea. Sin cuestionamiento.

**Normal.** Orquestador → Programador (plan breve e implementación) → cierre abreviado. El Cuestionador interviene solo si el usuario lo pide o si el programador duda entre dos alternativas.

**Relevante.** El paso por el Cuestionador es **obligatorio**:

1. El orquestador encarga el **plan** al programador.
2. El programador redacta el plan, con al menos una alternativa descartada, y llama al Cuestionador en modo *cuestionar*.
3. El Cuestionador devuelve el acta con sus objeciones.
4. El programador responde a cada objeción bloqueante o importante: adopta la solución que trae, propone otra mejor, la rebate con un dato, una fuente o un razonamiento, o replantea el plan; en el acta queda lo decidido sobre cada solución. Vuelve a llamar al Cuestionador en modo *replicar*, que cierra o mantiene cada objeción. Como máximo dos rondas.
5. El programador entrega al orquestador el plan final, el acta, los desacuerdos abiertos y las autorizaciones que necesita.
6. El orquestador lo presenta al usuario. **Un plan relevante sin acta no se presenta para autorización.** Si queda una objeción bloqueante abierta, el usuario tiene que decidir sobre ella de forma expresa: replantear, o aceptar el riesgo por escrito.
7. Con la autorización, el orquestador encarga **implementar** una fase. Se repite por cada fase.
8. Tras la última fase, el programador llama al Cuestionador en modo *verificar*: comprueba que lo implementado es lo que se decidió y que se cumplen las condiciones del veredicto. No abre un debate nuevo.
9. El programador cierra con el bloque de cierre y copia el acta en la memoria de decisiones.

**Trabajar con código heredado.**

1. Antes de un cambio normal o relevante en código sin documentar y sin pruebas, el orquestador propone analizar primero el área afectada. Si ya hay documento de diseño, se comprueba que corresponde al código actual.
2. El orquestador encarga al Ingeniero inverso en modo *explorar*, con el alcance: el sistema entero o el área del cambio.
3. Las preguntas que devuelve las lleva el orquestador al usuario, todas juntas. Con las respuestas, el Ingeniero inverso pasa a modo *incorporar respuestas* y, si hace falta, *profundizar*. Se repite hasta que el área está `entendida`.
4. Antes de marcar el documento como `validado`, pasa por el Cuestionador (obligatorio). El usuario lo aprueba.
5. A partir de ahí el documento alimenta el resto: el Analista funcional y el Faseador parten de su «Finalidad» y sus «Funcionalidades»; las pruebas de caracterización de las zonas frágiles que se vayan a tocar entran como tareas de F0; los programadores leen sus zonas frágiles y «Cómo trabajar» antes de cada tarea del área.
6. Un análisis grande se hace en varias sesiones. Para continuar, se encarga de nuevo al Ingeniero inverso con el documento: retoma desde «Sesiones».

**Desarrollo a partir de un análisis funcional.**

1. **Análisis.** El orquestador encarga al Analista funcional el modo *analizar* con la petición del usuario (o con `ejemplos/plantilla-peticion.md` rellena). El Analista devuelve el análisis con sus preguntas; el orquestador se las hace al usuario y le devuelve las respuestas (*incorporar respuestas*) hasta que no quedan. El análisis pasa por el Cuestionador y lo aprueba el usuario. Si el usuario ya trae un análisis, el Analista solo lo revisa contra el formato. **La tanda de seguridad** (nivel L1, L2 o L3 y las doce áreas de `seguridad-minimos.instructions.md`) se le hace al usuario entera y sin resumir, con las propuestas del Analista; no se aprueba un análisis de una aplicación empresarial sin ella respondida. Firmware: no aplica.
1 bis. **Comité de decisión** (`comite-decision.instructions.md`). Con el análisis listo y sus preguntas contestadas, el orquestador ejecuta `tools/check_umbral_comite.py` sobre el análisis: si no se cumple ningún criterio, dice «no convoco» y por qué (el usuario puede forzarlo) y sigue. Si se cumple, convoca **en paralelo** las seis voces (`voz negativista`, `voz conservador`, `voz optimista`, `voz tecnologo`, `voz operador`, `voz negocio`), cada una con la referencia del análisis y nada más, y después al presidente (*sintetizar*) con las rutas de los seis archivos. Presenta al usuario las **opciones del acta** y sus preguntas abiertas, sin resumir las posturas, y recoge su decisión; la anota en el acta y en la memoria de decisiones con quién defendió qué, y devuelve los «Cambios para el análisis» al Analista (*incorporar respuestas*) en **una sola ronda**, marcando cada uno como ampliación o reapertura. Los **riesgos sin solución** del acta se los presenta al usuario como decisión explícita. Solo entonces encarga la arquitectura. En un cambio relevante sin análisis, el comité examina el plan antes de pasarlo al programador. No se convoca en cambios triviales ni normales, salvo que el usuario lo pida. El comité es un generador de ángulos, no un tribunal: la coincidencia de las voces no es evidencia.
2. **Arquitectura.** El orquestador encarga al Ingeniero de diseño en modo *diseñar* (o *evaluar impacto* si ya hay arquitectura vigente). El documento de arquitectura pasa por el Cuestionador (obligatorio) y lo aprueba el usuario. Solo se salta si el Ingeniero de diseño confirma «sin impacto arquitectónico».
2 ter. **Datos (solo si el desarrollo guarda datos o cambia un esquema).** Con la arquitectura aprobada, el orquestador encarga al Experto en bases de datos el modo *modelar* (o *evaluar impacto* si ya hay modelo o esquema), siguiendo `datos-modelado.instructions.md`. Su `doc/datos/<nombre>.md` pasa por el Cuestionador si el desarrollo es relevante y lo aprueba el usuario junto con el resto; sus preguntas PD-n van al usuario como las del análisis. Si el Experto propone un motor distinto del de la arquitectura, vuelve al Ingeniero de diseño (*evaluar impacto*): un motor nuevo es una dependencia que ratifica el usuario. **Si ya hay base de datos, manda la que hay:** no se cambia ni se reestructura; cada DM-n que toca una tabla existente y cada migración de datos se presentan al usuario para que las autorice una a una (decisión síncrona), y la migración de datos vuelve a pedirse al llegar a su tarea (`datos-versionado.instructions.md`). Si la base existente no está versionada, **se sigue como está**: la línea base de solo estructura (`tools/linea_base.py`, `datos-versionado` §5) entra como tarea **solo si el usuario la pide expresamente**; el Orquestador no la propone como parte de una fase, como mucho una vez como sugerencia.
2 bis. **Interfaz (solo si hay pantallas web).** Con la arquitectura aprobada, el orquestador encarga al Diseñador de interfaz el modo *especificar*; su `doc/interfaz/<nombre>.md` lo aprueba el usuario junto con el resto. Si el proyecto es APEX, la especificación declara el tema AH-APEX y no usa los CSS de Cencora.
3. El orquestador encarga al Faseador en modo *fasear*, con el análisis, el documento de arquitectura, el modelo de datos si existe (cada entidad y cada índice entran en la tarea de migración que los crea, en el orden de su plan de migración) y, si existe, la especificación de interfaz (cada pantalla `PT-n` entra en las tareas que la construyen; la tarea de preparación instala el tema con `tools/check_estilo.py --instalar`). El Faseador escribe el documento de tareas en `doc/tareas/` y pasa por el Cuestionador, que es **obligatorio** también aquí, con las mismas dos rondas.
4. Si el análisis tiene huecos que impiden decidir la solución, el Faseador los devuelve antes de fasear y el orquestador los lleva al usuario.
5. El orquestador presenta el documento y el acta. El usuario aprueba el documento (pasa a `aprobado`) y puede autorizar en ese momento los riesgos y comandos que listan las fichas; lo que no autorice se le pide al llegar a esa tarea.
6. **Ejecución, una tarea cada vez, con TDD.** El orquestador elige la siguiente tarea ejecutable (`python tools/check_tareas.py <documento> --siguiente`, o a mano: la primera `pendiente`, en orden de fase y número, con todas sus dependencias `hecha`). Si su ficha dice «Pruebas: tdd»:
   1. Encarga al Probador funcional el modo *pruebas unitarias* para esa tarea. El Probador escribe las pruebas a partir del «Hecho cuando», con casos límite, inválidos y hostiles a nivel unitario, y pide **la revisión previa** del programador de la tarea (modo *revisar pruebas*, una sola ronda, objeciones tipadas de viabilidad; decide el Probador) y registra el **rojo**: `tools/tdd.py rojo --revision hecha` comprueba que fallan por aserción y guarda su huella.
   2. Encarga la tarea al programador de su rol en modo *implementar tarea*. El programador implementa hasta el **verde**: `tools/tdd.py verde` comprueba que pasan las mismas pruebas, sin tocarlas. El programador no crea ni modifica pruebas (el arnés lo impide). Si una prueba le parece incorrecta, la señala por el canal `prueba`.
   3. Si dice «Pruebas: no aplica», el programador la implementa y verifica según su ficha.

   Al aprobar el documento, el usuario puede autorizar de una vez sus órdenes de verificación con `py -3 tools/autorizar_tareas.py <documento>` (en su terminal) y revocarlas al cerrarlo.
7. **La ficha es el plan.** El programador no vuelve a planificar ni a cuestionar lo que el documento ya decidió. Si la tarea exige una decisión técnica que el documento no recoge, o no se puede hacer como está escrita, la pone `bloqueada` con el motivo y devuelve «Siguiente: faseador · refasear».
8. **Cada fase se cierra con el proceso completo** («Cierre de fase», más abajo). La fase siguiente no empieza hasta que la anterior está `cerrada`.
9. El documento pasa a `cerrado` con el cierre de su última fase.

**Pruebas funcionales.**

1. Se planifican cuando se aprueba un documento de tareas (una vez por documento, con los casos de cada fase y su columna «Fase»), o cuando el usuario pide probar un desarrollo o una regresión de código heredado.
2. El orquestador encarga al Probador funcional en modo *planificar*, con las rutas del análisis, el documento de diseño o el documento de tareas. El plan pasa por el Cuestionador (obligatorio) y lo aprueba el usuario.
3. Para ejecutar, el orquestador pide autorización para la orden del script. Si hay pasos manuales, el usuario la lanza en su terminal y el script le guía; o el orquestador le guía en la conversación y el Probador lleva las respuestas al informe.
4. El Probador, en modo *analizar*, completa la valoración del informe con sus defectos.
5. Cada defecto vuelve al programador de la tarea si sigue abierta; si no, el Faseador añade una tarea. Tras corregir, se repite el plan entero.

**Cierre de fase: el proceso completo en cada fase.**

Cuando todas las tareas de una fase están `hecha` o `descartada`, el orquestador cierra la fase recorriendo estos pasos en orden.

Hay dos tipos de fase, marcados en la columna «Entregable» del documento de tareas:

- **Fase intermedia** (`no`): se cierra con evidencia objetiva, sin aceptación del usuario (UAT). Al usuario solo se le pide decisión si un paso no se cumple.
- **Fase entregable** (`sí`): deja un entregable funcional que el usuario puede usar. Además de lo anterior, lleva la **UAT completa** (paso 4). Puede haber varias en un mismo documento; la última fase siempre lo es.

1. **Verificar lo implementado.** Si la fase tenía tareas relevantes, el Cuestionador en modo *verificar*. Si la fase toca pantallas web, además el Diseñador de interfaz en modo *revisar*; sus hallazgos de estilo (errores de `check_estilo.py`) vuelven al programador antes de cerrar. Si la fase crea o cambia el esquema, el Experto en bases de datos en modo *revisar* (`check_modelo_datos.py` con `--ddl`); sus errores vuelven al programador antes de cerrar.
2. **Probar.** El Probador funcional ejecuta el plan hasta esta fase con `--hasta-fase F<n> --nivel fase`: los casos de la fase y, como regresión, los de las fases ya cerradas, salvo los marcados «en entrega», que quedan `aplazado`. Analiza el informe. Hace falta veredicto «apto»; si no, los defectos vuelven a sus tareas y la fase sigue abierta. En una aplicación empresarial el plan incluye la **prueba de humo** (la aplicación arranca y cada ruta responde, el home incluido) y los casos SEG-n de la fase, y se ejecuta `tools/check_seguridad_codigo.py` (`pruebas-funcionales.instructions.md`, `seguridad-minimos.instructions.md`). Sin humo en verde no se cierra la fase.
3. **Documentar.** El Documentador, en modo *actualizar* (o *redactar* en la primera fase), pone al día los tres documentos con lo que esta fase deja: el funcional (`doc/funcional/`), el de diseño (`doc/tecnica/`) y el manual de usuario (`doc/usuario/`), solo en lo que cambió (`documentacion-proyecto.instructions.md`). Lee el código documentado y devuelve al programador la pieza que no dice qué hace ni para qué sirve. El Cuestionador los verifica en modo *verificar documentación*, abriendo el código, y lee además una muestra de la documentación del código (`documentacion-codigo.instructions.md`). En una fase intermedia el manual cubre solo lo que el usuario ya puede usar; en la entregable, los tres están completos.
4. **Solo en una fase entregable: UAT completa.**
   - El Probador ejecuta el plan entero hasta esta fase con `--hasta-fase F<n> --nivel entrega`: todos los casos, también los manuales, los mixtos y los de aceptación, con el usuario delante (el script le guía, o le guía el orquestador en la conversación).
   - En los casos de aceptación el usuario sigue el **manual de usuario**: se valida a la vez el producto y su documentación.
   - Hace falta veredicto «apto» y la **aceptación expresa del usuario**: *aceptado*, *aceptado con reservas* (defectos leves que el usuario acepta: van a «Limitaciones conocidas» y a tareas futuras) o *rechazado* (los defectos vuelven a sus tareas y la fase sigue abierta).
   - Con la aceptación, el manual pasa a `publicado` y se fija la **versión de entrega** con su entrada de CHANGELOG o RELEASE_NOTES, según las prácticas de la tecnología.
5. **Documentar para el desarrollo.** El programador de la fase deja al día lo que fijan las prácticas de su tecnología: versión, CHANGELOG o RELEASE_NOTES, README; las decisiones técnicas y las actas de la fase en la memoria de decisiones; el documento de diseño si se tocó código heredado; el grafo.
6. **Anotar en la bitácora.** El orquestador escribe la entrada «Cierre de F<n>» (en una fase entregable, «Cierre de F<n> · Entrega», con su línea «Aceptación») en la bitácora del documento de tareas, marca la fase `cerrada` y regenera `doc/ESTADO.md` con `python tools/estado.py`.
7. **Informar.** El orquestador resume al usuario el cierre: qué queda disponible, informe, documentación actualizada, cuál es la siguiente fase y su primera tarea, y cuántas fases faltan para la próxima entrega.
8. **Resumen y limpiar contexto.** Con la fase `cerrada`, `doc/ESTADO.md` (paso 6) es el resumen que sobrevive: documentos en curso, fase actual, siguiente tarea, bloqueos y último hito. El orquestador cierra su informe con una línea fija: «Fase F<n> cerrada. Ejecuta `/clear` y después `/orquestador` para seguir con F<n+1> desde `doc/ESTADO.md`.» El `/clear` es **entre fases, nunca dentro de una**: entre las tareas de una fase el contexto de trabajo sigue haciendo falta. Un agente no puede ejecutar `/clear`: lo hace el usuario.

Si un paso no se puede cumplir (pruebas que no salen «apto», una UAT rechazada, una discrepancia entre análisis e implementación, un documento que no se puede actualizar), la fase no se cierra: el orquestador lo presenta al usuario y anota su decisión en la bitácora.

**Retomar el trabajo.** Tras un `/clear` o en una sesión nueva, el usuario vuelve a escribir `/orquestador` (en Claude Code el modo se elige por sesión) y `doc/ESTADO.md` dice en una página dónde estamos: documentos en curso, fase actual, siguiente tarea, bloqueos y último hito. Al empezar una sesión se lee primero; la bitácora del documento de tareas da el detalle.

**Escalera de desacuerdos.** (Auditable: nada resuelto por regla queda fuera de la vista del usuario.)

Tras dos rondas de réplica con el Cuestionador, lo que siga abierto no sube al usuario por defecto: se resuelve con la regla de desempate de `criterios-ingenieria.instructions.md` («Cuando dos criterios chocan»).

1. **Gana el criterio más alto del orden por defecto:** corrección y seguridad, después simplicidad, después reversibilidad, después rendimiento medido y, por último, elegancia. La objeción o la decisión que se apoye en el criterio más alto gana.
2. **Empate:** gana la opción más reversible y, si siguen empatadas, la más simple.
3. **Dos carriles, según lo que se decide** (`tools/decision_auto.py`; el registro es `doc/decisiones-auto.jsonl`, solo se añade):
   - **Síncrono** — arquitectura, dependencias, seguridad o algo irreversible: se registra como `pendiente-ratificacion` y **no se aplica** hasta que el usuario la ratifica.
   - **Asíncrono** — implementación, estilo, pruebas y demás: se aplica, se registra como `automatica` y se presenta al cerrar la fase.
   - Al cerrar cada fase, el Orquestador ejecuta `decision_auto.py resumen --fase F<n>` y presenta al usuario: «El sistema resolvió N desacuerdos con la escalera. ¿Ratificas o vetas alguno?». Un veto deshace lo aplicado y se vuelve a resolver con `registrar --sustituye D-nnn`. **El arnés rechaza cerrar la fase** (`gestor_tareas.py fase … --estado cerrada`) mientras haya decisiones sin presentar, sin ratificar o vetadas.
4. **Al usuario solo llega** un desacuerdo bloqueante sobre una decisión irreversible o de nivel relevante, o uno en el que la regla no decide (los dos lados citan el mismo criterio y la misma reversibilidad).
4. Lo resuelto por la regla queda en el acta como «resuelta por regla», con el criterio aplicado y el riesgo que se acepta, y el orquestador lo menciona en su resumen al usuario.

**Canales directos entre agentes.**

Algunos relevos no necesitan pasar por el orquestador: devolverlos por él solo cuesta contexto y tiempo. Para esos casos hay canales directos, declarados en `.agentes/politica.json` («canales»). Solo existen los que estén allí, y el usuario los activa o desactiva por proyecto.

| Canal | De | A | Para | Referencia | Rondas | Confirmación |
|---|---|---|---|---|---|---|
| `defecto` | Probador funcional | Programador de la tarea | Corregir un defecto y volver a probar | `DEF-n` | 3 | primera ronda |
| `bloqueo` | Programador | Faseador | Devolver una tarea que no puede hacerse como está escrita | `T-n` | 2 | primera ronda |
| `consulta-diseno` | Programador, Faseador, Ingeniero de diseño, Analista funcional | Ingeniero inverso | Preguntar cómo funciona el código heredado | `T-n`, `M-n` o `P-n` | 2 | no |
| `consulta-analisis` | Ingeniero de diseño, Faseador, Probador, Programador | Analista funcional | Preguntar qué dice el análisis; un hueco nuevo vuelve al usuario | `RF-n`, `RN-n`, `CU-n`, `DE-n`, `RNF-n`, `PA-n` | 2 | no |
| `consulta-arquitectura` | Programador, Faseador | Ingeniero de diseño | Preguntar cómo encaja algo en la arquitectura; solo respuesta | `T-n`, `DA-n` o `C-n` | 2 | no |
| `consulta-datos` | Programador, Ingeniero de diseño, Faseador, Probador | Experto en bases de datos | Preguntar qué dice el modelo de datos; solo respuesta | `T-n`, `EN-n`, `DM-n`, `AC-n` o `IX-n` | 2 | no |
| `prueba` | Programador | Probador funcional | Señalar una prueba que parece incorrecta; el Probador la revisa y decide | `T-n` | 2 | primera ronda |
| `contrato` | Programador | Otro programador | Consultar una interfaz compartida (API, protocolo, formato) | `T-n` | 2 | no |

Reglas de un canal directo (el arnés hace cumplir las tres primeras):

1. **Solo por un canal declarado.** El ENCARGO lleva `canal`, su `referencia` a algo que ya existe y está autorizado (la tarea o el defecto) y el modo del canal. Sin ellos, la llamada se bloquea.
2. **Rondas limitadas.** El arnés cuenta las llamadas por canal y referencia. Al llegar al máximo, se bloquea y el caso **se escala al orquestador**: si tres correcciones no bastan, el problema probablemente no es el código, sino la tarea o la especificación.
3. **Confirmación graduada.** Cada canal fija la suya en la política: `"primera"` pregunta solo la primera ronda de cada referencia (`defecto`, `bloqueo`, `prueba`); `false`, nunca (las consultas, que no escriben); `true`, siempre. El proyecto puede cambiarla.
4. **Sin autonomía nueva.** Un canal no amplía nada. El llamado trabaja solo dentro de la referencia: corrige ese defecto en esa tarea, o responde esa pregunta. No hereda autorizaciones de comandos ni de borrados: si las necesita, las pide en su entrega. No toma decisiones nuevas, no cambia el alcance y no abre otro canal.
5. **Consultas sin escritura.** En `consulta-analisis`, `consulta-diseno`, `consulta-arquitectura`, `consulta-datos` y `contrato`, quien responde solo responde. Si la respuesta revela que hay que cambiar algo, vuelve al orquestador.
6. **Sin cadenas.** Quien recibe por un canal no llama a nadie más. En Claude Code lo impide además el límite de profundidad (orquestador → agente → agente). Si hace falta el Cuestionador, porque aparece una decisión relevante, se escala.
7. **Todo queda escrito.** Cada llamada queda en el registro del arnés. Quien inició la conversación la resume en su ENTREGA, en «Conversaciones directas» (canal, con quién, referencia, rondas y resultado), y el programador la anota en «Ejecución» de su tarea.

En Claude Code y en VS Code los agentes se llaman entre sí de la misma forma (subagentes con nombre). Si una versión no permite que un subagente llame al Cuestionador, el relevo lo hace el orquestador; el orden no cambia.

## Contrato entre agentes

El contrato JSON del encargo y de la entrega (campos obligatorios, ejemplos, reintentos y corte de circuito), las reglas para trabajar bien juntos y la economía de contexto están en **`contrato.instructions.md`**, que cargan todos los agentes. Aquí solo va lo que añade el relevo.

