# Reestructuración de los agentes

Fecha: 2026-11-12.

# Fase 1: una regla, un sitio

Alcance: solo eliminar duplicados. No se ha cambiado el fondo de ninguna regla.

## Mapa de fuentes únicas

| Tema | Fuente única | Quién la referencia |
|---|---|---|
| Proceso (alcance, escrito, borrado, riesgo, fases, comandos, prácticas, cierre) | `copilot/instructions/proceso-comun.instructions.md` (NUEVO, `applyTo: '**'`) | Los dos agentes, `java.instructions.md`, `arduino.instructions.md`, la skill |
| Grafo de conocimiento | `copilot/instructions/graphify.instructions.md` | Los dos agentes, `proceso-comun` |
| Criterio técnico de firmware | `copilot/instructions/arduino.instructions.md` | Agente Arduino, skill (copia generada) |
| Premisas propias de Java y registro de prácticas | `copilot/instructions/java.instructions.md` | Agente Java |
| Resto de Java | `java-*.instructions.md` (sin cambios) | Agente Java |
| Contexto del proyecto firmware | `claude/duxman-led-firmware/references/project-context.md` (sin cambios) | Skill |

## Qué cambia en cada archivo

- `programador-java.agent.md` y `programador-arduino.agent.md`: frontmatter intacto. El cuerpo pasa a ser rol, tabla de «dónde viven las reglas», flujo de trabajo y orden de fuentes. Salen el bloque de Graphify pegado, las premisas numeradas, «Qué nunca haces», «Formato de respuesta» y (Arduino) «Reglas de contexto de código».
- `java.instructions.md`: «Premisas» se queda con lo propio de Java. «Prácticas declaradas» pasa de lista que repetía cada regla a registro fechado con las 19 entradas originales y un enlace a dónde vive cada regla. «Cómo procesar un PDF nuevo» y «Conocimiento ya extraído», intactos.
- `arduino.instructions.md`: recibe las reglas técnicas que solo estaban en el agente (modelo de placa, funciones especiales del pin, watchdog, `std::array`, librerías autorizadas, criterio de cierre, MicroPython solo con confirmación). «Comisión de cambios» pasa a «Cambios de riesgo en firmware».
- `graphify.instructions.md`: recibe las dos reglas que solo estaban en los agentes (no duplicar, revisar dependientes). El punto 7 remite al bloque de cierre común.
- `SKILL.md`: las 11 premisas pasan a 8 puntos propios del proyecto y del entorno Claude; el resto remite a las referencias.
- `references/arduino-rules.md` y `references/proceso-comun.md`: GENERADAS por `tools/sync_claude_skill.py`. Ya no se sincronizan a mano.
- `references/graphify-memory.md`: la regla de cierre remite al bloque común.
- `INSTRUCCIONES_PROYECTO.md`: de 9 premisas copiadas a 2 recordatorios de seguridad y la orden de usar la skill.

## Reglas unificadas (antes con dos redacciones)

- Comandos: queda la redacción estricta de Java («tampoco de solo lectura; el silencio no autoriza») para todos.
- Bloque de cierre: un solo formato de 7 líneas; cada tecnología añade las suyas.

## Cómo instalarlo

1. Copia `copilot/agents/` y `copilot/instructions/` sobre `.github/agents/` y `.github/instructions/`.
2. Copia `tools/sync_claude_skill.py` a `tools/` y ajusta `--skill` a donde guardes la skill.
3. Tras editar una instrucción: `python tools/sync_claude_skill.py`. En CI: `--check`.
4. Vuelve a subir `claude/duxman-led-firmware.skill` a Claude.

## Qué hay que comprobar

Los agentes ya no llevan las reglas dentro: dependen de que Copilot cargue o lea las instrucciones. Prueba un pedido con borrado y otro con un comando, y confirma que el agente sigue parando a pedir autorización.

# Fase 2: agente eliminado y memoria unificada

Esta fase sí cambia el fondo de algunas reglas. Autorizada por el usuario el 2026-11-12.

## Borrado

- `copilot/agents/Arduino y platform io agent local.agent.md`. Motivo: contenía restos de una conversación y un fragmento de `extension.ts`, y se solapaba con Programador Arduino. Qué deja de existir: ese agente en el selector de Copilot. Sus reglas útiles (pines input-only, no bloqueo, tabla de conexiones, detección C++/MicroPython) ya están en `arduino.instructions.md`. **Bórralo también de `.github/agents/`**: copiar encima no lo elimina.

## Memoria: dos sitios, definidos una vez

Definición en `proceso-comun.instructions.md`, apartado «Memoria del repositorio»:

| Memoria | Dónde | Regla |
|---|---|---|
| Estructural | `graphify-out/` | Generada por `graphify update .`. No se edita a mano ni guarda decisiones. |
| De decisiones | Java: `doc/decisiones-arquitectura.md` · Firmware: `doc/MEMORIA_PROYECTO.md` | Un archivo por repositorio. Cada entrada es el bloque de cierre con fecha. Se añade, no se reescribe. |

## Cambios de fondo

1. Desaparece `memoria/` como ubicación, y `graphify-out/` deja de ser sitio para decisiones.
2. El README ya no duplica las decisiones: recoge el estado vigente y enlaza a la memoria para el porqué.
3. El grafo pasa de «fuente de verdad» a punto de partida obligatorio: si difiere del código real, manda el código y se avisa de que está desactualizado.
4. El bloque de cierre exige la entrada en la memoria de decisiones.

# Fase 3: una sola carpeta de documentación, `doc/`

Decisión del usuario (2026-11-12): `docs/` era una errata; todo se unifica en `doc/`.

- Cambiadas todas las rutas `docs/…` a `doc/…` en `arduino.instructions.md`, `SKILL.md`, `references/graphify-memory.md` y `references/project-context.md` (`doc/MEMORIA_PROYECTO.md`, `doc/wiki/`, `doc/postman/`, etc.). Referencias generadas y `.skill` regenerados.
- Memoria de decisiones: Java `doc/decisiones-arquitectura.md`, firmware `doc/MEMORIA_PROYECTO.md`.

**Comprobar en el repo de firmware:** `project-context.md` era una instantánea que listaba la carpeta como `docs/`. Si en disco se llama `docs/`, hay que renombrarla (`git mv docs doc`) y revisar lo que la referencie por ruta: `tools/wiki-sync.ps1`, `tools/wiki-check-drift.ps1`, los workflows de CI (checks de changelog y de drift de la wiki), la plantilla de PR y los enlaces del README.

# Fase 4: escala del cambio, `applyTo` y versiones

Autorizada el 2026-11-12. Cambia el fondo de varias reglas.

## 4.1 Escala del cambio (`proceso-comun.instructions.md`)

El agente clasifica cada cambio y lo dice en la primera línea.

| | Trivial | Normal | Relevante |
|---|---|---|---|
| Qué es | Errata, comentario, formato, texto de documentación | Comportamiento dentro de un módulo | Arquitectura, API, dependencias, esquema, varios módulos, hardware, seguridad, riesgo |
| Plan | No | Breve | Por fases, con autorización |
| Grafo | Nada | Se consulta; actualización anotable como pendiente | Se consulta y se actualiza |
| Cierre | Una línea | Abreviado | Bloque completo + memoria de decisiones |

Ningún nivel relaja alcance, aviso antes de eliminar, riesgo, comandos ni prácticas declaradas (versionado incluido). En caso de duda, el nivel superior.

## 4.2 `applyTo`

| Instrucción | Antes | Ahora |
|---|---|---|
| `arduino` | sin frontmatter (Copilot no la aplicaba sola) | `**/*.{ino,cpp,hpp,h,c}`, `platformio.ini`, `boot.py`, `main.py` |
| `java` | todo Java y configuración | sin cambios |
| `java-basico`, `java-patrones` | todo Java y configuración | `**/*.java` |
| `java-version` | ídem | `.java` y archivos de build |
| `java-spring` | ídem | `.java`, build y `application*` |
| `java-spring-data` | ídem | `.java` y `application*` |
| `java-logging` | ídem | `.java`, `logback*.xml` y `application*` |
| `java-pruebas` | ídem + `.jmx` | `.java` y `.jmx` |
| `java-junit` | ídem | `**/src/test/**/*.java` |
| `java-pruebas-externas` | ídem + `.jmx` | `**/src/test/**/*.java` y `.jmx` |

El agente Java tiene ahora una columna «Cuándo se lee» y ya no carga las doce instrucciones en cada pedido.

## 4.3 Versiones

**Librerías.** Nueva regla única «Versiones de librerías» en `java-version.instructions.md`: las instrucciones fijan la línea mayor; la versión exacta sale del proyecto, del BOM o de la fuente oficial consultada en el momento, nunca de memoria. Números eliminados de las instrucciones (se conservan aquí por trazabilidad):

- `java-junit`: guía de usuario 6.1.3 (2026-11-01); Boot 4.1 gestiona `junit-jupiter` 6.0.3 y `mockito-core` 5.23.0.
- `java-pruebas-externas`: Selenium Java 4.51.0 (2026-10-09); Boot 4.1 gestiona Selenium 4.43.0; JMeter 5.6.3 (2026-11-01).
- `java-spring-data`: Spring Data 2025.1.

**Cabecera de auditoría Java.** Se mantiene (versión, fecha, resumen). Aclarado: la versión es la del proyecto en su build, no un contador por archivo; la cabecera describe solo el último cambio y el historial vive en RELEASE_NOTES/CHANGELOG; un formato sin comentarios (JSON) se registra en el RELEASE_NOTES. **Esto interpreta tu práctica del 2026-11-01: confírmalo o lo devuelvo a como estaba.**

**Firmware.** Nuevo `tools/bump_version.py`: sube versión y fecha en `platformio.ini` (todos los entornos), `release-info.json` y `README.md` a la vez. Simula por defecto, `--write` aplica, `--check` para CI. No escribe el CHANGELOG: avisa si falta la entrada. Probado solo con un repositorio de ejemplo construido a partir de `project-context.md`; ejecútalo primero sin `--write` en el repo real.

## Pendiente

- Probar en Copilot que los agentes siguen parando ante borrados y comandos, y que clasifican bien el nivel.
- Confirmar la sintaxis de `applyTo` con varios patrones separados por coma en tu versión de Copilot.
- Renombrar `docs/` a `doc/` en el repo de firmware si en disco se llama `docs/`.
- Registrar en «Prácticas declaradas» lo que apruebes de esta fase (escala, versiones de librerías, cabecera).

# Fase 5: agente Cuestionador técnico

Pedido del usuario (2026-11-12): un agente que cuestione las decisiones técnicas; todo es cuestionable y el porqué se rebate para buscar la mejor solución.

- NUEVO `copilot/agents/cuestionador-tecnico.agent.md`. Solo lectura (`tools: [read, search]`): no edita ni ejecuta. Vale para Java y firmware.
- Método: enunciar decisión y problema, leer código/grafo/memoria, construir primero la mejor defensa, etiquetar cada porqué (medido, documentado, razonado, supuesto), alternativas reales (incluidas «no hacer nada» y «la más simple»), objeciones con gravedad (bloqueante, importante, menor) y con lo que las resolvería, dos rondas de réplica por objeción, veredicto. Decide el usuario.
- Salida: un acta que se copia en la memoria de decisiones.
- `proceso-comun.instructions.md`: nuevo apartado «Cuestionamiento de decisiones». Obliga a los agentes programadores a nombrar una alternativa descartada en los cambios relevantes y a responder a las objeciones con argumento, no con insistencia.

Decisiones de diseño tomadas, todas cuestionables:

1. Se invoca a petición del usuario, no es un paso obligatorio. Alternativa: obligatorio en todo cambio relevante.
2. Es de solo lectura; el acta la registra quien implementa. Alternativa: darle permiso de edición solo sobre la memoria de decisiones.
3. Límite de dos rondas por objeción, para que no discuta en bucle.
4. Solo existe para Copilot. (Superado en la fase 6: existe también como subagente de Claude Code y es obligatorio.)

# Fase 6: Cuestionador obligatorio, criterios de ingeniería y agentes que se llaman entre sí (Claude Code)

Pedido del usuario (2026-11-12): el Cuestionador para Claude, como paso obligatorio, con las reglas de desarrollo de software claras, y agentes que se llamen entre sí dentro de un IDE.

## Archivos nuevos

| Archivo | Qué es |
|---|---|
| `copilot/instructions/criterios-ingenieria.instructions.md` | 17 criterios de ingeniería (pregunta + señal de alarma) y un orden por defecto cuando chocan. Vara de medir del Cuestionador y de los planes relevantes. |
| `copilot/instructions/orquestacion.instructions.md` | Roles, flujo por nivel, paso obligatorio, contrato ENCARGO/ENTREGA y reglas de eficiencia. Independiente de la herramienta. |
| `claude-code/CLAUDE.md` | Importa `proceso-comun` y `orquestacion` con `@`. Lo cargan la conversación principal y todos los subagentes. |
| `claude-code/.claude/agents/cuestionador-tecnico.md` | Subagente de solo lectura (`Read, Grep, Glob`). |
| `claude-code/.claude/agents/programador-java.md`, `programador-arduino.md` | Subagentes con `Agent` en sus herramientas para poder llamar al Cuestionador. |

## Cómo se llaman

```
Usuario <-> Orquestador (conversación principal)
                 |  ENCARGO: plan / implementar fase N
                 v
            Programador  --ENCARGO: cuestionar / replicar / verificar-->  Cuestionador técnico
                 ^                                                              |
                 +------------------------------ acta --------------------------+
```

- Solo el Orquestador habla con el usuario: en Claude Code un subagente no puede preguntarle.
- El Cuestionador es hoja: no llama a nadie.
- Cambio relevante: sin acta no hay plan que autorizar; tras implementar, verificación de cierre.

## Una sola fuente también entre Copilot y Claude

Los subagentes de Claude no copian el rol: su prompt remite al agente de `.github/agents/` y añade solo el contrato de Claude Code. Coste: una lectura de archivo más por llamada. Alternativa descartada: generar los subagentes con un script (más piezas que mantener).

## Cambios en lo existente

- `proceso-comun`: el Cuestionador pasa de «a petición» a obligatorio en lo relevante; nueva fila en la escala.
- `cuestionador-tecnico.agent.md`: tres modos (cuestionar, replicar, verificar); los ejes de ataque se sustituyen por la referencia a los criterios; el acta gana la columna «Criterio» y la línea «Verificación de cierre».
- Programadores de Copilot: pasos de cuestionamiento y verificación en el flujo.

## Instalación en un repositorio

1. `copilot/agents/` y `copilot/instructions/` van a `.github/agents/` y `.github/instructions/`.
2. `claude-code/CLAUDE.md` y `claude-code/.claude/` van a la raíz del repositorio.
3. Abre Claude Code en la raíz. La primera vez que exista `.claude/agents/`, reinicia la sesión para que cargue los subagentes.

## Hechos de Claude Code comprobados en su documentación (2026-11-12)

- Los subagentes son archivos Markdown con frontmatter en `.claude/agents/`; son obligatorios `name` y `description`; `tools` es la lista de herramientas permitidas.
- Un subagente carga los `CLAUDE.md` del proyecto y puede lanzar otros subagentes si tiene `Agent` (hasta tres niveles por defecto).
- Un subagente no dispone de `AskUserQuestion`.
- `CLAUDE.md` importa archivos con `@ruta`, relativa al archivo que importa.

Fuentes: https://code.claude.com/docs/en/sub-agents y https://code.claude.com/docs/en/memory

## Decisiones tomadas, cuestionables

1. Obligatorio solo en lo relevante; en lo normal, a petición. Alternativa: también en lo normal (más coste por cambio).
2. El programador llama al Cuestionador directamente, sin pasar por el Orquestador (menos idas y vueltas).
3. La obligatoriedad se apoya en instrucciones, no en un bloqueo técnico. Alternativa: un hook de Claude Code que impida editar sin acta.
4. Orden por defecto entre criterios: corrección y seguridad, simplicidad, reversibilidad, rendimiento medido, elegancia.
5. Modelo de los subagentes sin fijar: heredan el de la sesión.

## Pendiente

- Probarlo en Claude Code: que el programador llama al Cuestionador en un cambio relevante y que nadie edita sin autorización.
- En Copilot los agentes tienen `disable-model-invocation: true`: no se llaman entre sí; el relevo lo haces tú.
- La skill de chat `duxman-led-firmware` no incluye orquestación ni Cuestionador. (Resuelto en la fase 7.)
- Analista funcional: su fila en la tabla de roles está reservada.

# Fase 7: Arduino como lenguaje genérico y Faseador

Pedido del usuario (2026-11-12): resolver también Arduino, que es un lenguaje más de sus proyectos, y crear un diseñador de tareas («faseador») que convierta un análisis funcional en un documento de tareas claro, faseable y fácil de seguir por los programadores.

## Arduino genérico

- `arduino.instructions.md` deja de citar rutas de un proyecto concreto. La memoria de decisiones y las referencias de hardware son las que declare cada proyecto.
- La práctica declarada del 2026-11-07 (versión y fecha en cada commit) se generaliza: «en todos los sitios donde el proyecto las declare»; los archivos de DUXMAN-LED quedan como ejemplo. **Es tu práctica: confirma la nueva redacción.**
- Nueva regla de pruebas: la lógica sin hardware se separa de los pines y se prueba con `pio test` en un entorno `native`; cada cambio declara cómo se verifica.
- Ruta por defecto de la memoria de decisiones, una sola para todo: `doc/decisiones-arquitectura.md`, salvo que el proyecto declare otra (DUXMAN-LED declara `doc/MEMORIA_PROYECTO.md` en su contexto).

## Faseador

| Archivo | Qué es |
|---|---|
| `copilot/instructions/tareas.instructions.md` | Formato del documento de tareas, test de atomicidad (7 condiciones), reglas de faseo, estados y quién escribe cada parte. Contrato entre Faseador y programadores. |
| `copilot/agents/faseador.agent.md` | Agente Faseador (Copilot). Modos *fasear* y *refasear*. Solo escribe en `doc/tareas/`. |
| `claude-code/.claude/agents/faseador.md` | Subagente de Claude Code; llama al Cuestionador. |
| `tools/check_tareas.py` | Valida el documento (estructura, estados, dependencias, ciclos, trazabilidad, tareas «hechas» sin verificar) y con `--siguiente` dice qué tarea toca. |
| `ejemplos/2026-11-12-boton-modos.md` | Documento de ejemplo de firmware: 2 fases, 7 tareas, una hecha y una bloqueada. |

