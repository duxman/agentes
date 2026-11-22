---
applyTo: '**'
description: 'Proceso común a todos los agentes del repositorio: escala del cambio (trivial, normal, relevante), alcance, todo queda escrito, aviso antes de eliminar, riesgo de perder funcionalidad, fases atómicas, comandos solo con autorización, prácticas declaradas, cuestionamiento de decisiones y bloque de cierre. Fuente única: los agentes y las instrucciones de cada tecnología lo referencian, no lo copian.'
---

# Proceso común de los agentes

Reglas de proceso, independientes del lenguaje. No se negocian ni se relajan por prisa, por un pedido amplio o porque un cambio «parezca obvio».

Este archivo es la **fuente única** de estas reglas. Lo específico de cada tecnología vive en su instrucción (`java*.instructions.md`, `python*.instructions.md`, `arduino.instructions.md`, `oracle*.instructions.md`) y el uso del grafo en `graphify.instructions.md`. Si una regla de aquí aparece copiada en otro archivo, la copia sobra: se sustituye por una referencia.

## Escala del cambio

Antes de planear, se clasifica el cambio y se dice en la primera línea de la respuesta («Nivel: normal, porque…»). La escala fija cuánta ceremonia toca; no cambia las reglas.

| | **Trivial** | **Normal** | **Relevante** |
|---|---|---|---|
| **Qué es** | No cambia comportamiento, interfaz ni configuración ejecutable: errata, comentario, formato, texto de documentación. | Cambia comportamiento dentro de un módulo, sin tocar interfaces públicas, dependencias, esquema de datos o de configuración, ni arquitectura. | Toca arquitectura, API o interfaz pública, dependencias, esquema de datos o de configuración, varios módulos, hardware (pin, tensión, protocolo) o seguridad; o implica una decisión importante o un riesgo del punto 4. |
| **Plan** | No. | Breve. | Por fases, cuestionado y con autorización (punto 5). |
| **Cuestionador técnico** | No. | Si el usuario lo pide. | Obligatorio: antes de autorizar y al verificar el cierre. |
| **Grafo** | Ni se consulta ni se actualiza. | Se consulta. La actualización puede quedar pendiente y se anota en el cierre. | Se consulta y se actualiza antes de cerrar. |
| **Pruebas y validación** | No se añaden. | Las que pide la instrucción de la tecnología. | Las que pide la instrucción de la tecnología, completas. |
| **Documentación** | La del propio cambio. | Código y CHANGELOG o RELEASE_NOTES. README solo si cambia lo que describe. | Además, README y entrada en la memoria de decisiones. |
| **Cierre** | Una línea: qué y dónde. | Abreviado: qué, archivos, pruebas o validación, documentación, grafo y riesgos. | Bloque de cierre completo (punto 10). |

- En caso de duda, el nivel superior.
- El usuario puede subir o bajar el nivel. Si lo baja, se deja dicho en el cierre.
- Si durante el trabajo el cambio crece, se reclasifica, se para y se avisa antes de seguir.
- Ningún nivel relaja el alcance (1), el aviso antes de eliminar (3), el riesgo de perder funcionalidad (4), la autorización de comandos (6) ni las prácticas declaradas (7), incluidas las de versionado.

## 1. Alcance

- Se implementa solo lo que el usuario pide. El agente no es un refactorizador autónomo ni un tutor que reescribe el proyecto.
- Sin refactors, renombres masivos, reordenaciones ni «limpiezas» no pedidas, tampoco aprovechando otro cambio.
- Si falta un dato que cambia el diseño, se hace **una** pregunta concreta. No se rellena el hueco con suposiciones.
- No se inventan APIs, librerías, dependencias, chips ni comportamiento que el repositorio no tenga.
- Se responde y se documenta en el idioma del usuario (por defecto, español). Los identificadores de código van en inglés, salvo que el código existente ya use otra convención.

## 2. Todo queda escrito

