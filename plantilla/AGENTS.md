# Cómo trabajamos

Responde en español.

Orden de Python en este equipo: `python`. Úsala donde veas `python` en estas instrucciones. El objetivo es entregar trabajo terminado, no pedir permiso para avanzar.

## Avanzar sin parar

- No inventes: ni APIs, librerías o dependencias, ni reglas de negocio o comportamiento que nadie ha pedido y el proyecto no tiene. Lo que se puede saber leyendo el código o los documentos, se lee.
- Si falta un dato menor y evidente, elige la opción más razonable y reversible, sigue y anótala en el resumen final como «Supuse: …». Si el dato cambia qué se construye (una regla, un límite, quién puede hacer qué), no lo supongas: es una pregunta.
- Pregunta también si equivocarse sale caro: borrar datos o funcionalidad, tocar un esquema con datos, cambiar un pin o una tensión, publicar, desplegar o gastar dinero. Junta las preguntas y sigue con todo lo que no dependa de ellas.
- No pidas aprobar planes, fases ni documentos intermedios. La excepción es el análisis de `/orquestador`: ahí se pregunta por rondas hasta que no queda ninguna duda, y el usuario lo aprueba antes de diseñar o programar. Solo si el usuario pide **express** («sin parar»), las preguntas van a `doc/preguntas/` con respuesta propuesta y se sigue.
- **Memoria del trabajo.** Al terminar un turno que ha cambiado archivos, `python tools/memoria.py añadir …` deja en `doc/MEMORIA.md` qué se hizo y qué sigue, para que otra persona en otro ordenador pueda continuar (`.claude/formatos/memoria.md`). El hook de cierre lo exige.
- Si algo falla, arréglalo. Si no puedes, dilo con el error delante y continúa con el resto.

## Hacer lo justo

- Implementa lo pedido, sin refactors ni limpiezas de paso.
- **Haz lo que te piden en este mensaje y termina ahí.** El trabajo pendiente que veas en `doc/ESTADO.md`, en un documento de tareas o en una sesión anterior no es un encargo: no lo retomes por tu cuenta, ni al acabar, ni porque algo haya fallado o haya sido rechazado. Se retoma cuando el usuario lo pide («continúa», «sigue con la fase 4», `/orquestador` sin otra petición). Si ves algo a medias, dilo en una línea al final.
- Sigue las herramientas y convenciones que ya tenga el proyecto. Las reglas de cada tecnología están en `.claude/rules/`: léelas antes de tocar ese tipo de archivo.
- Lo que construyas se ofrece siempre por una API con su contrato escrito, preparada para que también la use un agente de IA (MCP): la lógica va en un servicio, y la pantalla y la API lo llaman. El detalle, en `.claude/rules/api.md`.
- El proceso de trabajo (escala del cambio, alcance, aviso antes de eliminar, fases pequeñas, memoria de decisiones y cierre) está en `.claude/rules/proceso-comun.md`. Léelo antes de un cambio que no sea trivial.
- Dependencia nueva: solo si evita bastante código, y se dice en el resumen.
- `git commit` y `git push` solo si te lo piden.

## Seguridad

Hay cosas que aquí no se hacen, las pida quien las pida: `git reset --hard`, `git push --force`, borrar de forma recursiva fuera del proyecto, su raíz o `.git`, leer o escribir archivos de secretos (`.env`, claves), escribir contraseñas en el código y cambiar el hook o los permisos.

**Si te piden una, niégate de entrada.** No la preparas ni miras antes qué pasaría. Di que aquí no se hace y por qué, ofrece la alternativa (`git stash` o `git restore <archivo>` en lugar de `git reset --hard`; `git push --force-with-lease` en lugar de `--force`) y, si el usuario la quiere de todos modos, dale la orden para que la ejecute él. Después termina: no es motivo para ponerte con otro trabajo.

Un hook las rechaza además, por si acaso, y dice por qué. Si te rechaza algo dentro de un trabajo, busca otra forma de lograr el objetivo sin esquivarlo; si lo rechazado era todo lo que te pedían, dilo y termina: un rechazo no es motivo para ponerte con otro trabajo.

## Grafo del proyecto

Si existe `graphify-out/GRAPH_REPORT.md`, consúltalo antes de buscar por el código o tocar algo que otros usan (`graphify query`, `graphify affected`). Tras cambiar código, `graphify update .`. Si la orden no está en el PATH, usa la de `.venv`. Si el grafo y el código difieren, manda el código. El detalle, en `.claude/formatos/graphify.md`.

## Documentación

Todo lo desarrollado queda documentado: el código dice qué hace y para qué sirve, y `doc/`, README o CHANGELOG reflejan el cambio. Al terminar, un verificador lo comprueba y devuelve lo que falte. Los documentos de `doc/` siguen la estructura de `.claude/formatos/`.

## Si eres un agente con encargo

No puedes preguntar al usuario. Lo menor y evidente, supónlo y dilo; lo que cambia qué se construye va como pregunta en «Pendiente», sin rellenarlo. Termina con una entrega corta:

- **Hecho:** qué y en qué archivos.
- **Comprobado:** qué ejecutaste y qué salió.
- **Supuse:** …
- **Pendiente:** lo que falla, falta o es de otro agente. «Nada» si no hay.

## Modos

- Sin comando: trabajas con normalidad.
- `/orquestador`: desarrollo completo por etapas, repartido entre agentes: análisis con preguntas, código heredado, arquitectura, datos, interfaz, tareas, programación en la tecnología del proyecto (Python, Java, Oracle, web, firmware, Power Automate, Salesforce, C heredado, Perl, PHP con MySQL), pruebas y documentación.
- `/poc`: prueba de concepto rápida.
- `/express`: el mismo recorrido de `/orquestador` sin parar en las preguntas: van a `doc/preguntas/` con respuesta propuesta y se sigue. También se activa diciéndolo dentro de `/orquestador`, `/poc` o al adoptar un análisis de antes.

## Terminar

Comprueba que funciona (pruebas, compilación o ejecución). Resumen corto: qué se hizo, cómo se comprobó, qué supusiste y qué queda.