Flujo: análisis funcional → Faseador → Cuestionador (obligatorio) → aprobación del usuario → una tarea cada vez al programador de su rol → verificación de fase → cierre. La ficha de la tarea es el plan del programador: no se replanifica ni se vuelve a cuestionar lo ya decidido.

## Chat de Claude

- NUEVA skill `claude/programador-arduino` (genérica) y `claude/duxman-led-firmware` reorganizada: las dos llevan Programador, Faseador y Cuestionador, y juegan los roles por turnos en una sola conversación (`claude/comun/flujo-chat.md`).
- Las dos se generan desde las mismas fuentes con `tools/sync_claude_skill.py`. DUXMAN conserva solo lo propio (contexto, arquitectura, pines, versionado).
- `graphify-memory.md` pasa a `claude/comun/` como fuente común.

## Decisiones tomadas, cuestionables

1. Un documento por análisis, con estado en una sola columna del tablero. Alternativa: un archivo por tarea (más fácil de asignar en paralelo, más difícil de leer de un vistazo).
2. El programador solo cambia el estado y la «Ejecución» de su tarea; si la tarea está mal, la bloquea y la devuelve. Alternativa: dejarle corregir la ficha (más rápido, pierde la trazabilidad del faseo).
3. Tamaño orientativo de tarea: unos 5 archivos y 200 líneas. Es una cifra mía, no tuya.
4. El Cuestionador es obligatorio sobre todo documento de tareas.
5. Ejecución secuencial por defecto.

## Pendiente

- Probar el Faseador con un análisis funcional real.
- Definir el Analista funcional y el formato mínimo de análisis que espera el Faseador.
- No hay skill de chat para Java.

# Fase 8: Ingeniero inverso para código heredado

Pedido del usuario (2026-11-13): un agente que haga ingeniería inversa de código heredado, poco documentado y con pocos comentarios; que pregunte la funcionalidad que no entienda, entienda la finalidad y cree un documento de diseño que se integre en las otras fases y permita seguir trabajando con ese código.

## Archivos nuevos

| Archivo | Qué es |
|---|---|
| `copilot/instructions/diseno-legacy.instructions.md` | Formato del documento de diseño, cinco niveles de certeza con su evidencia, reglas del análisis y cómo lo usan los demás roles. |
| `copilot/agents/ingeniero-inverso.agent.md` | Agente (Copilot). Modos *explorar*, *profundizar*, *incorporar respuestas* y *actualizar*. Solo escribe en `doc/diseno/`. |
| `claude-code/.claude/agents/ingeniero-inverso.md` | Subagente de Claude Code. Sus preguntas las hace el Orquestador al usuario. |
| `tools/check_diseno.py` | Valida el documento y, con `--resumen`, dice la cobertura, las preguntas sin responder y dónde se quedó la última sesión. |
| `ejemplos/diseno-riego.md` | Documento de ejemplo de un sketch heredado. |

## Puntos clave

- Certeza obligatoria en cada afirmación: `leído` (con `ruta:línea`), `observado`, `deducido`, `supuesto` o `confirmado` por el usuario.
- Primero se confirma la finalidad; se analiza de fuera hacia dentro; preguntas en tandas de cinco como mucho, ordenadas por lo que desbloquean.
- Lo raro no se arregla: errores aparentes y código que parece muerto van a «Zonas frágiles» y, si importa su intención, a «Preguntas abiertas».
- Pruebas de caracterización para fijar el comportamiento antes de tocar una zona frágil; el Faseador las pone en F0.
- Se continúa entre sesiones con la tabla «Sesiones» y la cobertura por módulo.
- El Cuestionador revisa el documento antes de marcarlo `validado`.

## Integración

- `proceso-comun`: la memoria pasa a ser de tres tipos; la nueva es la **descriptiva** (`doc/diseno/`).
- `orquestacion`: nuevo rol y flujo «Trabajar con código heredado».
- Faseador: lee el documento de diseño y pone las caracterizaciones en F0; avisa si el área no tiene análisis.
- Programadores: no modifican una zona frágil sin su caracterización hecha, salvo autorización expresa.
- Cuestionador: un plan que se apoya en algo `deducido` o `supuesto` es una objeción.
- Chat: las dos skills de firmware incluyen el rol.

## Decisiones tomadas, cuestionables

1. El documento describe el presente; no propone mejoras. Las mejoras van al análisis funcional o al documento de tareas.
2. Tope de cinco preguntas por ronda.
3. El Ingeniero inverso puede ejecutar comandos de observación solo si el usuario los autoriza en el encargo.
4. Cuestionador obligatorio para validar el documento.

# Fase 9: Probador funcional

Pedido del usuario (2026-11-13): un agente que pruebe los desarrollos a nivel funcional, cree un script de prueba invocable o guíe al usuario si hace falta intervención manual, y deje un documento de partida y otro de salida; las pruebas suelen estar definidas en el análisis funcional o en el diseño.

## Archivos nuevos

| Archivo | Qué es |
|---|---|
| `copilot/instructions/pruebas-funcionales.instructions.md` | Contra qué se prueba, formato del plan (partida) y del informe (salida), el script, estados, veredicto y defectos. |
| `copilot/agents/probador-funcional.agent.md` | Agente (Copilot). Modos *planificar*, *ejecutar* y *analizar*. Solo escribe en `doc/pruebas/` y `pruebas/funcionales/`. |
| `claude-code/.claude/agents/probador-funcional.md` | Subagente de Claude Code. Ejecuta solo en modo no interactivo y con autorización. |
| `tools/arnes_pruebas.py` | Arnés reutilizable, solo biblioteca estándar: casos automáticos, manuales y mixtos guiados en la terminal, ayudas para órdenes, HTTP y puerto serie, e informe Markdown + JSON. Salida 0 apto, 1 no apto, 2 incompleto. |
| `ejemplos/pruebas-check-tareas/` | Plan, script e informe reales: prueban `tools/check_tareas.py`. |

## Puntos clave

- El esperado de cada caso sale de la especificación (análisis, diseño, tareas o una respuesta del usuario), nunca del código. Si no está especificado, se pregunta.
- Lo que solo una persona puede ver se resuelve con casos mixtos: el script actúa y el usuario confirma; si dice que no, el script le pregunta qué vio y lo guarda.
- El agente puede guiar en la conversación y llevar las respuestas al informe con `--respuestas`.
- `falla` (el sistema no hace lo esperado) se distingue de `bloqueado` (entorno o error del propio script).
- Cada ejecución deja un informe nuevo; nunca se sobrescribe. El probador solo completa «Valoración del probador» con los defectos DEF-n.
- El Cuestionador revisa el plan antes de aprobarlo.

## Integración

- Orquestación: nuevo rol y flujo «Pruebas funcionales». La «Verificación de fase» del documento de tareas la ejecuta el Probador; una fase que no sale «apto» no se da por verificada sin decisión del usuario.
- Documento de tareas: la verificación de fase cita los casos PF-n.
- Documento de diseño: sus funcionalidades sirven de esperado en regresión, y las caracterizaciones observables desde fuera las puede implementar el Probador.
- Cuestionador: nuevo foco para planes de pruebas.
- Chat: las dos skills de firmware incluyen el rol.

## Pruebas hechas

- Ejemplo real contra `check_tareas.py`: 4 automáticos pasan; el manual queda `pendiente manual` sin terminal y `pasa` con `--respuestas`.
- Suite provocada: distingue fallo, bloqueo por conexión rechazada y error del propio script; no sobrescribe informes en ejecuciones del mismo segundo.
- No probado: el modo interactivo con una persona en una terminal real, ni el puerto serie.

## Decisiones tomadas, cuestionables

1. Arnés propio en Python, sin dependencias, para firmware, API y herramientas; si el proyecto ya tiene un marco (Selenium, Postman), se usa ese.
2. El plan se hace una vez por documento de tareas, con casos de cada fase.
3. Veredicto estricto: «apto» solo si pasa todo el plan; una ejecución parcial es «incompleto».
4. Tras una corrección se repite el plan entero.

# Fase 10: Documentador y fase «Documentación y cierre»

Pedido del usuario (2026-11-13): un agente Documentador que escriba el manual de usuario a partir del análisis y del código ya probado, que solo escriba en `doc/usuario/`, y que el Cuestionador verifique que lo documentado coincide con lo implementado.

## Archivos nuevos

| Archivo | Qué es |
|---|---|
| `copilot/instructions/documentacion-usuario.instructions.md` | De dónde sale cada cosa, estructura del manual (por tareas del usuario), estilo, trazabilidad y verificación. |
| `copilot/agents/documentador.agent.md` | Agente (Copilot). Modos *redactar* y *actualizar*. Solo escribe en `doc/usuario/`. |
| `claude-code/.claude/agents/documentador.md` | Subagente de Claude Code. Sin herramientas de ejecución. |
| `tools/check_manual.py` | Valida el manual y cruza su «Trazabilidad» con los resultados de pruebas: error si una sección cita un caso que no pasa en el informe más reciente; aviso si un requisito probado no está documentado. |
| `ejemplos/usuario/validador-tareas.md` | Manual de ejemplo, verificado contra los resultados reales de `ejemplos/pruebas-check-tareas/`. |

## Reglas clave

- Manda lo implementado y probado: solo se documenta como disponible lo que tiene casos que pasan. Lo demás va a «Limitaciones conocidas» o se omite.
- Nombres literales del código; nada de capturas, cifras ni ejemplos inventados.
- Si análisis e implementación no coinciden, se documenta lo implementado y la discrepancia vuelve al usuario, que decide.
- Cuestionador en modo *verificar documentación* (obligatorio): cada paso, nombre, valor y mensaje del manual se contrasta con el código (`ruta:línea`) y con el informe (`PF-n`).

## Cierre

La orquestación gana la fase «Documentación y cierre» con una lista de cierre que aprueba el usuario: tareas cerradas, último informe apto (o excepción aceptada), manual verificado con la versión probada, decisiones y actas en la memoria, diseño actualizado si había código heredado, versión/CHANGELOG/README y grafo al día. El documento de tareas solo pasa a `cerrado` aquí.

## Pruebas hechas

- Manual de ejemplo contra un informe apto: 0 errores.
- Contra un informe donde PF-05 estaba pendiente: error en la sección que lo cita.
- Con los dos informes: manda el más reciente y no avisa del antiguo.

## Decisiones tomadas, cuestionables

1. Manual organizado por tareas del usuario, no por módulos.
2. El Documentador empieza solo con el desarrollo probado (o con una excepción aceptada por el usuario).
3. El Markdown es la fuente; Word, PDF o web se generan desde él.
4. La lista de cierre la recorre el orquestador, no un agente propio.

# Fase 11: cada fase ejecuta el proceso completo y deja rastro de dónde estamos

Pedido del usuario (2026-11-13): cada fase cerrada debe ejecutar todo el proceso; no hace falta UAT, pero cada fase debe dejar su documentación completa, que crezca poco a poco y sea legible para recordar en qué fase o punto nos hemos quedado.

## Qué cambia

- **«Documentación y cierre» deja de ser un paso final** y pasa a ser **«Cierre de fase»** (orquestación), en seis pasos: verificar (Cuestionador si hubo tareas relevantes) → probar hasta esta fase con regresión de las anteriores (Probador, veredicto «apto») → ampliar el manual con lo que la fase deja disponible (Documentador + Cuestionador) → documentación de desarrollo (versión, CHANGELOG, README, memoria de decisiones, diseño, grafo) → entrada de bitácora y `doc/ESTADO.md` → resumen al usuario. La fase siguiente no empieza hasta que la anterior está `cerrada`. El documento de tareas se cierra con su última fase.
- **Sin UAT:** la fase se cierra con evidencia objetiva; al usuario solo se le pide decisión si un paso no se cumple. Las pruebas funcionales lo dicen expresamente y limitan lo manual a lo que no se puede automatizar.
- **Bitácora** en cada documento de tareas: solo crece, una entrada por hito (aprobación, cierre de fase, bloqueo largo, refaseo, decisión del usuario), y cada entrada termina en «Siguiente». La escribe el orquestador.
- **Estados de fase:** `pendiente`, `en curso`, `cerrada`.
- **Manual incremental:** campo «Cubre» (hasta qué fase); en cada cierre se añade solo lo de esa fase.
- **`doc/ESTADO.md`**, generado por `tools/estado.py` a partir de los documentos (sin datos propios): documentos en curso, fase actual y progreso, tarea en marcha y siguiente, bloqueos, último hito, última prueba, manuales y diseños. En Claude Code se importa en `CLAUDE.md`, así que cada sesión arranca sabiendo dónde se quedó; el orquestador lo resume al empezar. En el chat, se pide al empezar una conversación nueva.

## Herramientas

| Herramienta | Cambio |
|---|---|
| `tools/estado.py` | NUEVA. Genera `doc/ESTADO.md`. |
| `tools/check_tareas.py` | Valida estados de fase y bitácora: error si una fase está `cerrada` con tareas abiertas o sin su «Cierre de F<n>»; aviso si falta la bitácora. Expone `ejecutables()` para `estado.py`. |
| `tools/arnes_pruebas.py` | `--hasta-fase F<n>`: casos de esa fase y anteriores; los posteriores quedan `fuera de ámbito` y no cuentan en el veredicto. El informe indica el ámbito y la fase de cada caso. |
| `tools/check_manual.py` | Exige el campo «Cubre». Ignora «no ejecutado» y «fuera de ámbito» al buscar el último resultado de cada caso. |

## Pruebas hechas

- Ejemplo de tareas con bitácora: 0 errores; con F1 marcada `cerrada` a destiempo: 2 errores (tareas abiertas y falta el cierre en la bitácora).
- `--hasta-fase F2` con un caso de F3 sin implementar: apto; sin ámbito: incompleto.
- `estado.py` sobre un árbol de prueba con tareas, manual, diseño e informe: ver `ejemplos/ESTADO-ejemplo.md`.
- Regresión de los ejemplos anteriores: sin cambios de comportamiento.

## Decisiones tomadas, cuestionables

1. El estado general es un archivo **generado**; la bitácora es la única narrativa escrita a mano. Así el estado nunca contradice al tablero.
2. Bitácora por hitos, no por tarea, para que siga siendo legible.
3. `doc/ESTADO.md` se carga en cada sesión de Claude Code (también en los subagentes): coste pequeño de contexto a cambio de no perder el hilo.
4. Regenerar el estado es un comando: necesita autorización como cualquier otro. Puedes autorizarlo de forma permanente como práctica declarada.

# Fase 12: UAT completa solo en las fases entregables

Pedido del usuario (2026-11-13): las UAT completas solo son necesarias cuando hay un entregable funcional, y puede haber varias fases entregables.

## Qué cambia

- **Columna «Entregable» (`sí`/`no`)** en la tabla de fases del documento de tareas. La marca el Faseador: `sí` si al cerrar la fase el usuario recibe algo funcional que puede usar por sí solo. Puede haber varias; la última siempre lo es.
- **Cierre de fase intermedia:** como en la fase 11, sin UAT. Pruebas con `--hasta-fase F<n> --nivel fase`.
- **Cierre de fase entregable:** además, **UAT completa** (nuevo paso 4): plan entero hasta la fase con `--nivel entrega`, incluidos manuales, mixtos y casos de aceptación con el usuario, que sigue el manual de usuario; veredicto «apto» y aceptación expresa (*aceptado*, *aceptado con reservas* o *rechazado*). Con la aceptación, el manual pasa a `publicado` y se fija la versión de entrega.
- **Plan de pruebas:** nuevo tipo `aceptación` y columna «Cuándo» (`siempre` / `en entrega`). Al menos un caso de aceptación por entregable. Un manual o mixto es `siempre` solo si sin él la fase no se puede verificar.
- **Bitácora:** el cierre de una entregable se titula «Cierre de F<n> · Entrega» y lleva la línea «Aceptación».
- **Manual:** lo que solo respaldan casos «en entrega» se documenta al llegar la entrega; entre entregas el manual está `verificado`, y `publicado` tras cada entrega aceptada.

## Herramientas

| Herramienta | Cambio |
|---|---|
| `tools/arnes_pruebas.py` | `--nivel fase|entrega` (por defecto, entrega). En nivel fase, lo marcado «en entrega» queda `aplazado` y no cuenta. Nuevo `s.aceptacion(...)`. El informe dice el nivel. |
| `tools/check_tareas.py` | Valida la columna «Entregable»; avisa si la última fase no lo es; error si una entregable está `cerrada` sin «Aceptación» en su cierre o con la entrega rechazada. |
| `tools/estado.py` | Muestra la columna «Entregable» y la **próxima entrega**: en qué fase y cuántas faltan. |
| `tools/check_manual.py` | `aplazado` no tapa un resultado anterior. |

## Pruebas hechas

- Cierre intermedio de F1: apto con un mixto aplazado y un caso de F2 fuera de ámbito.
- Entrega sin persona: incompleto (dos casos pendientes manuales). Entrega guiada con respuestas: apto.
- Entregable cerrada sin línea de aceptación: error; con ella: 0 errores.
- `estado.py` sobre el ejemplo: «Próxima entrega (UAT): al cerrar F2 — antes falta 1 fase».

## Decisiones tomadas, cuestionables

1. Por defecto, el script se ejecuta en nivel entrega (lo más completo); el cierre intermedio debe pedirlo con `--nivel fase`.
2. «Aceptado con reservas» cierra la entrega: los defectos aceptados van a «Limitaciones conocidas» y a tareas futuras.
3. Un rechazo deja la fase abierta, no crea una fase nueva.

# Fase 13: Orquestador como agente, invocación igual en las dos herramientas, firma y arnés estricto

Pedido del usuario (2026-11-13): que los agentes y el orquestador se invoquen igual que en Claude, que cada interacción diga quién contesta, y un arnés estricto que evite fugas y problemas.

## Orquestador e invocación entre agentes