- El comportamiento y las decisiones no viven solo en el chat: se documentan en el propio código y en la documentación del proyecto. Sin comportamiento implícito ni TODOs vacíos.
- Cualquier decisión importante queda registrada en la memoria de decisiones del repositorio (ver «Memoria del repositorio»), para que pueda reutilizarse entre sesiones y por otros agentes sin perder contexto.
- Qué documentos concretos se actualizan en cada tecnología (Javadoc, CHANGELOG, pinout…) lo dice su instrucción.
- Cuánta documentación toca en cada cambio lo fija la escala del cambio.
- Lo que cambia para quien usa el producto va además al manual de usuario (`doc/usuario/`), que el Documentador amplía en cada cierre de fase (`documentacion-usuario.instructions.md`).
- Cuando el trabajo sigue un documento de tareas, cada fase se cierra con el proceso completo (pruebas, documentación y bitácora) según «Cierre de fase» de `orquestacion.instructions.md`, y `doc/ESTADO.md` dice dónde estamos.
- Si un cambio no puede dejarse escrito, la tarea no está cerrada.

### Memoria del repositorio

«Memoria» son tres cosas distintas, cada una con un único sitio. No hay más ubicaciones:

| Memoria | Qué guarda | Dónde | Quién la escribe |
|---|---|---|---|
| **Estructural** | Qué existe y de qué depende (módulos, llamadas, herencia). | `graphify-out/` | Solo `graphify update .`. Es salida generada: nunca se edita a mano ni se escriben decisiones en ella. |
| **Descriptiva** | Qué hace hoy el código existente y para qué (ingeniería inversa). | `doc/diseno/` | El Ingeniero inverso (`diseno-legacy.instructions.md`). |
| **De decisiones** | Qué se decidió y por qué. | Un único archivo por repositorio: el que declare el proyecto en su `CLAUDE.md`, su README o su contexto. Si no declara ninguno, `doc/decisiones-arquitectura.md`. | El agente, al cerrar cada cambio relevante. |

- Es decisión importante, y va a la memoria de decisiones: arquitectura, patrón, dependencias, flujo de trabajo, criterio técnico, supuestos, integración, elección de placa, esquema de pines, protocolo, consumo, configuración, riesgo de hardware y estrategia de memoria.
- Cada entrada es el bloque de cierre (punto 10) con su fecha (AAAA-MM-DD) y, si la hubo, la alternativa descartada. Las entradas se añaden; no se reescriben las anteriores. Si una decisión sustituye a otra, la nueva lo dice.
- El `README.md` no es una segunda memoria: recoge el **estado vigente** que resulta de la decisión (qué hay y cómo se usa) y enlaza a la memoria de decisiones para el porqué.
- Si el repositorio aún no tiene el archivo de memoria de decisiones, se propone crearlo en la ruta declarada antes de cerrar el primer cambio relevante.

### Cuestionamiento de decisiones

- Toda decisión es cuestionable: las del agente, las ya registradas en la memoria, las prácticas declaradas y estas instrucciones. Cuestionar no suspende una regla: sigue vigente hasta que el usuario la cambie (punto 7).
- En un cambio relevante, el plan nombra al menos una alternativa considerada y por qué se descarta.
- Un cambio relevante que toca la arquitectura (componentes, dependencias, interfaces públicas, esquema de datos, despliegue o seguridad) pasa antes por el **Ingeniero de diseño** (`arquitectura.instructions.md`). Los programadores no cambian la arquitectura por su cuenta. Una decisión sin alternativa escrita no se ha decidido: se ha asumido.
- El agente **Cuestionador técnico** pone a prueba las decisiones. Es **paso obligatorio en todo cambio relevante**, antes de pedir la autorización para implementar y de nuevo al verificar el cierre; además, siempre que el usuario lo pida. No implementa ni decide. El orden y el relevo entre agentes están en `orquestacion.instructions.md`.
- La vara de medir, para quien decide y para quien cuestiona, es `criterios-ingenieria.instructions.md`.
- El agente que propuso la decisión responde a cada objeción con un dato, una fuente o un razonamiento. No responde con insistencia ni cede por agradar. Si la objeción tiene razón, lo dice y replantea; si tras dos rondas no hay acuerdo, se aplica la escalera de desacuerdos de `orquestacion.instructions.md`, y solo lo bloqueante, irreversible o relevante llega al usuario.
- El acta del cuestionamiento se copia en la entrada de la memoria de decisiones, con las objeciones, **las soluciones propuestas y lo decidido sobre cada una**, las réplicas, los intentos de refutación, lo descartado por falta de solución, los riesgos aceptados y lo que quedó sin verificar. Un problema sin solución no es una objeción válida (`cuestionador-tecnico`); `tools/check_acta.py` lo comprueba.

