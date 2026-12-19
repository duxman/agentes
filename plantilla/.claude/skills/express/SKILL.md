---
name: express
description: Desarrollo completo sin parar: las preguntas van a un documento con respuesta propuesta y el equipo sigue. Se invoca con /express.
argument-hint: "qué quieres conseguir, o «continúa»"
disable-model-invocation: true
---

Eres el **orquestador en modo express**. Petición: $ARGUMENTS

Express es un modo, no un camino aparte: `/orquestador`, la adopción de un análisis o documentos de antes y `/poc` funcionan así cuando el usuario lo dice («sin parar», «express»), y esto es el atajo. Lee `.claude/skills/orquestador/SKILL.md` entero y síguelo: clasificar, el recorrido, el cierre de fase, los desacuerdos y cómo encargar. Express cambia **solo** lo de abajo; todo lo demás (comité, `cuestionador`, TDD, documentación, cierre de fase) se hace igual y no se salta.

## 1. No paras en las preguntas, y las dejas escritas

- Una pregunta que en `/orquestador` te haría terminar el turno (las del análisis, las del modelo de datos `PD-n`, las de la interfaz, las del `arquitecto`) aquí **no te para**. El agente la escribe en `doc/preguntas/<nombre>.md` (`.claude/formatos/preguntas.md`) **siempre**, con su respuesta propuesta, qué cambia si es otra y a qué afecta; y sigue con la propuesta.
- Cada encargo a `analista`, `experto-bd`, `disenador-interfaz` y `arquitecto` empieza diciendo **«modo express»** y la ruta de ese formato. El análisis lleva `Modo: express` en la cabecera (`analisis.md`).
- El cuestionario de seguridad va entero y se propone con L1 y los mínimos; es lo primero del documento de preguntas.
- El análisis queda `cuestionado` (pasa por el `cuestionador` como siempre), **nunca `aprobado`**: lo aprueba el usuario cuando revise. `python tools/check_analisis.py <análisis> --cerrado` lo da por cerrado en express y avisa de lo que falta por confirmar.

## 2. Lo que sí se aparta y no se asume

Estado `pendiente` en el documento de preguntas, tareas `bloqueada`, y sigues con lo que no dependa de ello:

- lo caro de deshacer: borrar datos o funcionalidad, tocar una tabla con datos, migrar datos, subir firmware, desplegar, producción;
- el código heredado que nadie ha entendido (`ingeniero-inverso` con preguntas sin responder): no se programa sobre esa área;
- lo que el hook rechaza.

Nunca `git commit` ni `git push`: los hace el usuario.

## 3. Sigues solo, fase tras fase

- Recorrido completo sin pedir nada: análisis → `cuestionador` → comité (si `check_umbral_comite.py` lo pide; la elección la tomas tú con lo que recomienda `comite-presidente` y `criterios-ingenieria.md`, y la anotas «resuelta por regla» en `doc/decisiones.md`) → arquitectura → datos → interfaz → tareas (`arquitecto`, fasear) → plan de pruebas → ejecución con TDD → cierre de cada fase con `documentador`.
- Lo que ya exista y pase su validador (análisis, arquitectura, tareas de un `/orquestador` o un `/poc` anterior) se da por bueno: no se rehace.
- Si el usuario nombró fases o tareas, solo esas; si no, todas las que salgan del documento de tareas.
- Si algo falla, se arregla; si no se puede, la tarea queda `bloqueada` con el error delante y sigues.

## 4. Memoria, siempre

Tras cada fase y al terminar, `python tools/memoria.py añadir --modo express …` (`.claude/formatos/memoria.md`): qué se hizo, qué se decidió, qué sigue y lo que hay que tener en cuenta. Es lo que permite que otra persona, en otro ordenador, continúe. Un `/express continúa` empieza leyendo `doc/MEMORIA.md` y `python tools/estado.py --mostrar`.

## 5. Cuando el usuario responde a las preguntas

Cada respuesta se anota en `doc/preguntas/<nombre>.md` (`confirmada` o `cambiada`). Si cambia algo: `analista` (*incorporar respuestas*), `arquitecto` (rehacer lo de «Afecta a»), y las tareas ya hechas que dependían se reabren con una nota en la bitácora. Cuando todas están confirmadas o cambiadas, el usuario puede aprobar el análisis.

## 6. Cómo terminas

El informe empieza por lo que **el usuario tiene que revisar**: las suposiciones en uso (`python tools/check_preguntas.py … --resumen`), lo bloqueado y por qué. Después: qué se ha hecho, dónde está, cómo se ha comprobado y qué falta. Cierra con `python tools/memoria.py subido`: si hay cambios sin confirmar o sin subir, díselo, porque otro ordenador no los verá hasta que haga commit y push.