| | Claude Code | VS Code (Copilot, harness Local) |
|---|---|---|
| Orquestador | `.claude/agents/orquestador.md`; la sesión arranca con él (`"agent": "orquestador"` en `.claude/settings.json`) | `.github/agents/orquestador.agent.md`, el único visible en el selector |
| A quién puede llamar | `tools: Agent(faseador, …)`: lista cerrada | `agents: [...]` con los nombres exactos |
| Resto de agentes | Subagentes; solo pueden llamar a `cuestionador-tecnico` | `user-invocable: false`, `disable-model-invocation: false`, `agents: ['Cuestionador técnico']` |
| Profundidad | `CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=2` (orquestador → agente → cuestionador) | `chat.subagents.allowInvocationsFromSubagents: true` |

## Firma

`proceso-comun` §9: cada respuesta empieza con `**[Rol · modo]**`; las entregas también; quien transmite el trabajo de otro lo atribuye. En el chat, cada bloque lleva su firma. Los subagentes de Claude Code tienen además un color propio.

## Arnés estricto

| Pieza | Qué hace |
|---|---|
| `.agentes/politica.json` | Política única para las dos herramientas: zonas de escritura por rol, a quién llama cada rol, si ejecuta y si usa la web, rutas protegidas, archivos de secretos, órdenes prohibidas, MCP permitidos. Solo la edita el usuario. |
| `.agentes/autorizados.json` | Órdenes que el usuario autoriza para siempre (vacío por defecto). |
| `tools/guardia.py` | Hook PreToolUse. Bloquea (salida 2), pregunta (`ask`) o no objeta. **Falla cerrado**: política ausente o rota, rol desconocido, entrada ilegible, herramienta desconocida o error interno → bloqueo. Si el propio guardián no arranca (falta Python), `|| exit 2` también bloquea. Registra cada decisión en `.agentes/registro/guardia.jsonl`, con los secretos ocultos. |
| Hook global `comun` | `.claude/settings.json` y `.github/hooks/guardia.json`: invariantes para todos (protegidos, secretos, órdenes prohibidas, fuera del repositorio). |
| Hook por agente | En la cabecera de cada agente, con su rol: zonas de escritura, delegación, ejecución y web. |
| Permisos de Claude Code | Segunda capa: `deny` de secretos y de la configuración, modo `default`, modo sin permisos desactivado. |
| `tools/test_guardia.py` | 14 pruebas con llamadas de Claude Code, VS Code y Copilot CLI. |

Qué impide:
- Escribir fuera de la zona del rol, en la configuración de agentes o del arnés, en secretos o fuera del repositorio.
- Leer secretos o salir del repositorio.
- Escribir claves, tokens o contraseñas.
- Órdenes de red, `git push`, borrados masivos, volcado de variables, ejecución encadenada a un intérprete.
- Órdenes con secretos.
- Encadenar algo a una orden autorizada.
- Delegar en agentes no permitidos, genéricos o bifurcaciones.
- Web con datos codificados.
- MCP no permitidos.

Las órdenes no prohibidas siempre se preguntan al usuario, salvo las autorizadas para siempre.

Regla nueva en `proceso-comun` §11: ante un bloqueo, el agente no busca otra vía; lo dice y decide el usuario.

## Límites conocidos (honestos)

- El control de escritura es por carpeta: un programador puede editar cualquier parte de `doc/tareas/`, no solo su estado.
- Una orden de shell podría escribir donde el rol no puede. Por eso toda orden no autorizada se pregunta al usuario.
- La firma la exige el proceso; ningún hook la verifica, porque ninguna de las dos herramientas expone de forma estable el texto de la respuesta.
- VS Code: hace falta `chat.useHooks`, el espacio de trabajo de confianza y el harness Local. El harness Copilot no admite `agents` y delega con su propia herramienta. Hay un fallo abierto (abril de 2026) en que un subagente no recibe la herramienta para llamar a otro; si ocurre, el orquestador hace de relevo. Los nombres de herramientas pueden cambiar entre versiones: lo desconocido se bloquea y se añade en `herramientas_extra`.
- Claude Code: los hooks de la cabecera de un agente de proyecto solo se ejecutan tras aceptar la confianza en la carpeta. El hook global sí se ejecuta siempre.
- Windows: los comandos usan `python` y `|| exit 2`. Esa sintaxis requiere cmd o PowerShell 7; compruébalo ejecutando `python tools\test_guardia.py`.

## Instalación

1. `copilot/agents/`, `copilot/instructions/` y `copilot/hooks/` van a `.github/agents/`, `.github/instructions/` y `.github/hooks/`.
2. `claude-code/CLAUDE.md` y `claude-code/.claude/` (agentes y `settings.json`) van a la raíz.
3. `raiz/.agentes/` y `raiz/.vscode/settings.json` van a la raíz. Si ya tienes `.vscode/settings.json`, añade las dos claves.
4. `tools/` va a `tools/`. Ajusta en `politica.json` la `memoria_decisiones` y las carpetas de código de cada programador si tu proyecto usa otras.
5. Ejecuta `python3 tools/test_guardia.py` en tu máquina: si no da OK, no confíes en el arnés.
6. Reinicia Claude Code y VS Code, y acepta la confianza en la carpeta.

# Fase 14: harness Local de VS Code

Pedido del usuario (2026-11-13): construir el harness Local para VS Code.

## Hallazgos (documentación de VS Code y GitHub, consultada el 2026-11-13)

- El harness Local está **obsoleto y se retira en febrero de 2027**; VS Code recomienda el harness Copilot.
- Local no aplica las reglas de sandbox y permisos en tiempo de ejecución: con Local, el guardián es la protección principal.
- Local solo bloquea con salida 2. El harness Copilot bloquea con cualquier salida distinta de 0, pero deja pasar si el hook supera su tiempo.
- El harness Copilot exige `"version": 1` en `.github/hooks/*.json`, usa los campos `bash`/`powershell`, ignora la lista `agents` y lee también los hooks de `.claude/settings.json`.

Por eso todo se ha construido para que funcione en Local ahora y en Copilot después. Guía de uso: `VSCODE-LOCAL.md`.

## Qué se añade o cambia

| Archivo | Cambio |
|---|---|
| `raiz/.vscode/settings.json` | Activa Local y lo deja como predeterminado (`chat.editor.localAgent.enabled`, `chat.defaultToCopilotHarness: false`, `chat.editor.preferCopilotHarness: false`), más hooks y subagentes anidados. |
| `copilot/hooks/guardia.json` | `"version": 1` y comandos para los dos harnesses: `command`/`windows` (Local) y `bash`/`powershell` (Copilot). |
| `tools/guardia.py` | Nombres de herramientas de Local; modo **aprendizaje**; salida de decisión válida a la vez para Claude Code, Local y Copilot; registro redirigible para pruebas (`GUARDIA_REGISTRO`); campos de agente ampliables desde la política. |
| `tools/instalar_agentes.py` | NUEVO. Instala en un repositorio (`--vscode`, `--claude`, `--simular`, `--forzar`) sin pisar nada distinto ni tus decisiones; fusiona `.vscode/settings.json`. |
| `tools/verificar_vscode.py` | NUEVO. Comprueba la instalación, los ajustes (admite comentarios), las cabeceras (con o sin PyYAML), la coherencia con la política, y hace 12 pruebas de humo con payloads de Local y de Copilot. |
| `tools/descubrir_herramientas.py` | NUEVO. Lista las herramientas no reconocidas del registro y propone su clase para `herramientas_extra`. |
| `tools/test_guardia.py` | 17 pruebas (nuevas: Local, salida compatible, modo aprendizaje y modo inválido). |
| `VSCODE-LOCAL.md` | NUEVO. Guía de instalación, verificación, uso, descubrimiento de herramientas y paso a Copilot. |

## Pruebas hechas

- Instalación en un repositorio vacío: 51 archivos; `verificar_vscode.py` da 0 errores y la prueba de humo 12 de 12, también sin PyYAML.
- Sabotajes detectados: agente sin hook, `disable-model-invocation: true`, nombre mal escrito en la lista del Orquestador, `chat.useHooks: false` en un settings con comentarios, hooks sin `version`.
- Reinstalación: no toca la política (en modo aprendizaje), los autorizados ni un agente modificado; solo añade las claves de settings que faltan.
- Descubridor: clasifica bien por el verbo inicial y deja sin proponer las que cambian el entorno (instalar extensiones).

## Lo que no he podido probar

No hay VS Code en este entorno. Queda sin comprobar en vivo:
- que Local ejecuta los hooks de cabecera y el común;
- los nombres reales de sus herramientas en tu versión;
- la llamada anidada entre subagentes (tiene un fallo abierto desde abril de 2026);
- los comandos de Windows.

La «prueba de fuego» de `VSCODE-LOCAL.md` sirve para comprobarlo en dos minutos.

# Fase 15: Programador Python

Pedido del usuario (2026-11-13): un agente de programación para Python como el de Java, estricto, con referencias de programación y buenas prácticas, siguiendo la metodología ya declarada.

## Archivos nuevos

| Archivo | Qué manda |
|---|---|
| `python.instructions.md` | Premisas (docstrings PEP 257, documentación, cabecera de auditoría con la versión de `pyproject.toml`, decisiones, cambios de riesgo, versiones fijadas, las herramientas del proyecto mandan), registro de prácticas y fuentes de referencia oficiales. |
| `python-basico.instructions.md` | Nombres (PEP 8), funciones, imports, excepciones (concretas, encadenadas, `assert` no valida), recursos con `with`, colecciones, dataclasses, clases, concurrencia (hilos, procesos, `asyncio` con `TaskGroup`). |
| `python-tipado.instructions.md` | Todo anotado, comprobador estricto, sintaxis según versión mínima, `Protocol`/`TypedDict`, `Any` y `type: ignore` solo justificados y con código. |
| `python-version.instructions.md` | Situación de versiones a 2026-11-13, política de versión (propuesta), librerías nunca de memoria y tabla de lo obsoleto o retirado. |
| `python-proyecto.instructions.md` | `pyproject.toml` (PEP 621), estructura `src/`, entornos (PEP 668), dependencias bloqueadas, herramientas, configuración y secretos. |
| `python-patrones.instructions.md` | Forma idiomática de cada patrón y antipatrones. |
| `python-pruebas.instructions.md` | Las pruebas como fase, bloque de pruebas del plan, pytest, dobles con `autospec`, determinismo. |
| `python-logging.instructions.md` | Un logger por módulo, configuración única, niveles con TRACE, **manejador probado de rotación diaria y por tamaño**, log de auditoría de rendimiento. |
| `python-seguridad.instructions.md` | Ejecución, serialización, SQL, archivos y comprimidos, criptografía y azar, red, dependencias. |
| `copilot/agents/programador-python.agent.md` | Agente con la misma forma que el de Java: tabla de instrucciones con «Cuándo se lee», flujo con documento de diseño y de tareas, Cuestionador y cierre con tipos y linter. |
| `claude-code/.claude/agents/programador-python.md` | Subagente de Claude Code. |

## Integración

- Política del arnés: rol `programador-python` (escribe en `src/`, `tests/`, `pyproject.toml`, bloqueos y requisitos, CHANGELOG, README, memoria y `doc/tareas/`; ejecuta con autorización; solo llama al Cuestionador). El Orquestador puede llamarlo; alias «Programador Python».
- Orquestador en VS Code y Claude Code, orquestación, Faseador, Ingeniero inverso, Cuestionador y criterios: Python añadido donde se enumeran las tecnologías.
- Pruebas: 18 del guardián (nueva: Python) y 14 de humo en `verificar_vscode.py`.

## Metodología

- Las prácticas declaradas para Java que son generales se registran como **extendidas a Python por decisión del usuario** (2026-11-13), con su origen.
- La política de versión (mínimo 3.12, preferente 3.14; 3.15 solo con dependencias que la soporten) es **una propuesta del asistente pendiente de confirmar**: está marcada así en el registro.

## Decisiones tomadas, cuestionables

1. Estructura `src/` para código nuevo. Un proyecto plano necesita añadir su carpeta de paquete a la política del rol.
2. Ruff como propuesta solo si el proyecto no tiene herramientas.
3. Rotación de logs con un manejador propio de 15 líneas en lugar de una dependencia. La biblioteca estándar no rota por día y tamaño a la vez.
4. Docstrings en estilo Google por defecto.
5. En Claude Code comparte color con el Programador Java, porque solo hay ocho colores; la firma los distingue.

# Fase 16: canales directos entre agentes y Python con `py`

Pedido del usuario (2026-11-13): Python funciona con `py`. Que los agentes de programación y diseño hablen entre sí para no consumir tokens de más, pero siempre de forma controlada y sin autonomía.

## Canales directos

Antes, todo relevo pasaba por el Orquestador, cuyo contexto crece con cada entrega. Ahora hay cuatro canales directos, declarados en `.agentes/politica.json` («canales»):

| Canal | De → A | Referencia | Rondas |
|---|---|---|---|
| `defecto` | Probador funcional → programador | `DEF-n` | 3 |
| `bloqueo` | Programador → Faseador | `T-n` | 2 |
| `consulta-diseno` | Programador o Faseador → Ingeniero inverso | `T-n`, `M-n`, `P-n` | 2 |
| `contrato` | Programador → otro programador | `T-n` | 2 |

Control técnico (guardián):
- Fuera de los canales, la delegación horizontal sigue bloqueada.
- El encargo debe llevar `Canal:` y una referencia válida.
- Las rondas se cuentan por canal y referencia en el registro protegido. Al agotarlas, se bloquea y se escala.
- Con `"confirmar": true` (el valor por defecto), cada llamada se pregunta al usuario mostrando canal, referencia y ronda.

Control por reglas (`orquestacion` · «Canales directos entre agentes»):
- El llamado trabaja solo dentro de la referencia y no hereda autorizaciones.
- Las consultas no escriben.
- No hay cadenas: quien recibe no abre otro canal. En Claude Code lo impide además la profundidad máxima de 2.
- Toda conversación directa se resume en la ENTREGA, en «Conversaciones directas».

Las listas `agents` de VS Code y las instrucciones de los agentes de las dos herramientas se han actualizado.

## Python con `py`

- `instalar_agentes.py --python "py -3"` reescribe los comandos de los hooks de Claude Code y VS Code, y la orden de Python de `CLAUDE.md`.
- `verificar_vscode.py`, en Windows, da error si un hook de Claude Code sigue usando `python3`.
- `INSTALACION-MANUAL.md` incluye la orden con `py -3`.

## Pruebas

- `test_guardia.py`: 20 pruebas. Las nuevas cubren las rondas 1 a 3 y el bloqueo de la cuarta, la cuenta por referencia, la falta de canal o de referencia, la llamada a uno mismo, los pares sin canal, la forma de VS Code, el registro y el canal sin confirmación.
- `verificar_vscode.py`: 16 de 16 en la prueba de humo.
- Instalación con `--python "py -3"`: 21 archivos ajustados y 0 errores.

## Decisiones tomadas, cuestionables

1. Solo cuatro canales; el Documentador no tiene ninguno.
2. Confirmación del usuario activada por defecto en todos. Se puede quitar por canal cuando haya confianza.
3. Las rondas se cuentan para siempre por referencia: un defecto nuevo necesita un DEF-n nuevo.
4. Una llamada preguntada y rechazada por el usuario cuenta como ronda (criterio conservador).
5. El harness Copilot en Windows sigue necesitando PowerShell para su hook común: sin cambios en esta fase.

# Fase 17: el Probador funcional, un adversario

Pedido del usuario (2026-11-13): que el probador sea un zarpas. Hay que probar límites y castigar las entradas con datos no válidos.

## Qué cambia

- **Inventario de entradas obligatorio** en cada plan: todo lo que entra al sistema, con lo que la especificación considera válido.
- **Cinco clases de prueba** (positiva, límite, inválida, hostil, robustez), con mínimos por entrada. El plan lleva las columnas «Clase» y «Entradas».
- **Invariantes de robustez R1–R7** como resultado esperado cuando la especificación no dice qué hacer con un dato malo: no caerse, no corromper, rechazar con claridad, no colgarse, no filtrar, recuperarse y, en firmware, dejar el hardware seguro. Se abre una pregunta para concretar el comportamiento.
- **`tools/valores_hostiles.py`**: 111 valores por tipo.
- **Arnés de pruebas**:
  - `s.variantes()`: un caso por cada valor, que pasa solo si pasan todos.
  - `s.fuzz()`: generación aleatoria reproducible, con `--semilla`.
  - `ctx.sin_fallo_interno()`: detecta trazas de Python, excepciones de Java, fallos de segmento y reinicios del ESP32.
  - `ctx.controlado()`: comprueba R1 y R3 de una vez.
  - El informe resume los resultados por clase.
- **`tools/check_plan_pruebas.py`**: rechaza un plan sin casos inválidos, de límite u hostiles por entrada, o sin robustez, y avisa si es complaciente. Lo exige el Probador antes del Cuestionador, y forma parte de `revisar_paquete.py` (ahora 15 comprobaciones).
- El Probador, el Cuestionador (foco en planes de pruebas) y el subagente de Claude Code se han actualizado.

## Demostración con nuestra propia herramienta

El plan de ejemplo contra `check_tareas.py` pasó de 5 casos complacientes a 14 adversarios (4 entradas, 5 clases). En su primera ejecución encontró **dos defectos reales**:

| Defecto | Caso | Corrección |
|---|---|---|
| DEF-1 · grave: los validadores se caían con una traza ante documentos que no están en UTF-8 | PF-08 (Latin-1, UTF-16, binario) | Lectura controlada en `check_tareas`, `check_diseno`, `check_manual` y `check_plan_pruebas`: mensaje y código 2. `estado.py` marca el documento como ilegible en lugar de caerse. Se acepta UTF-8 con BOM. |
| DEF-2 · leve: se aceptaba una tarea sin título | PF-14 | `check_tareas` lo rechaza. |

El informe no apto de esa primera ejecución y el apto tras corregir están en `ejemplos/pruebas-check-tareas/resultados/`. El validador de planes también encontró dos huecos en el plan del propio asistente: entradas sin casos inválidos.

## Decisiones tomadas, cuestionables

1. Más de la mitad de casos positivos solo genera un aviso, no un error.
2. Los mínimos se exigen por entrada, no por requisito.
3. El fuzzing se limita a cinco fallos por ejecución, para que el informe siga siendo legible.
4. Cuando la especificación calla, los invariantes valen como esperado, pero no cierran la pregunta.