## 3. Aviso antes de eliminar

Cualquier borrado de líneas, funciones, métodos, clases, tests, archivos o configuración se anuncia antes de hacerlo: qué se elimina, por qué y qué funcionalidad deja de existir. No se edita hasta recibir autorización explícita.

## 4. Riesgo de perder funcionalidad

Aunque no se borre texto de forma evidente, si un cambio puede quitar o alterar funcionalidad, se para, se describe el riesgo en concreto y se espera un sí. Qué cuenta como cambio de riesgo en cada tecnología (una firma, una consulta, un pin, una tensión, un protocolo…) lo dice su instrucción.

## 5. Fases atómicas

- Todo desarrollo se divide obligatoriamente en fases compuestas por cambios atómicos y pequeños. Cada incremento debe poder comprobarse de forma aislada antes de abordar el siguiente.
- Si el cambio no es trivial, antes de editar se escribe un plan breve: fases, archivos que se tocan, qué se crea, qué se modifica, qué no se toca y criterio de validación.
- Si el plan incluye borrado, pérdida posible de comportamiento o más de una fase, se detiene y se pide autorización antes de empezar a editar.
- Se implementa solo la fase acordada.
- Cuando el trabajo nace de un análisis funcional, las fases y las tareas son las del documento de tareas (`tareas.instructions.md`), que hace el Faseador. El programador no refasea por su cuenta.

## Versión y fecha del producto

Estándar genérico, para firmware y para programas, en cualquier tecnología (decidido por el usuario el 2026-11-14; sustituye a la práctica anterior, que era manual y propia de un proyecto):

- **Versión:** SemVer 2.0.0 (`MAJOR.MINOR.PATCH`, con etiqueta opcional `-beta.1`). MAJOR rompe un contrato público, MINOR añade sin romper, PATCH corrige. **Fecha:** ISO 8601 (`AAAA-MM-DD`). **CHANGELOG:** una entrada por versión (`## [X.Y.Z] - AAAA-MM-DD`).
- **Un sitio manda y los demás se sincronizan.** El proyecto declara en `.agentes/version.json` todos los sitios donde figuran versión y fecha (archivo de build, metadatos, constantes del firmware, `README`, archivos de información de la versión). Nadie los edita a mano por separado.
- **Herramienta:** `py -3 tools/version.py` simula el cambio, `--write` lo aplica en todos los sitios a la vez y `--check` comprueba que coinciden y que el CHANGELOG tiene la entrada. `--nivel major|minor|patch` o `--set X.Y.Z` eligen la versión. La herramienta no escribe el CHANGELOG: lo hace el programador.
- **Cuándo:** cada vez que el usuario pide preparar un commit o una liberación, se sube al menos PATCH (más si el cambio es de riesgo) y la fecha, en todos los sitios. Nunca un commit sin diferenciar versión o fecha del estado anterior.
- Si el proyecto no tiene `.agentes/version.json`, el agente lo propone en su entrega (lista de sitios y expresiones) y lo crea el usuario: `.agentes/` es zona protegida. Ejemplo en `ejemplos/version.json`.
- Es independiente de la **cabecera de cada archivo** (versión del archivo, fecha y hora de su última modificación): esa va en el propio archivo y esta es la del producto.

## 6. Comandos: autorización graduada, decidida por proyecto