# Fase 18: Ingeniero de diseño

Pedido del usuario (2026-11-13): además del Faseador, un ingeniero de diseño que valore la mejor arquitectura para el proyecto, siguiendo las reglas del análisis funcional y las de desarrollo de software (simplicidad, mantenibilidad, estabilidad…).

## Por qué ahora sí

En el chat «Instrucciones para orquestador y agentes» se desaconsejó un arquitecto separado porque duplicaba el modo plan del programador. Con las fronteras de esta fase sí aporta: hasta ahora las decisiones de arquitectura quedaban repartidas entre las «Decisiones técnicas» del Faseador y los planes de cada programador, sin nadie que las viera juntas.

| Rol | Decide |
|---|---|
| Ingeniero de diseño | La arquitectura: componentes, dependencias, contratos, datos, errores, concurrencia y seguridad, valorando alternativas contra los atributos de calidad del análisis. |
| Faseador | Solo el faseo: orden, cortes y tareas habilitadoras. Cita las `DA-n`. |
| Programadores | El detalle dentro del componente de su tarea. Si algo no encaja, consultan o bloquean; no cambian la arquitectura. |

## Qué se añade

- `copilot/instructions/arquitectura.instructions.md`:
  - cuándo hace falta el documento de arquitectura;
  - las reglas: los atributos de calidad salen del análisis, gana la alternativa más simple que cumple, no hay arquitectura especulativa y se respeta lo existente;
  - el formato fijo y cómo lo usan los demás.
- `copilot/agents/ingeniero-diseno.agent.md` y `claude-code/.claude/agents/ingeniero-diseno.md`. Modos: *diseñar*, *evaluar impacto* (incluye confirmar «sin impacto arquitectónico») y *responder*.
- `tools/check_arquitectura.py`: exige atributos priorizados y con origen, al menos dos alternativas y exactamente una elegida, decisiones justificadas por atributos que existen y con su reversibilidad, componentes sin dependencias circulares, trazabilidad de requisitos a componentes y riesgos con mitigación.
- `ejemplos/arquitectura-boton-modos.md`: la arquitectura del ejemplo de firmware, con tres alternativas, dos decisiones y cinco componentes.
- Política del arnés: rol `ingeniero-diseno`, que escribe en `doc/arquitectura/` y en la memoria de decisiones, no ejecuta órdenes y llama al Cuestionador. Nuevo canal `consulta-arquitectura` (programadores y Faseador → Ingeniero de diseño, solo respuesta, 2 rondas). El Ingeniero de diseño puede usar `consulta-diseno` con el Ingeniero inverso.

## Cambios en el flujo

- Análisis → **arquitectura** (Cuestionador obligatorio y aprobación del usuario) → faseo → plan de pruebas → tareas → cierres de fase.
- Un cambio relevante que toca la arquitectura pasa antes por el Ingeniero de diseño (`proceso-comun`).
- Se han actualizado el Faseador, los programadores, el Cuestionador (foco en arquitectura), el Orquestador en las dos herramientas, `CLAUDE.md`, las skills de chat y la instalación manual (los recuentos son ahora 11, 12 y 20).

## Pruebas

- `test_guardia.py`: 21 pruebas.
- Prueba de humo: 17 de 17.
- `revisar_paquete.py`: 16 de 16.
- `check_arquitectura.py`: detecta una dependencia circular, una justificación con un atributo inexistente y un componente que ningún requisito necesita.

## Decisiones tomadas, cuestionables

1. El Ingeniero de diseño no ejecuta órdenes ni escribe código: tampoco esqueletos de interfaces, que pasan a ser tareas de F0.
2. Solo se salta la arquitectura si el propio Ingeniero de diseño confirma «sin impacto arquitectónico».
3. Las decisiones de arquitectura (`DA-n`) se registran en la memoria de decisiones al aprobarse.

# Fase 19: respuesta a la segunda crítica externa

Crítica recibida (2026-11-13): fatiga de alertas, contratos de texto sin validar, ausencia de TDD, control solo por carpeta en documentos compartidos y arbitraje humano tras dos rondas. El usuario pidió las cuatro mejoras y que la autorización de órdenes la decida cada proyecto.

## 1. Control por campo en `doc/tareas/`

El guardián calcula cómo quedaría el documento tras la edición y lo compara línea a línea con el actual:
- **Programador:** solo el estado de una tarea en el tablero, sus criterios marcados y su «Ejecución». Una tarea por edición; sin inyectar campos, títulos ni tablas; no puede reescribir el documento ni crear otro.
- **Orquestador:** solo el estado de las fases y el del documento, y añadir a la bitácora, que no admite borrar ni reescribir.
- **Faseador:** sin restricción.

Se configura en `edicion_por_campos` de la política.

## 2. TDD: pruebas antes y por otro rol

- Las pruebas unitarias son zona del **Probador funcional** (modo nuevo *pruebas unitarias*). Los programadores no pueden escribirlas (`no_escribe`: `src/test/**`, `tests/**`, `test/**`, `test_*.py`…).
- **`tools/tdd.py`**: `rojo` exige que las pruebas fallen antes de implementar y guarda su huella SHA-256; `verde` exige las mismas huellas y que pasen.
- Cada ficha lleva «Pruebas: tdd | no aplica: motivo». `check_tareas.py` no da por hecha una tarea con TDD sin su rojo y su verde.
- Nuevo canal `prueba` (programador → Probador, solo para señalar una prueba que parece incorrecta).
- Las instrucciones de pruebas de Java, Python y Arduino indican ahora quién escribe las pruebas.

## 3. Contratos JSON validados

- **`tools/contratos.py`**: esquemas de ENCARGO y ENTREGA, con los modos válidos de cada rol.
- Antes de delegar, el guardián exige el bloque `json`. Comprueba que `de` y `para` son los reales, que el modo existe para el destino y que, en un canal, se usan el modo y la referencia del canal. Si algo falla, bloquea con la lista de errores.
- Al terminar el subagente, un hook (`guardia.py comun --post`, en `PostToolUse`) valida la entrega. Si no cumple, devuelve `"decision": "block"` con el motivo, y el que llamó pide rehacerla. Comprobado en la documentación de Claude Code; en VS Code queda por verificar en vivo.

## 4. Autonomía graduada y escalera de desacuerdos

- **Órdenes, decididas por proyecto** (sección `comandos` de la política):
  - `autorizar_perfil: false` por defecto, que conserva la práctica de preguntar.
  - Con `true`, el perfil de cada rol (compilar, probar, estilo, validadores) se ejecuta sin preguntar si no se encadena.
  - `siempre_preguntar` (subir firmware, instalar, reformatear, autorizar) se pregunta siempre.
  - `tools/autorizar_tareas.py`: el usuario autoriza de una vez las órdenes de verificación de un documento aprobado, y las revoca al cerrarlo.
- **Canales:** confirmación `"primera"` (solo la primera ronda por referencia) en `defecto`, `bloqueo` y `prueba`; ninguna en las consultas, que no escriben.
- **Escalera de desacuerdos:** tras dos rondas, gana el criterio más alto del orden de `criterios-ingenieria`; en empate, lo más reversible y después lo más simple. Al usuario solo llega lo bloqueante sobre algo irreversible o relevante, o lo que la regla no decide. El acta registra «resuelta por regla».
- **Práctica del usuario reformulada** (2026-11-13): de «ningún comando sin autorización» a «sin autorización del usuario, previa o puntual, decidida por proyecto».

## Pruebas

- `test_guardia.py`: 26 pruebas. Las nuevas cubren contratos de encargo y de entrega, control por campo, zonas de TDD y perfil por proyecto, y se han reescrito las de delegación y canales.
- TDD real con pytest: rojo registrado, verde rechazado al retocar la prueba, verde aceptado y rojo rechazado si ya pasa.
- `revisar_paquete.py`: 18 de 18.
- Prueba de humo: 17 de 17, con encargos JSON.

## Decisiones tomadas, cuestionables

1. El Probador escribe también las pruebas unitarias, en lugar de un rol nuevo.
2. Un «rojo» vale con cualquier fallo de la orden salvo que no se ejecute ninguna prueba. Que falle por el motivo correcto lo revisa el Cuestionador, no un programa.
3. El perfil de órdenes viene desactivado: cada proyecto lo activa.
4. La validación de la entrega no puede deshacer lo que el subagente ya hizo: solo obliga a rehacer la entrega.

# Fase 20: documentos aportados, Programador Oracle y Analista funcional

Pedido del usuario (2026-11-13): aprovechar los documentos aportados (plantilla de entrada, cuatro manuales en cuatro versiones y un diseño de ejemplo) para completar los agentes. Elegidas tres cosas: pasar las reglas a Java, patrones y observabilidad; crear un Programador Oracle; y crear el Analista funcional a partir de la plantilla. El diseño del servidor de impresión era solo un ejemplo para comparar IA.

## Valoración de los documentos

- **Las versiones se complementan**, no se sustituyen: Strategy solo está en la v3 de patrones, el procesamiento masivo en la v3 y la v4 de Oracle, OWASP en la v2 de observabilidad.
- Se ha unido lo útil, y la v2 de `INPUT_TEMPLATE` y la parte OWASP de la v2 de observabilidad llegaron sin sus bloques de código.
- **Varios ejemplos «correctos» no lo eran.** Se corrigieron al extraer las reglas:
  - interbloqueo al bloquear en el orden origen → destino (Java y PL/SQL);
  - `COMMIT` dentro de un cursor abierto (ORA-01555);
  - `SQLERRM` mostrado al usuario;
  - la traza fijada en otra conexión del pool;
  - reintentos de pagos sin clave de idempotencia;
  - un fallback que dice «encolado» sin encolar;
  - pruebas que dependen de los datos existentes;
  - Spring Boot 3, Java 21, JUnit 5, RFC 7807 y `RestTemplate`, frente a la práctica declarada y lo vigente.
- Quedan registrados como «conocimiento extraído»: los manuales no son referencia viva.

## Java, patrones y observabilidad

- `java-spring`: secciones «API REST y errores» (DTO validados, `ProblemDetail` según la RFC 9457, nunca un 200 con error, clave de idempotencia) y «Resiliencia» (tiempos límite, reintentos solo en lo idempotente con el `@Retryable` del núcleo de Spring Framework 7, circuit breaker con Resilience4j solo si hace falta, fallbacks honestos, mamparas).
- `java-spring-data`: N+1, bloqueo optimista antes que pesimista, bloqueos en orden fijo.
- `java-patrones`: «En Spring» (Strategy con mapa inyectado, Adapter para legados, eventos tras el commit, Outbox, Builder con `record`).
- Nueva `observabilidad.instructions.md`: traza W3C de extremo a extremo hasta la sesión de Oracle en la misma conexión, logs JSON, lo que nunca se registra y métricas.

## Programador Oracle

- Seis instrucciones: `oracle` (premisas y registro), `oracle-plsql`, `oracle-apex`, `oracle-ords`, `oracle-pruebas` (utPLSQL v3 con TDD) y `oracle-proyecto` (estructura, migraciones versionadas, versiones nunca de memoria y conexión sin credenciales).
- Agente en las dos herramientas.
- Rol `programador-oracle` en la política:
  - escribe en `db/`, `apex/` y `ords/`, pero no en `db/tests/`, que es del Probador;
  - perfil de órdenes `oracle` (SQLcl con conexión guardada);
  - participa en todos los canales de programador.
- El guardián bloquea ahora las órdenes de base de datos con `usuario/clave@base`.

## Analista funcional

- `analisis.instructions.md`: reglas (nada inventado, verificable, exacto en los límites, sin solución técnica) y formato fijo:
  - actores (`AT-n`) y casos de uso;
  - requisitos con criterio de aceptación;
  - reglas de negocio con valor exacto;
  - entradas y datos;
  - requisitos no funcionales medibles;
  - restricciones, fuera de alcance, preguntas abiertas y supuestos.
- `tools/check_analisis.py`, `ejemplos/analisis-boton-modos.md` (el análisis del ejemplo de firmware, coherente con su arquitectura y sus tareas) y `ejemplos/plantilla-peticion.md` (la plantilla de entrada, adaptada).
- Agente en las dos herramientas, con los modos *analizar*, *incorporar respuestas* y *responder*. Nuevo canal `consulta-analisis` hacia el Analista, solo respuesta y sin confirmación.
- El flujo empieza ahora por el Analista. El Ingeniero de diseño, el Faseador y el Probador parten del análisis, y el Cuestionador tiene foco propio para análisis.

## Pruebas

- `test_guardia.py`: 28 pruebas. Las nuevas cubren los roles del Analista y del Programador Oracle, el canal `consulta-analisis` y las credenciales en la orden.
- `check_analisis.py`: detecta un actor inexistente, un requisito sin criterio, uno no medible y un análisis aprobado con preguntas abiertas.
- `revisar_paquete.py`: 19 de 19, con 12 roles coherentes.

## Decisiones tomadas, cuestionables

1. El Programador Oracle escribe también las aplicaciones APEX y los módulos ORDS: un solo rol para todo lo que vive en la base de datos.
2. La versión de Oracle, APEX y ORDS no se fija: manda la del proyecto, y si hay que elegir se consulta la fuente oficial.
3. El Analista no ejecuta órdenes ni usa la web: trabaja con lo que le dan y pregunta.
4. Los actores usan el prefijo `AT-n` para no chocar con los atributos de calidad (`AC-n`) de la arquitectura.

## Fase 21 (1.5.1): correcciones del Programador Oracle, con APEX 24 y sin MCP

Tras la crítica objetiva del rol Oracle y el aviso del usuario («MCP no está permitido, usamos APEX 24»):

- **Perfil de órdenes:** `sql -S -name *` salía del perfil automático (con el perfil activado habría ejecutado cualquier script, `DROP` incluido). Ahora solo `sql -version`. Preguntan siempre: `project deploy|release|stage|verify|export|import`, `lb update|rollback|drop-all`, `apex import|export`, `utplsql run`, cualquier `sql … @script` y `DROP USER|TABLE|TABLESPACE`.
- **`dist/releases/**` protegido** (versión liberada, solo lectura).
- **MCP:** ya se bloqueaba cualquier `mcp__*` (`mcp_permitidos` vacío); queda escrito en la política y probado también para el rol Oracle.
- **APEX 24:** sin APEXlang ni utilidades de la 26.x; la exportación no se edita a mano (se exporta y se revisa el diff); `:ITEM` y nunca `&ITEM.` en SQL; `apex_escape`; protección del estado de sesión; APEX-SERT como auditoría humana; plan de versión consultado en fuente oficial.
- **TDD en PL/SQL:** contrato de interfaz previo (especificación + cuerpo esqueleto compilable con `-20999`); el rojo solo vale si los paquetes de prueba son `VALID` y fallan por aserción.
- **Puertas:** `USER_ERRORS`, `PLSQL_WARNINGS`, CODESCAN de SQLcl (Trivadis 4.4 congelado), utPLSQL 3.2.3 o posterior sin `COMMIT` en pruebas; integridad declarativa antes que disparadores; usuario de base de datos de mínimo privilegio.
- `test_guardia.py`: 28 pruebas, con casos nuevos (dist/releases, MCP, perfil Oracle).

Pendiente, valorado y aceptado con cambios: B1 auditoría de decisiones automáticas (`doc/decisiones-auto.jsonl`), B2 error exacto y tope de 2 reintentos en contratos, B3 revisión previa de pruebas (una ronda), B4 `gestor_tareas.py` con `doc/tareas.json`. Descartado: B5 sub-enjambres.

## Fase 22 (1.5.2): decisiones del usuario sobre versiones y cabecera

- **Versiones de plataforma (2026-11-14):** siempre la última LTS vigente, en todas las tecnologías; en Python, que no tiene LTS, la última estable con soporte activo y soportada por las dependencias. **La propone el Ingeniero de diseño** en la nueva sección obligatoria «Plataformas y versiones» de la arquitectura (fuente oficial y fecha, nunca de memoria); `check_arquitectura.py` exige versión, tipo de soporte y fuente. En un proyecto existente manda la versión que ya fija. Los programadores no eligen versión. Java deja de tener «mínimo 21» fijo; Python deja de tener «3.12/3.14» fijo.
- **Cabecera mínima de todo archivo (2026-11-14):** versión del archivo (SemVer, desde `1.0.0`), fecha y hora de la última modificación, función del archivo y último cambio, en Java, Python, Oracle y Arduino. Sustituye a la regla anterior (versión del proyecto, sin contador por archivo). La hora sale de `tools/ahora.py` (en el perfil de herramientas) y no se inventa.

## Fase 23 (1.5.3): tamaño de tarea por funcionalidad y configurable

El usuario acepta el límite de 5 archivos y 200 líneas pero pide que sea configurable (sería un lastre al inicio o en cambios complejos) y que se divida por funcionalidad. `politica.json` gana la sección `tareas` (`limite_archivos`, `limite_lineas`; `null` quita el límite). El test de atomicidad (punto 7) pasa a «del tamaño de una funcionalidad»: superar la cifra se justifica en «Notas»; no se parte una funcionalidad para cumplirla. El Faseador lee la política antes de fasear. El límite sigue siendo orientación, no una puerta automática del arnés.

## Fase 24 (1.6.0): versión y fecha con un estándar genérico

La versión del firmware se mantenía a mano y con nombres propios de un proyecto. Ahora es un estándar genérico para firmware y programas: SemVer 2.0.0, fecha ISO 8601 y CHANGELOG por versión (`proceso-comun`, «Versión y fecha del producto»). Un sitio manda y los demás se sincronizan; el proyecto los declara en `.agentes/version.json` (ejemplo en `ejemplos/version.json`). `tools/version.py` sustituye a `bump_version.py` (que tenía grabados los nombres de un firmware): simula, `--write` aplica, `--check` verifica, `--nivel`/`--set` eligen la versión. En el perfil de herramientas, salvo `--write`, que siempre pregunta. Se instala con el resto. Nueva comprobación en `revisar_paquete.py` (20).

## Fase 25 (1.7.0): las cuatro mejoras de la segunda ronda de propuestas externas

Aceptadas con cambios; la quinta (sub-enjambres por dominio) se descartó (ahorro de contexto marginal; se mide con `/context` y se limita con `permissions.deny`, `Agent(a,b)` y el campo `agents`).

- **B2 · contratos con error exacto y circuito cortado.** El rechazo de una entrega ya traía los errores del validador; ahora la devuelve con «intento n de 2», cuenta los rechazos seguidos por destino y referencia (`rechazos_seguidos`, desde el registro) y al tercero emite `continue: false` con el último error. Una entrega válida reinicia la cuenta. Configurable: `contratos.max_reintentos` (2).
- **B4 · `tools/gestor_tareas.py`.** Órdenes `estado`, `criterio`, `ejecucion` y `fase` con rol y transición comprobados, una tarea en curso cada vez, `hecha` solo con criterios marcados y «Ejecución», escritura atómica y rechazo de lo que deje el documento inválido (`check_tareas.py`). El guardián exige que `--rol` sea el rol que llama. **Desviación de lo valorado:** el Markdown sigue siendo la fuente (no `doc/tareas.json`), porque `check_tareas`, `estado` y `tdd` lo leen y reescribirlos añadía riesgo; la edición a mano sigue limitada por campo como defensa de fondo.
- **B3 · revisión previa de las pruebas.** Modo nuevo `revisar pruebas` en los cuatro programadores; objeciones tipadas en la entrega (`api-inexistente`, `mock-inalcanzable`, `dato-imposible`, `no-compila`, `aserción-ambigua`, `entorno-no-disponible`) validadas por `contratos.py`; solo viabilidad, una ronda, decide el Probador. `tdd.py rojo` exige `--revision hecha` (o `no-aplica:<motivo>`) y avisa si el rojo parece de compilación y no de aserción.
- **B1 · auditoría de decisiones automáticas.** `tools/decision_auto.py` y `doc/decisiones-auto.jsonl` (solo se añade): carril síncrono (arquitectura, dependencias, seguridad, irreversible: no se aplica hasta ratificar) y asíncrono (se aplica y se presenta al cerrar la fase). `gestor_tareas.py fase … --estado cerrada` se rechaza con decisiones sin presentar, sin ratificar o vetadas. Ratificar y vetar siempre preguntan.
- **Pruebas:** `test_guardia.py`, 31; `revisar_paquete.py`, 22 comprobaciones (nuevas: gestor, decisiones, versión).
- **Pendiente a mano del usuario:** carpeta `doc/` del repositorio de firmware (el paquete no hace nada).

## Fase 26 (1.8.0): respuesta a la revisión externa de la 1.7.0

Valoradas una a una; adoptadas cuatro con cambios, rechazada una, aceptada una y una pasa al usuario.

- **Corte de circuito por agente, no por sesión.** El tercer rechazo seguido de una entrega (mismo destino y referencia o tarea) bloquea nuevas delegaciones a ese agente (PreToolUse) y manda al Orquestador a preguntar al usuario con dos opciones. Solo el usuario reabre (`tools/reabrir_circuito.py`, que siempre pregunta). `contratos.corte: "sesion"` conserva el corte de sesión para ejecuciones sin supervisión.
- **La revisión previa de pruebas se comprueba, no se declara.** El encargo admite `tarea` (obligatoria en el modo *revisar pruebas*); el arnés registra cada entrega aceptada con modo y tarea; `tdd.py rojo --revision hecha` exige que conste en el registro (que los agentes no pueden escribir). Sin criptografía: la protección del registro basta.
- **Escrituras cruzadas con la tarea en curso.** El guardián lee la ficha de la tarea en curso del programador y, si escribe un archivo que no figura en «Archivos» (o está en «no tocar»), pregunta (`tareas.archivos_fuera`: `preguntar` por defecto, `bloquear` o `desactivado`). CHANGELOG, README, RELEASE_NOTES, `doc/` y la memoria están exentos.
- **La hora de la cabecera ya no la escribe el agente.** `tools/check_cabecera.py` comprueba los cuatro campos, que la hora no sea futura ni se aparte de la fecha real del archivo y que la versión suba si el contenido cambió; `--estampar` pone la hora del sistema. `gestor_tareas.py` rechaza `hecha` con cabeceras incorrectas. No se usa un hook de Git (no hay garantía de que el entorno lo permita ni cabecera común a todos los lenguajes).
- **Rechazado:** parser de AST de Markdown (dependencia externa; no conserva el formato al reescribir). El Markdown sigue siendo la fuente; `tareas.json` queda como opción si hay roturas reales.
- **Aceptado sin cambios:** Python sin LTS (última estable con soporte activo).
- **Para el usuario:** `VERIFICACION-ENTORNO-REAL.md` (lista de comprobación en Windows nativo) y `tools/medir_hooks.py` (latencia y concurrencia del registro; medido en Linux: ~35 ms por llamada, 32 guardianes simultáneos sin pérdida).
- **Pruebas:** `test_guardia.py` 33; `revisar_paquete.py` 24 comprobaciones.

## Fase 27 (1.8.2): primera sesión real (Claude Code 2.1.325 en Windows)

Encargo «explorar» del Orquestador al Ingeniero inverso sobre un repositorio heredado (firmware ESP32 con PlatformIO y un panel en Python). El arnés aguantó (bloqueó con motivo, el subagente no buscó otra vía y se detuvo al tercer rechazo) pero no dejaba trabajar. Lo corregido:

- **El rol lo dice el harness.** El hook del agente principal también se dispara dentro de los subagentes: toda llamada del Ingeniero inverso se juzgaba además como «orquestador» y sus escrituras en `doc/diseno/` se bloqueaban. `rol_efectivo()` toma el rol del campo `agent_type` de la carga del hook cuando es un rol de la política; el argumento de la orden queda como rol por defecto. «comun» no se puede reclamar y un agente sin rol no gana permisos. El registro guarda `agente` y `hook`.
- **`SubagentHandback`**, la herramienta con la que el subagente devuelve su resultado, es ahora «neutra». Sin ella ningún subagente podía entregar.
- **Registro con candado.** Con dos guardianes a la vez, en Windows se pisaban y se perdían líneas (17 de 137). `registrar()` escribe con candado (`msvcrt.locking` o `flock`) sobre `guardia.jsonl.lock`. Confirmado en Windows: 0 pérdidas en la sesión siguiente.
- **Órdenes de solo lectura y encadenadas.** Claude Code escribe casi todas las órdenes como `cd "<raíz>" && … > registro 2>&1; echo …; tail …`, y el guardián no autorizaba nunca una orden encadenada: 14 preguntas en un encargo. `trocear()` parte la orden por `&&`, `||`, `;` y `|` (con comillas y redirecciones) y `es_lectura()` decide trozo a trozo. Se autoriza si cada trozo está autorizado o es de solo lectura con todas sus rutas dentro del repositorio o del temporal; una redirección solo puede ir al temporal o a `/dev/null`. Variables, `$(…)`, bucles, `<`, `&` y paréntesis: se pregunta. Nueva opción `comandos.autorizar_lectura` y lista `comandos.lectura`. Las rutas `/c/…` de Git Bash se convierten en Windows.
- **Falsos bloqueos:** `.gitignore` contaba como la carpeta protegida `.git`, y `2>&1` contaba como escritura.
- **Instalador:** avisa si deja archivos del equipo de una versión anterior (el repositorio de la sesión tenía el guardián de la 1.4.0 con la política de la 1.8.1 y nadie lo sabía) y si falta el otro harness. `descubrir_herramientas.py` clasifica las entregas como «neutra» y avisa de claves sin efecto en `herramientas_extra`.
- **Pruebas:** `test_guardia.py` 37 (nuevas: rol del subagente, entrega del subagente, registro concurrente, órdenes de lectura y encadenadas); `test_campos_tareas` se omite si falta el ejemplo. `revisar_paquete.py` 24 comprobaciones.
- **Abierto:** quitar el hook por agente (ya redundante, duplica la latencia); validar ENTREGA en `SubagentHandback`; medir la latencia en Windows; probar con cmd y `py -3`.

## Fase 28 (1.8.3): menos interrupciones

Segunda sesión real: el usuario pidió quitar las preguntas innecesarias, sobre todo en órdenes irrelevantes. El registro de la sesión (665 llamadas, 58 preguntas) mostró tres causas: los validadores y las órdenes del perfil preguntaban porque `autorizar_perfil` venía en falso; `git init/add/commit` locales preguntaban siempre; y los agentes escribían órdenes con variables, bucles, heredocs y `sed -i`, que el guardián no puede analizar. Además, las escrituras permitidas por el guardián no dicen nada, así que Claude Code preguntaba por su cuenta.

- **`autorizar_perfil: true` por defecto.** Compilar, probar, estilo y los validadores de `tools/` no preguntan; encadenados con `&&` valen si cada trozo está autorizado o es de solo lectura.
- **Perfil `git-local`** (`git init`, `git add *`, `git commit *`) en los roles que ejecutan. `git push`, `git reset --hard`, `git clean` y `git config` siguen prohibidos; `--amend` pregunta siempre.
- **Canales directos sin confirmación** (`confirmar: false` en todos): el límite de rondas y el registro siguen.
- **`.claude/settings.json`:** `defaultMode: acceptEdits` y `allow` de `WebSearch` y `WebFetch`. El guardián sigue decidiendo antes: bloquea, pregunta o deja pasar; lo que él deja pasar ya no vuelve a preguntar Claude Code.
- **Regla «órdenes sencillas»** en `proceso-comun` (punto 6): sin variables, `$(…)`, bucles, heredocs ni redirecciones al repositorio; `Write`/`Edit` en vez de `sed -i`; `git commit -m`.
- **Pruebas:** `test_guardia.py` 38 (la base conservadora de las pruebas sigue probando cada control por separado; una prueba nueva usa la política tal como viene).

## Fase 29 (1.8.4): «todo sin preguntar salvo lo destructivo»

Decisión del usuario para su proyecto: autorizar todos los comandos salvo `git commit`, borrar cualquier cosa, subir firmware y desplegar programas.

- **`comandos.autorizar_todo`** (por defecto `false`). Con `true`, toda orden que no sea prohibida (red, `git push`, `sudo`, volcado del entorno) ni coincida con `siempre_preguntar_todo` se ejecuta sin preguntar, con variables, bucles y heredocs incluidos.
- **`siempre_preguntar_todo`** sustituye entonces a `siempre_preguntar`: commit, borrados (`rm`, `rmdir`, `del`, `Remove-Item`, `-delete`, `git rm|clean`, `clean`, `git reset|restore|checkout`, `drop table`), subida de firmware (`upload`, `esptool`, `avrdude`…), despliegues (`deploy`, `publish`, `release`, `lb update`, `apex import`…) y las autorizaciones del propio arnés (`autorizar_tareas`, `reabrir_circuito`, `decision_auto ratificar|vetar`, `version.py --write`).
- **Sigue bloqueado** lo prohibido, los secretos, las zonas protegidas y salir del repositorio; los roles sin ejecución no ejecutan.
- **Límite:** el análisis es por texto. No frena una orden ofuscada a propósito para esquivar los patrones; protege contra el descuido, no contra un agente hostil.
- **Pruebas:** `test_guardia.py` 39.

## Fase 30 (1.8.5): zonas de escritura rebajadas

El usuario consideró demasiado estrictas las zonas de escritura. El registro de la segunda sesión (991 llamadas, 41 bloqueos) mostró bloqueos reales de escritura del Orquestador en `doc/diseno/`, lecturas bloqueadas de la caché de herramientas (`Temp\claude`, `.platformio`) y falsos bloqueos por un `>` que no era una redirección.

- **Roles de documentación** (Orquestador, Analista, Ingeniero de diseño, Ingeniero inverso, Faseador, Documentador): escriben en `doc/**`. Cada uno sigue con su carpeta como regla del proceso, no del arnés.
- **Programadores**: escriben en todo el repositorio salvo las pruebas (Probador), `pruebas/**`, los documentos de análisis, arquitectura, diseño, pruebas y usuario, y lo protegido o secreto. Así pueden tocar `scripts/`, `tools/` (salvo los protegidos), `platformio.ini`, `Makefile`…
- **`lectura_fuera`**: carpetas de fuera del repositorio que se pueden **leer** (nunca escribir): caché de Claude Code, `~/.platformio`, `~/.m2`, `~/.gradle`, Arduino15. Los secretos siguen bloqueados por nombre.
- **`>`**: `->`, `=>`, `>=` y `<>` ya no cuentan como redirección a un archivo.
- **Se mantiene:** `.agentes/**`, `.claude/**`, `.github/**`, `.git`, `CLAUDE.md`, `tools/guardia.py` y compañía, los secretos y el cierre de las pruebas del TDD (huella). `tareas.archivos_fuera` sigue en `preguntar` por defecto.
- **Pruebas:** `test_guardia.py` 41.

## Fase 31 (1.8.6): contratos mínimos

En la segunda sesión real hubo 14 entregas y 3 encargos rechazados por el contrato (el registro recortaba el error a 6 campos y no guardaba el texto rechazado, así que no se veía qué escribieron los agentes). El usuario pidió dejar obligatorio solo lo realmente necesario y que el receptor interprete el resto.