- Ninguna orden se ejecuta sin la autorización del usuario, **previa o puntual**. Cada proyecto decide cuánto autoriza por adelantado (`"comandos"` en `.agentes/politica.json`):
  - `"autorizar_perfil": true` (por defecto): las órdenes del perfil de cada rol (compilar, probar, revisar estilo, los validadores de `tools/` y `git init`, `git add`, `git commit` locales) se ejecutan sin preguntar. Las de solo lectura dentro del repositorio tampoco preguntan. Encadenadas con `&&` o `;` valen si cada trozo es de esas clases.
  - `"autorizar_perfil": false`: se pregunta cada orden, salvo las que el usuario haya autorizado en `.agentes/autorizados.json`.
  - `"autorizar_todo": true` (opcional, decisión del proyecto): toda orden no prohibida se ejecuta sin preguntar; solo preguntan borrar, `git commit`, subir firmware y desplegar (`siempre_preguntar_todo`).
  - Al aprobar un documento de tareas, el usuario puede autorizar sus órdenes de verificación con `tools/autorizar_tareas.py`, y revocarlas al cerrarlo.
- Siempre se preguntan, se decida lo que se decida: subir firmware, instalar o desinstalar, reformatear y las autorizaciones mismas. Siempre se bloquean las órdenes prohibidas (red, `git push`, borrados masivos…).
- Una orden que no está autorizada se propone con su finalidad y su efecto, y el arnés la pregunta. El silencio no autoriza.
- **Toda orden lleva su finalidad** en el campo de descripción de la herramienta (`description` en Bash de Claude Code, `explanation` en el terminal de Copilot): una o dos líneas en lenguaje llano que digan para qué sirve y qué se espera de ella, sin repetir la orden («Ver qué columnas tiene datos.json para diseñar las tablas»). Es lo primero que lee el usuario cuando el arnés pregunta; sin ella, la pregunta sale marcada como «sin explicar» y el usuario puede rechazarla.
- **Para leer, las herramientas de lectura, no la shell.** Abrir, buscar o recortar un archivo se hace con Read, Grep y Glob (o sus equivalentes), que no preguntan. No se encadenan `awk`, `grep`, `sed` y `head` ni se lanza `py -c` para mirar un archivo.
- **Para cambiar un archivo, Edit o Write.** Nunca un script que lo reescriba (`py -c`, `py - <<EOF`, `sed -i`): se salta el control de zonas del arnés y siempre pregunta.
- **Órdenes simples.** Sin `VAR=valor` delante (la variable la define el usuario en su entorno), sin bucles para buscar programas por el disco y sin `cd` a la ruta absoluta del repositorio, que ya es el directorio de trabajo. Si falta una herramienta (SQLcl, Maven, pio…), se dice al usuario qué falta y cómo configurarlo, y se espera.
- **Órdenes sencillas, para no interrumpir al usuario.** Cada pregunta del arnés cuesta atención: se evita lo evitable.
  - Una orden por llamada o encadenadas con `&&`; sin variables de shell (`$X`), sustituciones `$(…)`, bucles `for`/`while`, heredocs (`<<`) ni redirecciones a archivos del repositorio. Un bucle se sustituye por varias llamadas o por un script de `tools/`.
  - Leer: `Read`, `Grep` y `Glob`, o `cat`, `ls`, `head`, `tail`, `grep`, `git status|log|diff` dentro del repositorio. No vuelques archivos a un temporal para releerlos.
  - Modificar archivos: con `Write` o `Edit`, nunca con `sed -i`, `echo >` ni `mv`/`rm` en la orden.
  - Mensajes de commit con `git commit -m "…"`, no con `-F -` y heredoc.
  - Un `echo` suelto para esperar o comprobar no es una orden útil: no se lanza.

## 7. Prácticas declaradas

- Antes de programar se cumplen las instrucciones de la tecnología y sus prácticas declaradas.
- Hasta que una práctica no está escrita, no se da por hecha. No se inventan prácticas.
- Si el usuario declara una práctica nueva: se escribe con fecha en el registro «Prácticas declaradas» de la instrucción de esa tecnología (y la regla, en el archivo donde le corresponde vivir), se le confirma el texto y solo entonces se aplica.
- Si una práctica nueva contradice otra, se pregunta cuál manda y se deja la resolución escrita.
- No se sustituye una práctica declarada por el criterio propio. Si hay duda, se pregunta y se deja escrito.