- **ENCARGO:** solo `objetivo`; y `tarea` (`T-03`) en el modo *revisar pruebas*, porque el arnés registra la revisión por tarea. `tipo`, `de`, `para`, `modo`, `nivel`, `entradas`, `autorizado`, `entrega_esperada`, `canal`, `referencia` y `tarea` pasan a ser opcionales.
- **ENTREGA:** solo `estado` y `resultado`. `tipo`, `de`, `archivos`, `conversaciones_directas`, `necesito_del_usuario`, `siguiente`, `acta`, `referencia` y `objeciones` son opcionales. Si hay `objeciones`, siguen teniendo que ser utilizables (`tipo`, `prueba`, `motivo`, `propuesta`): son la base de la revisión previa del TDD.
- **Avisos en lugar de errores:** campo no previsto, `de` o `para` que no coinciden, `modo` o `nivel` fuera de lo previsto, `estado` distinto de los tres, listas que llegan como texto. Se aceptan y se registran (`aviso contrato` en el encargo; `avisos` en la entrega aceptada).
- **Registro del rechazo:** hasta 12 errores y el JSON rechazado (800 caracteres) en `objeto`, para ver qué escribió el agente.
- **Se mantiene:** que haya un bloque ```json (el último del mensaje), el límite de rondas y el corte de circuito, la comprobación del canal directo (canal, referencia y modo) y la identidad real del que llama, que sale de la herramienta y no del JSON.
- **Pruebas:** `test_guardia.py` 41.

## Fase 32 · Menos tokens (1.8.6)

- `model:` y `effort:` en cada subagente de Claude Code: Diseño, Cuestionador, Inverso y los cuatro Programadores en `opus` (esfuerzo alto en los tres primeros, medio en los programadores); Orquestador, Analista, Faseador y Probador en `sonnet`; Documentador en `haiku`.
- `contrato.instructions.md` (corto) sustituye a `orquestacion.instructions.md` en los imports de `CLAUDE.md`; la orquestación completa la lee solo el Orquestador.
- «Economía de contexto» en el contrato: buscar antes de leer, rangos de líneas, encargos y entregas de una línea.
- Cierre de fase, paso 8: resumen en `doc/ESTADO.md` y `/clear` entre fases, nunca dentro de una.
- `tools/medir_tokens.py`: gasto por agente y por modelo desde los registros de sesión.

## Fase 33 · Seguridad mínima, documentación y revisión (rama de casa, en la 2.0.0)

Origen: la primera aplicación Java del equipo salió sin login, con el home roto, sin las pautas de log y con dudas de seguridad. El arnés comprobaba el proceso, no el resultado. Decidido por el usuario el 2026-11-18: nivel L1 por defecto pero **siempre preguntado**, L2 y L3 elegibles, aplicaciones de entorno empresarial, firmware excluido, adaptado a Java, Python y Oracle.

- **`seguridad-minimos.instructions.md` (nuevo):** nivel ASVS 5.0 (L1 por defecto, L2 y L3 si el usuario lo elige; con L2 o L3 se consultan los requisitos de ese nivel en ASVS), cuestionario de doce áreas, suelo de L1 que no puede faltar y cómo se cumple en Spring Security, Python y Oracle (PL/SQL, APEX, ORDS).
- **Análisis:** cabecera «Nivel de seguridad» y sección «Seguridad» con una fila SEG-n por área. `check_analisis.py` exige las doce áreas, un requisito verificable y un origen confirmado por el usuario (no vale «defecto» ni «analista»), un «no aplica» solo si lo dice el usuario, y «no aplica (firmware)» como única excepción.
- **Trazabilidad:** los SEG-n se copian a «Requisitos» del documento de tareas y `check_tareas.py` ya exige una tarea por requisito.
- **Roles:** el Analista hace la tanda de seguridad entera y a la vez, con propuesta por área; el Orquestador se la lleva al usuario sin resumir; el Cuestionador la trata como objeción bloqueante si falta algo; el Ingeniero de diseño, el Faseador, el Probador y los programadores tienen su fila de lectura.
- **Cierre de fase:** prueba de humo (arranca y cada ruta responde, el home incluido), casos SEG-n y `tools/check_seguridad_codigo.py`. Sin humo en verde no se cierra la fase.
- **`tools/check_seguridad_codigo.py` (nuevo):** controladores Spring sin Spring Security (falta el login), credenciales escritas en el código, secretos en los logs, `NoOpPasswordEncoder`, `verify=False`, `shell=True`, `eval`, `System.out`, CSRF desactivado.
- **Ejemplos:** `analisis-empresarial-seguridad.md` (L2, doce áreas) y el análisis de firmware con «no aplica (firmware)».
- **Pruebas:** `revisar_paquete.py` 36 comprobaciones, incluidas L3 aceptado, seis rechazos de análisis y los patrones de ataque del código; `test_guardia.py` 41.
- **Ataques y abuso (a petición del usuario):** nueva área «Límites y abuso» (doce áreas en total) con los números de la limitación de invocaciones, de intentos de acceso, de tamaño y de paginación; sección «Ataques que se cubren» (A01 a A10 del Top 10:2025 más CSRF, SSRF, archivos y rutas, denegación de servicio y exposición de datos), cada uno con su defensa y su caso hostil; reglas de inyección, limitación y archivos por tecnología. `valores_hostiles.ataques_web()` (35 entradas de prueba inertes) y el Probador los ejecuta solo contra el entorno de pruebas.
- **`check_seguridad_codigo.py` ampliado:** SQL concatenado o con `Statement`, órdenes concatenadas, `os.system`, `pickle`, `yaml.load`, `EXECUTE IMMEDIATE` con concatenación, `&ITEM.` en consultas de APEX, CORS con `*`, `permitAll` global, depuración activa y peticiones sin `timeout`; avisa si no hay rastro de limitación de invocaciones. Probado también contra falsos positivos (consultas parametrizadas, `safe_load`, `subprocess` con lista).
- **Documentación en el código (2026-11-18, a petición del usuario):** `documentacion-codigo.instructions.md` exige cabecera de archivo, Javadoc, docstrings y PLDoc/`COMMENT ON` que digan qué hace y para qué sirve cada pieza, y comentarios dentro del código con el mismo criterio, en lenguaje humano. Sustituye al «comentario solo para el porqué» de Java, Python y Oracle. `tools/check_documentacion_codigo.py` la comprueba (errores por lo que falta, avisos por documentación corta, bloques largos sin comentario y números sueltos); el programador lo ejecuta antes de cerrar cada tarea y el Cuestionador lee una muestra.
- **Documentador con tres salidas:** documento **funcional** (`doc/funcional/`), de **diseño** (`doc/tecnica/`) y manual de **usuario** (`doc/usuario/`), todos en lenguaje humano (`documentacion-proyecto.instructions.md`). Lee el código documentado y devuelve al programador la pieza que no dice qué hace. `tools/check_documento.py` valida cabecera, secciones, marcas de trabajo sin hacer, frases largas y siglas sin explicar. Ejemplos: `funcional-pedidos.md` y `diseno-pedidos.md`. El paso 3 del cierre de fase los pone al día y el Cuestionador los verifica abriendo el código.
- **Cuestionador crítico y con solución:** no aplaude; cada objeción lleva una solución con su coste, lo que gana y lo que pierde; las que no la tienen se descartan y se anotan como «Descartadas por falta de solución»; intenta refutar la decisión antes de aceptarla. Las soluciones y su decisión quedan en el acta y en la memoria de decisiones. `tools/check_acta.py` valida el acta (solución por objeción, intentos de refutación, sin elogios) con `ejemplos/acta-cuestionamiento.md`.
- **Historial en formato chat:** el arnés anota cada encargo y cada entrega entre agentes en `.agentes/registro/conversaciones.jsonl` (secretos ocultos, textos recortados, desactivable con `conversaciones.activo` en la política). `tools/historial.py` lo convierte en `doc/revision/historial-<fecha>.md` y en una página HTML con burbujas, con los bloqueos, rechazos y cortes de circuito del arnés. Filtros `--desde` y `--rol`. Funciona igual en Claude Code y en Copilot porque ambos pasan por el guardia; **no verificado todavía en un Copilot real**.
- **Pruebas:** `revisar_paquete.py` 41 comprobaciones (acta válida y tres rechazos, código documentado y sin documentar, documentos de ejemplo y uno roto, historial); `test_guardia.py` 43; skills de chat regeneradas.
- **Programador Power Automate (2026-11-19, a petición del usuario):** nuevo agente para flujos **en la nube** con conectores premium en entorno aislado y sin MCP. Reutiliza el proceso común, el contrato, la seguridad mínima, el estándar de documentación, las tareas, las pruebas funcionales y el Cuestionador crítico; solo añade `power-automate.instructions.md` (ámbito de fallo obligatorio, nombres que dicen qué hace cada acción, variables de entorno y referencias de conexión, expresiones, límites y volumen, seguridad propia, versionado). Entrega siempre **dos modos**: la definición importable (A) y la receta de montaje a mano (B), porque el usuario nunca ha importado un flujo; la primera importación se prueba con él y su resultado se anota en la memoria de decisiones.
- **«Pruebas: manual: <casos>»:** nuevo valor del campo de la tarea (`check_tareas.py` y `tareas.instructions.md`) para lo que no se puede ejecutar desde el equipo: el Probador escribe el guion paso a paso, el usuario lo ejecuta en su entorno de pruebas y el Probador valora. Apartado nuevo en `pruebas-funcionales.instructions.md`.
- **`tools/check_flujo.py` (nuevo):** revisa la definición del flujo sin ejecutarla (solución, JSON suelto, carpeta o zip exportado): JSON válido, disparador y acciones, `runAfter` a acciones inexistentes, expresiones sin cerrar, credenciales y tokens escritos, `http://`, flujos de tres o más acciones sin rama de error; avisa de nombres por defecto, direcciones de un entorno, HTTP sin autenticación, bucles sin límite, secretos sin entradas seguras y falta de descripción. Ejemplo: `ejemplos/flujo-aviso-pedidos.json`.
- **Reutilización:** apartados «Power Automate» en `seguridad-minimos` y `documentacion-codigo`; el rol en `politica.json` (roles, canales `defecto`, `bloqueo`, `contrato`, `prueba`, `consulta-*`, edición por campos de las tareas), el guardia, los contratos, el gestor de tareas, el historial, el medidor de tokens, el orquestador y las fichas de Copilot y Claude Code. Se corrigió además un duplicado de «programador-oracle» en el orquestador y en `CLAUDE.md`.
- **Pruebas:** `revisar_paquete.py` 45 comprobaciones (flujo de ejemplo, cinco rechazos, aviso sin fallo, rol dado de alta); `test_guardia.py` 44.
- **Comité de decisión (2026-11-19, a petición del usuario):** antes del diseño o la programación, seis voces con sensibilidad declarada examinan el análisis (o el plan de un cambio relevante): **negativista**, **conservador**, **optimista de futuro**, **tecnólogo**, **operador** y **negocio**. Opción barata elegida por el usuario: cada voz trabaja sola, sin réplicas (seis llamadas cortas en paralelo) y un **presidente** sintetiza sin opinar y deja al usuario dos o tres opciones con las voces a favor y en contra; decide el usuario. Cada hallazgo lleva su solución, como en el Cuestionador crítico. No lo sustituye: el comité examina qué conviene hacer; el Cuestionador, si el plan, el diseño y el cierre están bien hechos.
- **Agentes y arnés:** dos agentes reutilizables, `comite-voz` (un modo por voz: `voz negativista`, `voz conservador`, `voz optimista`, `voz tecnologo`, `voz operador`, `voz negocio`) y `comite-presidente` (`sintetizar`), con fichas de Copilot y Claude Code; solo escriben en `doc/comite/`. Dados de alta en `politica.json`, contratos, historial y medidor de tokens; el orquestador los llama y el paso «1 bis» de la orquestación lo sitúa tras el análisis y antes de la arquitectura. `comite-decision.instructions.md` fija las voces, los formatos y las reglas.
- **`tools/check_comite.py` (nuevo):** valida una voz (cabecera, secciones, hallazgo sin solución, propuesta sin coste, veredicto, elogios) y el acta (las seis voces, opciones con «A favor» y «En contra», «Decide: el usuario», y con `--voces` que el veredicto de cada voz coincida con su archivo). Ejemplo completo en `ejemplos/comite-pedidos/`.
- **Comité endurecido tras rebatirlo (2026-11-19):** el usuario contrastó el diseño con una crítica externa y aceptó los cambios. Cada voz tiene una **lente de evidencia** (qué lee primero) y una sección obligatoria «Supuestos del análisis que cuestiono», más «Lo que funciona y conviene conservar» (con evidencia, no elogio). **Riesgos sin solución** en lista aparte (excepción solo del comité; el Cuestionador mantiene «un problema sin solución no es válido»): llegan siempre al usuario como decisión de aceptar o replantear, y las soluciones genéricas («añadir un log») dan aviso. La propuesta principal la marca cada voz. El acta cita todo con `voz:P-1`, lleva una tabla de **condiciones y vetos con cita literal**, «contradicciones fácticas», una **opción mínima obligatoria**, tipo de cambio (ampliación o reapertura, una sola ronda con el Analista) y la frase fija de que es un generador de ángulos y no un tribunal. `check_comite.py` verifica citas, citas literales, riesgos perdidos y coherencia acta-voces; `tools/check_umbral_comite.py` decide si se convoca (integraciones, datos personales, más de ocho RF, L2 o L3, arquitectura abierta; `--forzar` del usuario). Pendiente declarado: probarlo con agentes reales sobre un análisis real, dos veces, antes de añadir más reglas.
- **Pruebas (comité endurecido):** `revisar_paquete.py` 51 comprobaciones (16 mutaciones del comité, cada una rechazada por su motivo; aviso de soluciones genéricas; discrepancia acta-voz; umbral); `test_guardia.py` 45.
- **Versión:** la rama de casa se llamó 1.9.0-home para mezclarla después con la del trabajo; la mezcla, con todo lo posterior, es la 2.0.0 (fases 36 a 38).

## Fase 34 · Analista funcional ampliado (rama del trabajo, 1.8.7)

Se incorporan al Analista funcional las prácticas del skill `senior-requirements-analyst` que no solapan con otros roles. Paquete generado: 1.8.7.

- **Tamaño XS/S/M/L** en la cabecera, por número de RF (1-3, 4-10, 11-25, más de 25). Manda qué secciones son obligatorias: XS mínimo; S, las 13 de siempre; M y L añaden «AS-IS y TO-BE», «UAT» y «Riesgos y dependencias», y «Trazabilidad» con más de 10 RF.
- **Elicitación:** tandas de tres preguntas (antes cinco), por prioridad, cada una con respuesta propuesta por defecto y ejemplo de RF y criterio ante ambigüedad. Declaración de **suficiencia** antes de entregar.
- **`check_analisis.py`:** valida tamaño, secciones por tamaño, UAT por RF (M y L), trazabilidad completa (más de 10 RF) y «RF asociados» de las reglas. Sin «Tamaño» se trata como S con aviso: los análisis anteriores siguen válidos.
- **Fuera del analista:** ADR y arquitectura (Ingeniero de diseño), fases y tareas (Faseador), horas, Jira, BRD/resumen ejecutivo y exportaciones PDF/HTML/Word, PNG de Mermaid y comandos `/status`, `/finalize`.
- **Enlaces:** el Probador deriva casos de los UAT y su «Resultado en fallo»; el Faseador cita `UAT-n` en la verificación.
- **Pruebas:** `revisar_paquete.py` suma tres comprobaciones (M sin UAT falla, M completo pasa, XS mínimo pasa).

- **Corrección 1.8.7: aviso `||` en PowerShell.** Los hooks `windows` (`.github/agents/*.agent.md` y `.github/hooks/guardia.json`) llevaban `|| exit 2`, que Windows PowerShell 5.1 no entiende («El token '||' no es un separador de instrucciones válido»). Se quita: `guardia.py` ya devuelve 2 en todo bloqueo y en cualquier error interno, así que el cierre en fallo se mantiene. Solo cambia el caso de que Python ni siquiera arranque (el hook falla sin bloquear). Las entradas `command` y `bash` de Claude Code y Linux no cambian.

- **Corrección 1.8.7: estados de tarea.** Un programador intentó `en curso → hecha` (rechazado por el arnés). `tareas.instructions.md` lleva ahora el ciclo en siete pasos con las órdenes exactas y los nombres de estado, y las cuatro fichas de programador lo citan. `gestor_tareas.py` acepta alias (`por_verificar`, `en_curso`, `hecho`…) y el rechazo dice el paso siguiente.

- **Corrección (sin empaquetar): UTF-8 en el guardián.** En Windows `guardia.py` leía el JSON del hook con la página de códigos de la consola (cp1252) y «Cuestionador técnico» llegaba como «tÃ©cnico», que `slug` dejaba en `cuestionador-tacnico` (y «Ingeniero de diseño» en `ingeniero-de-diseao`), con avisos «`de` dice … pero entrega …». Ahora fuerza UTF-8 en stdin, stdout y stderr. Nueva prueba `test_utf8_en_windows` (falla sin la corrección). `medir_tokens.py` respeta `CLAUDE_CONFIG_DIR` y sugiere carpetas parecidas si no encuentra registros.

## Fase 35 · Estilo corporativo Cencora e interfaz (rama del trabajo)

El usuario aporta `cencora-theme.css`, `cencora-bootstrap.css` (Bootstrap 5.3) y la guía de estilo.

- **Activos:** `estilo/` del paquete, instalado en `.agentes/estilo/` (zona protegida: los agentes no lo editan).
- **Regla:** `interfaz-cencora.instructions.md` (resumen de la guía, instalación del tema por stack, formato de la especificación de interfaz y de la revisión). APEX queda fuera por defecto: manda el tema AH-APEX del estándar de Alliance.
- **Validador `tools/check_estilo.py`** (autorizado por el perfil `herramientas`, por llamarse `check_*`): colores fuera de tokens (hex, rgb, hsl, nombres), fuentes distintas de Arial o remotas, esquinas de más de 12 px, página sin tema o con el tema antes de Bootstrap, tema modificado; avisos por varios botones primarios, emojis, animaciones, `outline: none`, `alt`, `lang` y `viewport`. Con `--instalar DESTINO [--bootstrap]` copia el CSS original sin pasar por el modelo.
- **Rol nuevo (13º): Diseñador de interfaz** (`disenador-interfaz`, sonnet): modos *especificar*, *revisar* y *responder*; escribe solo en `doc/interfaz/`; se llama solo si hay pantallas web. Entra entre la arquitectura y el Faseador, y en el cierre de fase.
- **Integración:** programadores Java y Python (regla y validador antes de «hecha»), Faseador (pantallas `PT-n` en las tareas e instalación del tema), Probador (casos manuales de teclado, foco y 640 px), Orquestador (paso 2 bis y revisión en el cierre).
- **Límite:** la revisión es estática; sin navegador no se ve contraste real ni aspecto a 640 px.

## Fase 36 · Mezcla de las dos ramas (2.0.0)

Rama de casa (1.9.0-home: seguridad mínima, documentación, Documentador, Cuestionador crítico, historial) y rama del trabajo (1.8.7 + interfaz: Analista con tamaño y UAT, Diseñador de interfaz, estilo Cencora, correcciones). Base común: 1.8.6; fusión de tres vías, con estas decisiones:

- **Análisis:** el tamaño XS/S/M/L convive con el nivel de seguridad: la seguridad se pregunta siempre, también en XS (salvo firmware). La tanda de seguridad va entera y a la vez, aunque las demás preguntas sean de tres en tres.
- **Orquestación:** cierre de fase con prueba de humo y casos SEG-n (casa) y revisión de interfaz (trabajo); filas de Documentador (tres salidas) y de Diseñador de interfaz.
- **Tareas:** los SEG-n y los RF son requisitos de la misma manera; el UAT se cita en la verificación.
- **Herramientas:** `check_estilo.py`, `aplicar_politica.py` y las cinco de casa (`check_acta`, `check_documento`, `check_documentacion_codigo`, `check_seguridad_codigo`, `historial`) en el instalador.

## Fase 37 · Programador frontend (2.0.0)

El usuario pide un agente de frontend HTML con estándares, legibilidad, usabilidad y, sobre todo, seguridad.

- **Rol nuevo (14º): Programador frontend** (`programador-frontend`, opus con esfuerzo medio, como los demás programadores): implementa las pantallas de `doc/interfaz/` con el estilo Cencora. No toca pruebas (también las de JavaScript: `*.test.*`, `*.spec.*`, `e2e/**`, `__tests__/**`), `doc/interfaz/` ni el tema. Los programadores de servidor dan los datos y ya no tocan pantallas.
- **`frontend.instructions.md`:** HTML semántico, CSS y JS legibles, accesibilidad, usabilidad (estados, errores que ayudan, confirmación de lo destructivo), rendimiento, pruebas y dependencias.
- **`frontend-seguridad.instructions.md`:** nueve bloques con reglas y razones (OWASP ASVS 5.0, Top 10 y Cheat Sheets): XSS y DOM XSS, CSP y SRI sin `'unsafe-*'`, contenido mixto, tokens y cookies (nada en `localStorage`), CSRF y peticiones, enlaces, redirecciones abiertas, `postMessage`, clickjacking e iframes, formularios y contraseñas, subida de archivos, secretos, aleatorios, registros, dependencias y cabeceras que debe poner el servidor.
- **`tools/check_frontend.py`:** errores por `eval`, `innerHTML` con datos, `javascript:`, plantillas sin escapar, `dangerouslySetInnerHTML`, `v-html`, scripts y manejadores en línea, CSP con `'unsafe-*'`, recursos externos sin SRI, `http://`, `target="_blank"` sin `noopener`, contraseña en GET, tokens en `localStorage`, secretos escritos, `postMessage` con `*` o sin origen, `Math.random` para secretos, secretos en consola y `debugger`; avisos de accesibilidad, CSRF no visible, iframes, `alert`, `console.log`, `var`, `==` y marcas de trabajo. Una excepción se escribe `frontend-ok REGLA: motivo`, sale como aviso y se presenta al usuario; `--sin-excepciones` la ignora.
- **Política:** perfil de órdenes `frontend` (`npm test`, `npm run lint|build|check`, `npx --no-install eslint|stylelint|prettier --check|tsc --noEmit|vitest|jest|playwright`, los dos validadores) y nuevas órdenes que **siempre preguntan** (`npm install|ci|update|publish|exec`, `npx` sin `--no-install`, `yarn`, `pnpm`, `bun`): cadena de suministro. `tools/aplicar_politica.py` (antes `aplicar_politica_interfaz.py`) lleva todo esto a la política del proyecto, sin tocar el resto.
- **Pruebas:** `test_guardia.py` suma `test_programador_frontend`; `revisar_paquete.py`, una comprobación de `check_frontend.py` (mal, bien, excepción y `--sin-excepciones`).
- **Límite:** la revisión es estática; los flujos de datos de la URL al DOM, el uso real de cookies y terceros los revisa el Cuestionador, y el aspecto, el contraste y el lector de pantalla, una persona.

## Fase 38 · Versión 2.0.0

Salto de versión mayor por decisión del usuario (2026-11-19): reúne las ramas de casa (seguridad, documentación, Documentador, Cuestionador crítico, historial) y del trabajo (Analista con tamaño y UAT, estilo Cencora y Diseñador de interfaz, correcciones de estados, `||` en PowerShell y UTF-8) y añade el Programador frontend. La 1.9.0 no llegó a empaquetarse.

- **Actualizar desde la 1.8.x:** extraer, `py -3 tools\instalar_agentes.py "<proyecto>" --claude --vscode --python "<tu orden>" --forzar` y después `py -3 tools\aplicar_politica.py "<proyecto>"` (añade a tu política los roles, el perfil `frontend` y las órdenes que preguntan, sin tocar el resto).
- **Cambios que rompen:** 14 roles (antes 12); el análisis exige nivel de seguridad y sección «Seguridad» (los anteriores sin ella no validan); los programadores de Java y Python ya no hacen pantallas; `npm install`, `npx` sin `--no-install`, `yarn`, `pnpm` y `bun` preguntan siempre.

## Fase 39 · Versión 2.1.0 (Power Automate y comité de decisión)

Se incorpora a la 2.0.0 el parche de casa «Power Automate y comité» (base 1.9.0-home), por fusión de tres vías.

- **Entra:** Programador Power Automate (`power-automate.instructions.md`, `check_flujo.py`), comité de decisión (`comite-voz` con seis voces y `comite-presidente`; `check_comite.py`, `check_umbral_comite.py`, ejemplo en `ejemplos/comite-pedidos/`), valor de tarea «Pruebas: manual» y apartados Power Automate en seguridad y documentación.
- **Decisiones de la mezcla:** los conjuntos de programadores, contratos, nombres del historial y roles del medidor de tokens llevan la unión de ambas ramas (frontend y Power Automate); el orquestador llama a los 16 subagentes; se quitó el `programador-oracle` repetido de las listas del orquestador.
- **Corrección:** `programador-frontend` no estaba en los canales (`defecto`, `bloqueo`, `contrato`, `prueba`, `consulta-*`) ni en la edición por campos de `doc/tareas/**`; ahora sí.
- **Actualizar desde la 2.0.0:** instalar con `--forzar` y ejecutar `py -3 tools\aplicar_politica.py "<proyecto>"`, que ahora añade también los roles nuevos, sus canales y la edición de tareas.
- **Roles:** 17 (antes 14 con el orquestador contado aparte).

## Fase 40 · Modo ligero (2.2.0)

Decidido por el usuario el 2026-11-21. El modo ligero de la rama de casa (2026-11-21) no llegó a empaquetarse ni a subirse; se rehace sobre la 2.1.0 con la especificación del historial y dos precisiones del usuario: **un agente y ayudantes solo si se invocan**, y **solo Java, Python, Power Automate y HTML + JSON, con sus reglas básicas**.

- **Rol nuevo (18º): Programador ligero** (`programador-ligero`, sonnet con esfuerzo medio). Es la **sesión principal** (`"sesion_principal": true` en la política): no lo llama el Orquestador. Escribe código, pruebas y la ficha; no toca análisis, arquitectura, diseño, tareas, manual ni comité. Solo llama a `probador-funcional` (modo *poc*: cinco pruebas adversarias como mucho) y a `cuestionador-tecnico` (una ronda, cinco objeciones como mucho, cada una con solución). Sin comité.
- **`poc.instructions.md`:** qué se mantiene (guardián, mínimos de seguridad como prohibiciones, documentación y cabecera con la marca `PoC:`, comprobadores) y qué se quita; plantilla de ficha; reglas básicas por tecnología; HTML con JSON embebido apoyado en `check_frontend.py` (datos en `<script type="application/json">`, lógica en un `.js`, `textContent`, `</` escapado); promoción al equipo completo.
- **`tools/check_poc.py`:** errores por campo que falta, fecha inválida, tecnología fuera de las cuatro, datos que no son ficticios, anonimizados o de prueba, seguridad fuera de L1–L3, ficha cerrada sin decisión y bloque JSON roto en un HTML; avisos por caducidad, más de 15 archivos o 1500 líneas, archivo que falta, sin marca PoC y lo que parece un dato real (correo no ficticio, DNI o NIE con letra válida, IBAN).
- **Instalación:** `--claude --ligero` instala `claude-code/CLAUDE-ligero.md` como `CLAUDE.md` y `claude-code/settings-ligero.json` como `.claude/settings.json` (`"agent": "programador-ligero"`). Reinstalar sin `--ligero` y con `--forzar` vuelve al Orquestador. `aplicar_politica.py` añade el rol a la política de un proyecto existente sin que lo llame el Orquestador.
- **Decisión técnica:** las llamadas a los ayudantes siguen llevando el contrato mínimo (`objetivo`): así no se toca el guardián y la conversación queda en el historial.
- **Pruebas:** `test_guardia.py` suma `test_programador_ligero` (48 pruebas); `revisar_paquete.py`, cuatro comprobaciones (61 en total): ficha y visor de ejemplo, rechazos y avisos de `check_poc.py`, rol y fichas, e instalación en los dos sentidos.
- **Sin probar:** con un agente real en Claude Code y en Copilot.

## Fase 41 · Programador Oracle en APEX 26.1 con APEXlang (2.3.0)

Decidido por el usuario el 2026-11-21: el Programador Oracle trabaja con **APEX 26.1**, la versión preparada para que los agentes de IA generen y modifiquen aplicaciones. Sustituye a «APEX 24 sin APEXlang ni utilidades de la 26.x» (fase de la 1.5.1).

- **`oracle-apex.instructions.md`, reescrito:** la aplicación vive en `apex/<alias>/` como APEXlang (`.apx`), exportada con `apex export -exptype APEXLANG -force` y con el diff revisado (el `-force` quita archivos huérfanos); **el agente edita los `.apx`**, sin tocar `.apex/apexlang.json` ni los identificadores generados; `apex validate` es la puerta mínima de cada cambio; `apex import` (o `-files` para un cambio pequeño) **es desplegar** y pregunta siempre, solo contra desarrollo; el cambio de versión de APEX va en un commit propio. Si la instancia es anterior a 26.1, se dice y se vuelve a la exportación SQL sin editar a mano. `applyTo` suma `**/*.apx`.
- **Funciones de IA de la 26.1** (agentes de IA y sus herramientas, informes en lenguaje natural): solo con decisión escrita en la arquitectura y un SEG-n (servicio, datos que salen y quién las usa); cada herramienta comprueba la autorización en el paquete. En `oracle-apex` y `seguridad-minimos`.
- **Sigue sin MCP**, también para APEXlang: SQLcl por línea de órdenes o SQL Developer para VS Code. Las *skills* oficiales de APEXlang (orden `skills` de SQLcl) solo si el usuario lo decide, porque escriben fuera del repositorio.
- **Ficha y premisas:** `programador-oracle.agent.md` (tabla, puertas con `apex validate` y diff de los `.apx`, órdenes que preguntan) y `oracle.instructions.md` (entorno, herramientas y registro).
- **Política:** sin cambio de reglas; solo el comentario `_oracle`. `apex import|export` ya preguntaban; `apex validate` pregunta como cualquier orden de SQLcl fuera del perfil (candidata a autorizarse si con datos reales molesta).
- **Pruebas:** `test_guardia.py` suma en `test_programador_oracle` escribir un `.apx` (permitido), `apex validate` (pregunta) y `apex import` (pregunta).
- **Fuentes:** documentación oficial de Oracle APEX 26.1 (*Working with APEXlang*, *Using SQLcl with APEXlang*) y de SQLcl 26.1 (*APEXlang Support in SQLcl*), consultadas el 2026-11-21.
- **Sin probar:** con una instancia APEX 26.1 real y con un agente real.

## Fase 42 · Correcciones de la sesión real del panel APEX (2.3.1)

Primera sesión real con el equipo completo y subagentes en segundo plano (proyecto de prueba «panel de ventas APEX», 1.447 líneas de registro del guardián y 75 de conversaciones). Hallazgos y correcciones:

- **H13 · El aviso de arranque se validaba como entrega.** Con subagentes en segundo plano, el PostToolUse de la delegación recibe `status: async_launched` y el encargo repetido; el arnés cogía el JSON del encargo, decía «falta estado y resultado» y contaba un rechazo: 17 rechazos falsos y circuitos cortados a agentes que entregaban bien. Ahora el aviso se registra como «lanzada» y no cuenta. La respuesta de una delegación se lee sin el `prompt` repetido.
- **H2 cerrado · La ENTREGA se valida en `SubagentHandback`.** Antes solo se validaba en el PostToolUse, que en segundo plano nunca trae la entrega: ninguna entrega real de un subagente en segundo plano se comprobaba ni quedaba en el historial. Ahora se valida al devolverla; si no cumple, se le rechaza al propio subagente con el error exacto (sin pasar por el Orquestador). Al tercer fallo se le deja salir y queda el circuito cortado. La entrega se empareja con el encargo pendiente más reciente de ese agente (con su modo si lo dice), para apuntar quién lo encargó y con qué referencia. `contratos.handback`: «bloquear» (defecto), «avisar» o «no». **Sin verificar en Claude Code:** que `SubagentHandback` lleve el texto de la entrega; si llega vacío, no se bloquea nada y se registra «entrega sin texto que comprobar».
- **H14 · El corte de circuito nunca bloqueaba en Claude Code.** El PostToolUse apuntaba los rechazos con el rol de la orden del hook («comun») y el PreToolUse los buscaba con el rol real («orquestador»). Las pruebas pasaban porque llamaban al post con «orquestador». Ahora el post también toma el rol de `agent_type`; prueba nueva con «comun».
- **H11 cerrado · Tres guardianes por llamada.** Los subagentes pasaban por el hook global, el del Orquestador (sus hooks de ficha también corren dentro de los subagentes) y el suyo: 1.305 de 1.447 líneas. Se quitan los hooks de `claude-code/.claude/agents/*.md`; queda el global, que ya juzgaba con el rol real en las 435 llamadas de subagentes de la sesión. Los rechazos se cuentan una vez por llamada (`tool_use_id`, guardado como «uso»).
- **H15 · Actas recortadas.** `conversaciones.jsonl` recortaba a 8.000 caracteres y el Cuestionador (solo lectura) no puede guardar su acta: la ronda 1 se perdió y se reconstruyó sin gravedades. Ahora el acta de una entrega se guarda entera en `.agentes/registro/actas/` (y su ruta va en el registro) y las entregas se recortan a 40.000 (`conversaciones.max_caracteres_entrega`).
- **H16 · Bloqueos sin la orden.** Lo bloqueado se registraba con «objetivo» vacío. Ahora guarda la orden, las rutas o el agente (recortado y sin secretos).
- **H17 · Falsos bloqueos por texto.** «git push» dentro de un mensaje de commit o del `--texto` de `gestor_tareas.py` bloqueaba. Las prohibidas se juzgan ahora sin el texto entre comillas que lleva espacios, salvo que la orden pase texto a un intérprete (`bash -c`, `python -c`, `cmd /c`, `git -c`, `xargs`, `alias`…), que se juzga entera. `git "push"` sigue bloqueado.
- **H18 · `git config` de consulta.** `git config --get`, `--get-all`, `--get-regexp` y `--list` dejan de estar prohibidas y son de solo lectura (sin `--file`). Escribir la configuración sigue prohibido.
- **H19 · Rutas absolutas de herramientas.** `python "<repo>/tools/check_comite.py" …` preguntaba y `python tools/check_comite.py …` no. Una ruta absoluta dentro del repositorio se compara ahora como relativa.
- **Pruebas:** `test_guardia.py` pasa de 48 a 55 (lanzamiento en segundo plano, eco del encargo, circuito con el hook global, handback que valida y corta, acta entera, órdenes de la sesión real y ruta absoluta). `revisar_paquete.py`: 57 de 57.
- **Fichas:** también sale el hook de `programador-ligero.md` (2.2.0); `settings-ligero.json` ya lleva el global.
- **Actualizar un proyecto:** instalar con `--forzar` (fichas de agente sin hook y guardián nuevo) y llevar a su `.agentes/politica.json` el patrón nuevo de `git config` en `comandos_prohibidos`.
- **Queda para el usuario o para decidir:** que el arnés haga cumplir «Ejecuta: usuario» en una ficha (hoy no existe ese campo en la plantilla de tareas); si `git commit` debe preguntar con el perfil por defecto (hoy solo pregunta con `autorizar_todo`); que los agentes sin Bash no reciban la orden de ejecutar `check_*.py` (lo hace el Orquestador).

## Fase 43 · APEX: skills oficiales, validación en Windows y estilo de la empresa (2.4.0)

Decidido por el usuario el 2026-11-22: se queda en **26.1** y se actualizará más adelante; las skills de Oracle se **copian en el paquete**; APEX lleva **el estilo de la empresa (o el que pase el usuario) igual que Bootstrap**.

- **Skills oficiales:** `skills/oracle-apex/apex/`, copia sin cambios de `github.com/oracle/skills` (commit `a1b5740`, 2026-11-18, licencia UPL incluida): router, compile, deploy e inventario y ejemplos de 26.1 y 26.2 (unos 24 MB). `instalar_agentes.py --oracle` las copia a `.claude/skills/apex/`, que leen Claude Code y Copilot; no va con `--ligero`. Origen y actualización en `skills/oracle-apex/LEEME.md`.
- **Regla de uso** (`oracle-apex`): antes de escribir un `.apx` se lee el inventario de la versión; lo que no está en él no se escribe. Si no se sabe la versión, 26.1 (el router de Oracle propone 26.2: aquí no).
- **`tools/apex_validar.py`:** sustituye en Windows al `validate-apex-app.sh` de Oracle (bash). SQLcl con `/nolog`, sin conexión; solo vale la salida «Validation successful». Autorizado en el perfil `oracle` de la política; importar sigue preguntando.
- **`estilo/cencora-apex.css`:** capa sobre Universal Theme con Vita que pasa las variables `--ut-*` (paleta, Arial, regiones, esquinas, foco) a los tokens `--cen-*` y pone la cabecera violeta. Se instala con `check_estilo.py --instalar … --apex` como archivo estático y se carga en `application.apx` (`css { fileUrls: #APP_FILES#css/cencora-apex.css }`). `check_estilo.py` revisa `application.apx` y no deja tocar la copia. Sin colores en Theme Roller ni CSS en línea. Sustituye a la regla anterior («APEX usa AH-APEX y no estos CSS»); un estilo de empresa que pase el usuario se incorpora del mismo modo y, mientras, manda el que declare el `CLAUDE.md` del proyecto.
- **Fichas:** Programador Oracle (skills, validación y estilo) y Diseñador de interfaz (estilo «cencora-apex»).
- **Pruebas:** `test_guardia.py` comprueba que `apex_validar.py` se permite con el perfil y que `apex import` pregunta; `revisar_paquete.py` suma una comprobación: estilo APEX, validador con un SQLcl simulado (vale, falla y falta la carpeta) y skills presentes.
- **Sin probar:** con una instancia APEX 26.1 y SQLcl reales. Las variables `--ut-*` salen de la documentación de Universal Theme y de las skills de Oracle; la clase `.t-Header`, de la aplicación de referencia: se verifican al aplicar el estilo por primera vez.

## Fase 44 · APEX en el modo ligero (2.5.0)

Decidido por el usuario el 2026-11-22: las pruebas de concepto también pueden ser de **APEX**.

- **Alcance:** APEX 26.1 con APEXlang, con el SQL y el PL/SQL de la propia aplicación. Oracle sin APEX (paquetes de negocio, ORDS, migraciones) y firmware siguen pidiendo el equipo completo.
- **`poc.instructions.md`, sección «APEX en una PoC»:** la aplicación en `apex/<alias>/` con un alias que diga PoC; tablas y datos ficticios en `db/poc/`; inventario de APEXlang 26.1 antes de escribir cada componente; `apex_validar.py` tras cada cambio; `apex import` pregunta y solo contra desarrollo o un espacio personal; sin 26.1 no hay PoC de APEX. Se relaja una cosa: un proceso o validación corta puede vivir en la página (al promover, pasa a paquetes). La seguridad no se rebaja: variables de enlace, nada de `&ITEM.` en SQL, escape, estado de sesión, sin páginas públicas ni credenciales.
- **`check_poc.py`:** admite «APEX» como tecnología y no exige la marca PoC en los `.apx` (la marca es el alias de la aplicación).
- **Instalación:** `--ligero --oracle` ya se admite y copia las skills de Oracle. **Política:** el rol `programador-ligero` suma el perfil de órdenes `oracle` (`apex_validar.py` sin preguntar). `aplicar_politica.py` añade ese perfil a un rol ligero ya instalado.
- **Pruebas:** `test_guardia.py`: el agente ligero valida APEX sin preguntar e `apex import` pregunta (55 pruebas). `revisar_paquete.py`: ficha de APEX aceptada, Arduino rechazado y skills instaladas con `--ligero --oracle` (62 comprobaciones).
- **Sin probar:** con una instancia APEX 26.1 real y un agente real.

## Fase 45 · Modos con barra: `/orquestador` y `/poc` (2.6.0)

Decidido por el usuario el 2026-11-22: nombres que no se confundan, que todo se invoque con la barra (`/orquestador` para el equipo completo y `/poc` para las pruebas de concepto), los dos modos instalados a la vez y que la PoC pueda hacer lo mismo que el equipo completo sin tanto protocolo.