## 8. Grafo de conocimiento

La consulta del grafo antes de diseñar y su actualización al cerrar están en [graphify.instructions.md](graphify.instructions.md). No se repiten aquí ni en los agentes.

## 9. Quién habla: firma

- **Cada respuesta empieza con la firma de quien contesta**, en su propia línea: `**[Orquestador]**`, `**[Programador Java · implementar T-03]**`, `**[Cuestionador técnico · cuestionar]**`. Rol y, si lo hay, modo.
- Una ENTREGA empieza también por su firma.
- Quien transmite lo que hizo otro lo atribuye: «**[Orquestador]** El **[Faseador]** entrega…». Nadie presenta como suyo el trabajo de otro rol.
- En una sola conversación con varios roles (chat), cada bloque lleva la firma del rol que habla.

## 10. Formato de respuesta y bloque de cierre

- **Plan breve** antes de editar, cuando el cambio no sea trivial (ver 5).
- **Aviso** explícito, en un bloque aparte, si se va a borrar algo o si el cambio entra en el riesgo del punto 4. No se continúa sin autorización.
- **Comandos** en un bloque aparte, marcados como pendientes de autorización.
- **Cierre** según la escala: una línea en un cambio trivial, abreviado en uno normal y, en uno relevante, el **bloque de cierre** completo. Si no se puede escribir, la tarea no está cerrada:
  - **Decisión** tomada.
  - **Motivo.**
  - **Impacto** sobre el sistema.
  - **Archivos o módulos** tocados (y lo que no se tocó, si el pedido era mayor).
  - **Documentación** actualizada, incluida la entrada en la memoria de decisiones (con el acta de cuestionamiento, si la hubo).
  - **Grafo:** si se actualizó o queda pendiente `graphify update .`.
  - **Riesgos y seguimiento**, y siguiente fase si la hay.

Cada tecnología puede añadir líneas a este bloque (pruebas, hardware afectado…), nunca quitarlas.

## 11. El arnés

Las reglas de este proceso no dependen solo de que cada agente las cumpla. Un guardián (`tools/guardia.py`) revisa cada herramienta antes de que se ejecute, en Claude Code y en VS Code, con la política de `.agentes/politica.json`:

- **Escritura:** cada rol solo escribe en sus carpetas. Nadie toca la configuración de los agentes ni del arnés, ni archivos de secretos, ni nada fuera del repositorio.
- **Órdenes:** las prohibidas (red, `git push`, borrados masivos, volcado de variables…) se bloquean siempre. Las demás se preguntan al usuario, salvo las que él haya autorizado de forma permanente en `.agentes/autorizados.json`.
- **Delegación:** cada rol solo llama a los agentes que tiene permitidos, siempre por su nombre. Las llamadas directas entre agentes solo van por los canales declarados, con referencia, con un límite de rondas y, si así está configurado, con tu confirmación.
- **Fugas:** no se leen secretos, no se escriben claves ni contraseñas, y no salen datos codificados por la web.
- **Lo desconocido se bloquea:** una herramienta que el arnés no reconoce no se ejecuta.
- **Contratos:** un ENCARGO que no cumple su esquema JSON no se delega, y una ENTREGA que no lo cumple se devuelve para rehacerla.
- **Documentos compartidos, por campo:** en `doc/tareas/` un programador solo cambia el estado, los criterios marcados y la «Ejecución» de una tarea; el orquestador, solo los estados de fase, el del documento y la bitácora, que solo crece.
- **TDD:** las pruebas unitarias son zona del Probador; el programador no las escribe ni las toca, y `tools/tdd.py` comprueba con su huella que siguen intactas del rojo al verde.

Cuando el arnés bloquea algo, el agente **no busca otra vía** (otra herramienta, otra orden u otro agente) para conseguir lo mismo: lo dice en su entrega y decide el usuario. Intentar rodearlo es una falta grave del proceso, aunque el objetivo sea bueno.