- **Nombres:** el rol `programador-ligero` pasa a ser `poc` (agente **PoC**, firma `**[PoC]**`); `modo-ligero.instructions.md` pasa a `poc.instructions.md`. Los alias antiguos («programador ligero», «modo ligero») apuntan a `poc`.
- **Claude Code:** `.claude/commands/orquestador.md` y `poc.md`. Cada uno ejecuta antes `tools/modo.py <modo>` (sintaxis `!` del comando; si falla, la barra no sigue) y da al hilo principal su papel y lo que debe leer. Salen `.claude/agents/orquestador.md` y `programador-ligero.md` (no son subagentes), `CLAUDE-ligero.md` y `settings-ligero.json`. `.claude/settings.json` ya no fija `agent` y su hook global es `guardia.py sesion`.
- **Guardián:** con el hook `sesion` y sin `agent_type` (hilo principal), el rol sale de `.agentes/modo.json`, que el primer hook liga al `session_id`; otra sesión no lo hereda. Sin modo, solo lectura y herramientas neutras, con un bloqueo que dice «escribe /orquestador o /poc». La orden de `modo.py` (sola, sin encadenar) se permite. Los subagentes siguen con su rol. El hilo principal se juzga ahora con el rol de su modo (antes, con «comun»). Si la política del proyecto aún tiene `programador-ligero`, el modo PoC usa ese rol.
- **Copilot:** `.github/prompts/orquestador.prompt.md` y `poc.prompt.md` abren el agente correspondiente; el hook global sigue en «comun».
- **PoC con todas las tecnologías:** `check_poc.py` admite Frontend, Oracle, PL/SQL, ORDS y Arduino; el rol `poc` suma el perfil `arduino`. `poc.instructions.md` añade las filas de cada tecnología y los apartados «Oracle y ORDS en una PoC» y «Arduino / ESP32 en una PoC». Ejecutar contra la base, publicar en ORDS, importar APEX y subir firmware siguen preguntando.
- **Instalador:** siempre los dos modos; copia `tools/modo.py`, `.claude/commands/` y `.github/prompts/`; `--ligero` se acepta y avisa de que ya no hace falta; con `--forzar` aparta con `.antes` los archivos de la 2.5.x. `aplicar_politica.py` renombra `programador-ligero` → `poc` conservando lo del usuario y protege `tools/modo.py` y `.github/prompts/**`.
- **Cierre de fase:** la línea fija pasa a «Ejecuta `/clear` y después `/orquestador`…».
- **Pruebas:** `test_guardia.py` pasa de 55 a 60 (sin modo solo lee, orden de modo, PoC ligada a su sesión, Orquestador sin implementar, cambio de modo y subagente). `revisar_paquete.py`: los modos tienen comando y prompt y no subagente; la PoC acepta Oracle, ORDS, Arduino y frontend y rechaza una tecnología desconocida; la instalación deja los dos modos y retira lo de la 2.5.x (62 comprobaciones).
- **Sin probar:** con Claude Code real: que el `!` del comando no pase por el hook (si pasa, la orden de modo está permitida igualmente) y que `/clear` cambie el `session_id` (si no lo cambia, el modo sigue tras `/clear`). En Copilot, el campo `agent:` de los prompts.


## Fase 46 · Autenticación, autorización mínima y aislamiento de datos en la empresa (2.7.0)

Decidido por el usuario el 2026-11-22: en la empresa se autentica con SSO a través de SAP API Management, normalmente con Entra ID; la autorización sigue el mínimo privilegio; y los datos se aíslan por cliente y sección según tablas internas de permisos (un usuario puede tener varios clientes, o solo algunas secciones de algunos clientes). La guía interna de APIM, cuando el usuario la aporte, manda sobre esta instrucción.

- **Instrucción nueva `acceso-empresa.instructions.md`:** cadena Entra ID → APIM → servicio (token validado en APIM como primera política y otra vez en el servicio, identidad propagada, acceso directo cerrado, identidad por `oid`/`tid`), mínimo privilegio por acción y por capa, modelo de ámbitos (cliente, sección) resuelto en el servidor desde las tablas de permisos y filtrado en la capa de datos (VPD en Oracle, filtro global o ámbito obligatorio en Java y Python), respuestas 404/403/vacío, cuestionario, qué escribe la arquitectura y trece casos hostiles.
- **`seguridad-minimos.instructions.md`:** área «Aislamiento de datos» en el cuestionario, mínimos de mínimo privilegio y aislamiento, ataque «Fuga entre clientes» y referencias por tecnología. **`analisis.instructions.md`:** 13 áreas y matriz de permisos. **`arquitectura`**, **`pruebas-funcionales`** y **`poc`** (prohibición de mezclar clientes) la citan. Los agentes que la necesitan la tienen en su tabla.
- **`check_analisis.py`:** exige el área «Aislamiento» (un «no aplica» solo si lo dice el usuario). El ejemplo empresarial suma SEG-13.
- **`check_seguridad_codigo.py`:** error con token JWT sin comprobar la firma y con `EXEMPT ACCESS POLICY`; aviso con cliente, sección o tenant tomados de la petición, cabeceras de identidad inventadas y `GRANT ... TO PUBLIC`.
- **Limpieza:** salen de Git los archivos que la 2.6.0 retiró y seguían en el repositorio (`programador-ligero`, `.claude/agents/orquestador.md`, `CLAUDE-ligero.md`, `settings-ligero.json`, `modo-ligero.instructions.md`); con ellos `revisar_paquete.py` fallaba en dos comprobaciones.
- **Solo bajo petición** (decidido por el usuario el mismo día): nada de esto se activa por defecto. Se activa cuando el usuario lo pide y queda en la cabecera del análisis (`- **Acceso de empresa:** sí`) o en la ficha de la PoC. Sin esa línea, `check_analisis.py` no pide la 13.ª área, los agentes no leen la instrucción (no tiene `applyTo`, así que Copilot tampoco la carga sola) y `check_seguridad_codigo.py` solo hace lo nuevo con `--acceso-empresa`. El token JWT sin comprobar la firma es error siempre.
- **Pruebas:** `revisar_paquete.py` pasa de 62 a 65 comprobaciones, sin fallos.
- **Sin probar:** con una API real detrás de APIM ni con las tablas de permisos reales.

## Fase 47 · Experto en bases de datos (2.8.0)

Pedido por el usuario el 2026-11-22: un agente experto en bases de datos con el estándar entidad-relación y sus buenas prácticas, que cubra también NoSQL y series temporales, y que respete las bases existentes y el versionado.

- **Rol nuevo `experto-bd`** (modos *modelar*, *evaluar impacto*, *revisar* y *responder*). Escribe solo en `doc/datos/**`; las migraciones son de los programadores.
- **Instrucciones:** `datos-modelado` (diagrama en pata de gallo con Mermaid `erDiagram`, 3FN por defecto, claves, nombres, tipos, índices por patrón de acceso, volumen, privacidad, migraciones ampliar → contraer), `datos-nosql`, `datos-series-temporales` y `datos-versionado` (Liquibase: changelog maestro, changesets atómicos con rollback, etiqueta `migracion-datos`; SQLcl, Spring y Flyway), con sus fuentes oficiales.
- **La base existente manda:** no se cambia ni se reestructura; lo que no cumple el estándar es una nota; tocar una tabla existente necesita una DM-n ratificada por el usuario; migrar datos solo con autorización, cada vez.
- **Versionar lo existente solo por petición expresa:** `tools/linea_base.py` (línea base de solo estructura, `marcar --peticion`, `changelog-sync`).
- **Arnés:** `check_modelo_datos.py` (documento, DDL con `--heredado` como nota y changelogs con `--liquibase`); toda orden de Liquibase o Flyway pregunta; `drop-all` y `flyway clean`, prohibidos; canal `consulta-datos`; paso 2 ter de la orquestación y revisión del esquema en el cierre de fase; `aplicar_politica.py` copia también los canales nuevos.
- **Ejemplos:** `datos-pedidos` (mixto: tablas existentes, DDL nuevo y changelog), `datos-telemetria` y `linea-base-ventas`.
- **Mezcla con la 2.7.0:** la rama de la 2.8.0 salió de la 2.6.0. Al mezclarlas se perdió la referencia a `acceso-empresa.instructions.md` en `claude-code/CLAUDE.md` y los `.skill` quedaron sin lo de la 2.7.0; corregido y reempaquetado con `sync_claude_skill.py`.
- **Pruebas:** `revisar_paquete.py` con 71 comprobaciones y `test_guardia.py` con 62 pruebas, sin fallos.
- **Sin probar:** en un desarrollo real ni con el DDL de la empresa.
- **Después:** `PLAN-ESTABILIZACION.md` congela las funciones nuevas hasta la prueba real.

## Fase 48 · Salida en UTF-8 en Windows (2.8.1)

Primera corrección del uso real tras la congelación (`PLAN-ESTABILIZACION.md` la permite). En el proyecto `Esp32-gif-visualizer`, en Windows con Python 3.12, `test_guardia.py` fallaba en `test_circuito_por_agente_y_reapertura`: `reabrir_circuito.py` salía con código 1.

- **Causa:** con la salida en una tubería (como la lee el arnés o la prueba), Python en Windows escribe en cp1252 y «→» no existe ahí: `UnicodeEncodeError` después de escribir el evento en el registro. `guardia.py` ya forzaba UTF-8 (`utf8_es`); otros 15 scripts no.
- **Corrección:** los scripts que imprimen caracteres fuera de cp1252 fuerzan UTF-8 en `stdout` y `stderr` al arrancar. Todo `subprocess.run(..., text=True)` lee con `encoding="utf-8", errors="replace"`, y `revisar_paquete.py` y `test_guardia.py` piden UTF-8 a los hijos (`PYTHONIOENCODING`): si no, en Windows el padre leería en cp1252 lo que el hijo escribe en UTF-8, y «Í» o «Á» (bytes 0x8D y 0x81) lo romperían.
- **Pruebas:** `test_guardia.py` pasa a 63: la reapertura se ejecuta con `PYTHONIOENCODING=cp1252` y `test_salida_utf8_en_windows` falla si un script imprime fuera de cp1252 sin forzar UTF-8. `revisar_paquete.py` 71/71, también con la salida en cp1252.
- **Sin probar:** en Windows tras el cambio (se simuló con `PYTHONIOENCODING=cp1252`).

## Fase 49 · Modo express (2.9.0)

Pedido por el usuario el 2026-11-28, por petición expresa y como excepción a la congelación. Lo pidió así:
- un arnés que pase por todo y no pare salvo en el `git push`, que hace él, con un informe final de todo lo cambiado;
- que «continúa sin parar» no pare de verdad;
- que el Faseador genere antes todas las tareas, para elegir qué se hace;
- que se recorran todas las fases (Cuestionador, comité, Probador, Documentador, TDD).

- **`/express` no es un modo nuevo:** es el Orquestador con otra regla de paradas. El comando `.claude/commands/express.md` fija el modo `orquestador` con `tools/modo.py`, como `/orquestador`.
- **`tools/express.py`** pasa a ser el hook PreToolUse de la sesión y envuelve a `guardia.py sesion`, en el mismo proceso (unos 25 ms más por llamada). Sin express activo para la sesión, devuelve exactamente lo mismo que el guardián. Añade los hooks `UserPromptSubmit` (órdenes), `Stop` (no deja parar), `PermissionRequest` (autoriza lo que quede, salvo el push) y PostToolUse de `Agent|Task` (evidencia).
- **Planificación** (`/express <petición>`): el arnés funciona como siempre y puede preguntar. Se exige que hayan terminado el analista, el Cuestionador, el comité (voces y presidente, **siempre**), el Ingeniero de diseño, el Faseador y el Probador. El documento de tareas debe pasar `check_tareas.py`. Con eso, express genera `doc/tareas/seleccion-express.md` (una casilla por tarea no hecha, por fase).
- **Ejecución** (`/express hacer …`): solo las tareas elegidas. Lo que el guardián pregunta se autoriza, salvo lo que prohíbe `permissions.deny` de `settings.json`. Lo que bloquea sigue bloqueado. `git push` se bloquea siempre y `AskUserQuestion` se rechaza: el agente decide y lo anota con `[DECISION-EXPRESS]`.
- **Cierre de tarea:** `gestor_tareas.py estado … --estado hecha` solo pasa si, desde la tarea anterior, terminó `probador-funcional` y después el programador, cuando la ficha dice «Pruebas: tdd». Con el orden al revés, la tarea vuelve a empezar de cero. Siguen mandando las reglas de siempre (`tdd.py`, los criterios y la «Ejecución»).
- **Cierre de fase:** `express.py fase-cerrada F<n>` exige las tareas elegidas de la fase terminadas en el documento y después el Cuestionador, el Probador y el Documentador. La fase solo se cierra también en el documento cuando se puede. Las decisiones automáticas sin ratificar, la UAT de una fase entregable y las tareas no elegidas quedan para el usuario.
- **Stop:** no deja terminar hasta que el agente escribe `EXPRESS-TERMINADO` con todo cerrado (límite de seguridad: 100 paradas evitadas). Entonces genera `doc/revision/informe-express-<fecha>.md` y obliga a presentarlo. Un intento de push no corta el trabajo: se bloquea y el agente sigue.
- **Reutilizar (2026-11-29, a petición del usuario):** lo que ya generó `/orquestador`, `/poc` o un express anterior cuenta como paso dado y no se repite. Cuentan el análisis, la arquitectura, las voces y el acta del comité, los documentos ya cuestionados, las actas del Cuestionador, el documento de tareas y el plan de pruebas. En cada tarea cuentan también el rojo y el verde de `tdd.py`. La planificación recibe la lista de lo que hay y de lo que falta, y la orden de actualizar sobre lo existente en vez de empezar de cero. Las tareas «hecha» no salen en la selección. Una PoC es el punto de partida y su código se conserva. `/express hacer …` funciona sin planificar con express, sobre el documento de tareas que ya existe.
- **Sesión:** express solo actúa en la sesión que lo activó. «continúa» lo retoma en otra; `/express fin`, `/orquestador` y `/poc` lo cierran.
- **Paquete:**
  - `settings.json` con los hooks nuevos y `Edit(./tools/express.py)` en `deny`;
  - `tools/express.py` protegido en la política y en `aplicar_politica.py`;
  - el instalador lo copia y ajusta la orden de Python de todos los comandos;
  - `CLAUDE.md` lo nombra;
  - documentación en `EXPRESS.md`.
- **Pruebas:**
  - `tools/test_express.py`: 40 comprobaciones de extremo a extremo, con el instalador y el guardián reales (5 de reutilizar);
  - `revisar_paquete.py` pasa de 71 a 72 comprobaciones;
  - `test_guardia.py` sigue en 64 pruebas;
  - todo sin fallos, también con `PYTHONIOENCODING=cp1252`.
- **Sin probar en Claude Code real:**
  - que `UserPromptSubmit` reciba `/express …` tal cual (si llega expandido, se lee la línea «Orden express:»);
  - el hook `PermissionRequest`;
  - `subagent_type` en la carga de PostToolUse.

## Fase 50 · Reparto de modelos por coste (2.9.1)

Pedido por el usuario el 2026-11-29, tras medir con `medir_tokens.py` el proyecto `DUXMAN-LED-FIRMWARE-PLATFORMIO`: 32 registros, unos 81 $ de API con las tarifas de noviembre de 2026, el 71 % en opus y ninguna fase de código todavía.

| Agente | Coste medido | Antes | Ahora | Ahorro estimado |
|---|---|---|---|---|
| Cuestionador técnico | 19,4 $ (266 mensajes, el que más) | opus, alto | sonnet, alto | 9,7 $ |
| Orquestador (sesión) | 13,9 $ | el modelo por defecto del usuario (opus) | sonnet, por `"model"` en `settings.json` | 6,9 $ |
| Ingeniero inverso | 9,8 $ | opus, alto | sonnet, alto | 4,9 $ |
| Comité · voces | 1,5 $ | sonnet, medio | haiku, medio | 1,4 $ |
| Comité · presidente | 0,3 $ | sonnet, medio | haiku, medio | 0,3 $ |

- **Total estimado:** unos 23 $ de 81 (29 %).
- **Siguen en opus, a propósito:**
  - el Ingeniero de diseño (14,9 $), porque sus decisiones son las más caras de deshacer;
  - el Experto en bases de datos, por la misma razón con el esquema;
  - los programadores, que aún no tienen medida: se revisa tras la primera fase de código.
- **Sesión principal:** `"model": "sonnet"` en `settings.json` vale para `/orquestador`, `/poc` y `/express`. Se cambia en la sesión con `/model`.
- **Si un acta del comité sale pobre** (voces que no se distinguen, choques sin recoger), se vuelve a sonnet: es una línea en `comite-voz.md` y en `comite-presidente.md`.
- **Lo que más pesa no es el modelo:** la escritura de caché es unos 42 $ del total, porque cada subagente arranca cargando instrucciones largas y la caché caduca en las esperas largas. Partir `proceso-comun` y `orquestacion` en núcleo y anexos sigue como idea, sin orden.
- **Plan de estabilización:** el reparto queda fijado antes de la prueba comparativa y no se toca durante ella.

## Fase 51 · Skill caveman y datos grandes con filtro (2.9.2)

Pedido por el usuario el 2026-11-29: meter caveman (`irm https://raw.githubusercontent.com/JuliusBrussee/caveman/main/install.ps1 | iex`) en las skills, para ahorrar, y mirar `github.com/mksglu/context-mode`.

- **caveman se adopta sin su instalador.**
  - `install.ps1` tira de `npx` (GitHub y npm) y fusiona JSON en la configuración, y el repositorio trae un servidor MCP (`caveman-shrink`). Nada de eso entra.
  - Se copia sin cambios `skills/caveman/SKILL.md` de la etiqueta `v4.0.1`, con `LICENSE` (Apache 2.0) y `NOTICE`, en `skills/caveman/caveman/`. `skills/caveman/LEEME.md` apunta el origen, el commit y la huella SHA-256.
  - El instalador la copia con `--claude` en `.claude/skills/caveman/`; `--sin-caveman` la deja fuera.
- **Dónde se usa** (regla en «Economía de contexto» de `contrato.instructions.md`):
  - los subagentes, siempre, en su texto libre; la ENTREGA sigue en JSON;
  - el Orquestador, en encargos y notas.
  - Documentos, código, comentarios, commits, actas, informes y lo que lee el usuario siguen en prosa normal: lo dice la propia skill y se repite en la regla.
  - Con el usuario, solo con `/caveman`.
- **Lo que se espera ahorrar:** poco en las entregas, que ya eran de una línea, y algo en el texto libre de los agentes. En lo medido, la salida es unos 20 $ de 81, y buena parte son documentos, que siguen igual. Lo que más pesa sigue siendo la escritura de caché.
- **context-mode no se adopta:**
  - es un servidor MCP con 9 herramientas, hooks propios y un sandbox, y el arnés bloquea cualquier `mcp__*` (decisión 1);
  - sus hooks competirían con el guardián;
  - su licencia es ELv2.
  - Se toma solo su idea, como regla y sin herramienta: **datos grandes, con un filtro**. La salida de pruebas, los registros, los JSON y los listados largos se piden con un filtro o un script que resuma, y solo entra en el contexto lo que imprime.
- **Pruebas:** `revisar_paquete.py` añade una comprobación (73). Mira que la copia no ha cambiado, que no tiene red ni MCP, que lleva la licencia y el aviso, y que se instala con `--claude` y no con `--sin-caveman`. Se regeneran las skills de chat (`contrato.md`).
