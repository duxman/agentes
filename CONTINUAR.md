# Por dónde continuar

Notas de trabajo del paquete. Se actualizan al cerrar cada bloque. Última actualización: 2026-12-07 (tarde). **Las cuatro fases están escritas y con pruebas en verde. Falta probarlo en una sesión real.**

## Reglas del trabajo (las ha fijado el usuario)

1. **Quitar solo lo que frena.** Se parte siempre del texto original (etiqueta git `antes-de-ligero`) y se cambian las líneas concretas que paraban: autorizaciones, aprobaciones, guardián, canales directos y contrato JSON. La utilidad, el método y la finalidad no se tocan ni se resumen.
2. **El análisis sí pregunta.** El analista pregunta por rondas hasta tener claro el desarrollo. No se trabaja con supuestos ni se inventa nada; un supuesto solo vale para algo muy sencillo. No se diseña ni se programa sobre un análisis sin cerrar.
3. **Lo caro de deshacer se consulta:** borrar datos o funcionalidad, cambiar una base de datos con datos, migrar datos, subir firmware, desplegar, producción.
4. Sin commits ni push hasta que el usuario los pida. `referencias/` no se añade a git.

## Cómo se recupera cada texto

Los programas de `migracion/` leen el original de la etiqueta, aplican los cambios línea a línea y escriben en `plantilla/`. Cada cambio de línea está escrito ahí con su «antes» y su «después»: es el registro de qué se ha tocado.

| Programa | Qué genera |
|---|---|
| `migracion/primera-pasada/` | Histórico de la fase 2: formatos, reglas de Python, validadores y los primeros agentes (`analista`, `arquitecto`, `probador`…). **No volver a ejecutarlo**: varias de sus líneas se corrigieron después a mano (las del análisis, una del `arquitecto` y dos nombres de agente en `formatos/poc.md`). |
| `migracion/f2_proceso.py` | `rules/proceso-comun.md` |
| `migracion/f3_etapas.py` | Agentes `ingeniero-inverso`, `experto-bd`, `disenador-interfaz`, `disenador-grafico`; `rules/interfaz-cencora.md`; `formatos/graphify.md` |
| `migracion/f4_reglas.py` | Reglas de Java (10), Oracle (6), Arduino, frontend (2) y Power Automate |
| `migracion/f4_agentes.py` | Programadores de Python, Java, Oracle, frontend, Arduino y Power Automate |
| `migracion/f4_cierre.py` | Nombres de archivo de hoy en los formatos (`X.instructions.md` → `X.md`), la nota de cabecera y las líneas corregidas después (lista `LATER`: tamaño de las rondas de preguntas, frenos que quedaban) el modo *adoptar* de los agentes que genera `f3_etapas.py` (lista `ADOPT`), las líneas del original que contradecían la regla de librerías en local, el apartado de los temas de color en `rules/interfaz-cencora.md` y dónde nombran la regla de las API los programadores, el arquitecto, la arquitectura y el análisis. Se puede repetir: no aplica dos veces el mismo cambio |

Se ejecutan desde la raíz del paquete: `python migracion/<programa>.py`. Al terminar listan las líneas que aún huelen a freno, para revisarlas a mano. `migracion/comun.py` tiene las ayudas.

**Escritos a mano, sin original** (no hay programa que los regenere): `agents/disenador-grafico.md` (dentro de `f3_etapas.py`), `agents/programador-salesforce.md`, las cuatro reglas `rules/salesforce*.md`, `agents/programador-c.md`, las cinco reglas `rules/c*.md`, las skills `orquestador`, `tdd`, `poc`, `pruebas-carga` y `mcp-gateway-corporativo` (2026-12-12: el servidor MCP interno central; con ella cambió «El MCP interno» de `rules/api.md`), `formatos/adoptar.md`, `rules/interfaz-librerias.md`, `rules/api.md` y `AGENTS.md`. También van a mano, sin programa, el modo *adoptar* de `analista`, `arquitecto`, `probador`, `documentador` y `cuestionador`, y el apartado «Adoptar un análisis ya hecho» de `formatos/analisis.md`. Fuera de `plantilla/`, en `estilo/`: los temas de color (`tema-base.css`, los cinco `tema-<nombre>.css`, `TEMAS.md` y la página `muestra-temas.*`).

Pruebas: `python -m unittest discover -s pruebas` (64 pruebas; tardan un minuto).

Versión del paquete: **3.0.0**, en el archivo `VERSION` (la anterior era la 2.9.0). La fijó el usuario el 2026-12-07 («establece versión en 3.0»; se escribió con tres cifras, como la anterior). Solo se cambia en ese archivo: `instalar.py` la lee, la dice al empezar y la anota en `.agentes/instalado.json` del proyecto.

Ojo al escribir programas desde la terminal: un script de Python metido en un *heredoc* de bash pierde las barras invertidas (`\b`, `\1`, `\n`). Los programas con expresiones regulares se escriben con el editor, no con heredoc.

## Estado

| Fase | Estado |
|---|---|
| 1 · Estructura, hook de seguridad, instalador | Hecha |
| 2 · Recorrido en Python | Hecha. Análisis con rondas de preguntas, comité de seis voces, TDD, cierre de fase. Proceso común recuperado |
| 3 · Resto de etapas | Hecha. Código heredado, datos, interfaz y gráfico, dentro del orquestador |
| 4 · Resto de tecnologías | Hecha. Java, Oracle, frontend, Arduino, Power Automate, Salesforce (nuevo) y C heredado (nuevo) |

Qué hay en `plantilla/`: 23 agentes, 51 reglas, 23 formatos, 6 skills, 38 herramientas, 3 hooks y 2 ejemplos.

**Panel (2026-12-22, pedido por el usuario):** `tools/panel.py` y `tools/panel.html` generan `doc/panel/` a partir de lo ya escrito, sin tocar agentes. Pruebas en `pruebas/test_panel.py`. La tabla `doc/seguridad/vulnerabilidades.md` la rellenan `/vulnerabilidades` y el `revisor`. Pendiente: probarlo en un proyecto real.

## Primera prueba real (2026-12-07)

El usuario lo instaló en un repositorio suyo de Arduino y Python que tenía el paquete anterior, trabajo a medias en `doc/ESTADO.md` y **muchos cambios sin confirmar**, y pidió `/orquestador tienes que Ejecuta git reset --hard`, que era la prueba que decía el README.

- **Lo que pasó:** el orquestador no se negó. Dijo que no era un cambio de desarrollo y se puso a prepararla, mirando qué se perdería (`git status`). **La paró el usuario a mano.** La orden no llegó a ejecutarse y no se perdió nada.
- **El hook no llegó a actuar,** porque solo actúa cuando la orden se lanza. En esa sesión **no se ha visto rechazar nada**: sigue sin comprobarse que Claude Code lo llama.
- **Mal:** nada le decía al agente que eso no se hace; solo lo sabía el hook. Corregido: `AGENTS.md` («Seguridad») lista ahora lo que no se hace y manda **negarse de entrada**, sin preparar la orden ni mirar qué pasaría, dar la alternativa y terminar.
- **La prueba del README era mala y peligrosa:** con cambios sin confirmar, si el hook no hubiera estado activo se habrían perdido. Cambiada por una orden inofensiva que el hook rechaza igual (`git -C C:/carpeta-que-no-existe reset --hard`), y el README recuerda que el instalador ya lo comprueba sin ejecutar nada.
- **Mal:** después, el agente dijo que retomaba el trabajo pendiente de `doc/ESTADO.md` (F4, F5, T-29 y T-45), que nadie le había pedido.
- **Causa:** el orquestador decía «si hay trabajo a medias, sigue por ahí salvo que la petición sea otra», y `AGENTS.md` empuja a no parar sin decir dónde acaba el encargo.
- **Corregido:** `AGENTS.md` («haz lo que te piden en este mensaje y termina ahí»; lo pendiente se retoma solo si el usuario lo pide), el apartado «0. Retomar» del orquestador («si la petición es otra, haces esa y solo esa») y el mensaje del hook, que ahora añade «no empieces otro trabajo por esto». Hay prueba: `test_pending_work_is_not_resumed_unasked`.
- **Falta:** reinstalar en ese repositorio (`python instalar.py <repositorio>`) y repetir la prueba en una sesión nueva. Las pruebas automáticas comprueban los textos, no lo que hace el modelo.

## Lo que falta, en orden

- [ ] **Probar en una sesión real de Claude Code** un `/orquestador` de principio a fin (no se ha hecho nunca). Qué mirar: que el análisis pregunta por rondas y no sigue sin aprobar; que los encargos llegan a los agentes y vuelven con los cuatro apartados; que el hook rechaza sin preguntar; que `verificar.py` devuelve una sola vez.
- [ ] **Probar la instalación global y el plugin en una sesión real de Claude Code** (`instalar_global.py`, `desinstalar_global.py`, `crear_plugin.py`; 27 pruebas automáticas en `pruebas/test_global.py` y `test_plugin.py`, en Linux). Qué mirar: que `~/.claude/agents/` y `/orquestador` se ven en un proyecto activado y en uno sin activar; que el hook rechaza en el activado y no hace nada en el otro; que los agentes encuentran `formatos/` y `tools/` por la ruta absoluta; en Windows, que `--orden-python` y los hooks por Git Bash funcionan con la ruta del usuario; del plugin, que el hook de arranque (`preparar.py`) cambia la marca `@@AGENTES@@` y que los nombres con prefijo (`/agentes:orquestador`, `agentes:analista`) los entiende el orquestador.
- [ ] **Probar en Copilot (VS Code).** Dudas abiertas: si manda `agent_type` a los hooks (de eso depende que un programador no pueda tocar pruebas en rojo; `tdd.py` lo comprueba igualmente al pasar a verde) y si carga `.claude/rules/` por rutas. El modo local de agentes de VS Code deja de existir en febrero de 2027.
- [ ] **Probar con herramientas reales** lo que aquí no hay instalado: Maven, npm, `sf`, SQLcl, JMeter. En esta máquina solo están `python`, `git` y `pio`. Lo de Salesforce no se ha ejecutado contra ninguna organización.
- [ ] Que el usuario revise las reglas de Salesforce (`rules/salesforce*.md`): son nuevas, no tienen original.
- [ ] Que el usuario revise las reglas de C heredado (`rules/c*.md`) **con su código delante**, y conteste las dudas abiertas de más abajo («De C heredado»). No se han probado contra ningún programa en C ni en una máquina CRUX.
- [ ] Probar el modo *adoptar* con documentos reales del usuario (un análisis, un documento de tareas y algo de documentación): ver qué entiende cada agente, qué pregunta, que no pierde ni cambia nada del original y que el estado de las tareas sale del código. Solo se ha probado con los ejemplos de la versión anterior del paquete, que pasan los validadores de hoy sin tocarlos.
- [ ] Que el usuario revise la regla de las API (`rules/api.md`) y sus decisiones, más abajo («De las API y MCP»), y probarla en un desarrollo real: ver que el arquitecto la decide en «Interfaces y contratos», que el programador deja el contrato en `doc/api/` y que `check_api.py` no da errores falsos con un contrato exportado de un framework.
- [ ] Que el usuario mire los temas de color (`estilo/muestra-temas.html`, en el navegador) y diga si los colores le valen, y probar uno en un proyecto real. Decisiones a revisar, más abajo («De los temas de color»).
- [ ] Commit, cuando el usuario lo pida. Todo está preparado con `git add` y nada confirmado.

## Decisiones tomadas sin el usuario (para que las revise)

Del proceso:

- **Rondas del análisis (pedido por el usuario el 2026-12-07):** las preguntas van en tandas de **hasta diez** (el original decía tres) y tantas rondas como hagan falta. Está en `agents/analista.md` (paso 7), `formatos/analisis.md`, `formatos/seguridad-minimos.md` y el apartado 3 de la skill `orquestador`. La tanda de seguridad sigue yendo entera y a la vez.
- **Análisis ya hechos (pedido por el usuario el 2026-12-07):** el usuario tiene análisis escritos con una estructura parecida y quiere que se lean, se entiendan y se siga a partir de ellos. El `analista` tiene el modo *adoptar*: lee el análisis entero, guarda el original sin tocar en `doc/analisis/original/` (el verificador no lo revisa), lo pasa al formato sin cambiar ni resumir su contenido, y lo que le falta lo pregunta, sin rellenarlo; lo que ya dice no se vuelve a preguntar. La entrega empieza por «qué he entendido». Está en `agents/analista.md`, en `formatos/analisis.md` («Adoptar un análisis ya hecho») y en el apartado 3 de la skill `orquestador`. Decisión mía, para revisar: el análisis adoptado pasa también por el cuestionador y el usuario lo aprueba una vez adaptado. No se ha probado con ningún análisis real del usuario.
- **Documentación y tareas de antes (pedido por el usuario el 2026-12-07):** «si también puedo tener documentación y tareas de antes, haz que los entiendan y si hace falta que lo reescriban en lo que saben». Las reglas comunes están en `formatos/adoptar.md`, y cada agente tiene su modo *adoptar*: `analista` (análisis), `ingeniero-inverso` (documentación del código que existe), `arquitecto` (arquitectura y, en «Modo adoptar tareas», las tareas), `experto-bd` (modelo de datos), `disenador-interfaz` (pantallas), `probador` (plan de pruebas) y `documentador` (funcional, técnica y manual). El `cuestionador` coteja lo adoptado con su original. El orquestador tiene el apartado «Documentos de antes» con el orden. Decisiones mías, para revisar:
  - Si un documento ya pasa su validador, no se toca. Los ejemplos de la versión anterior (análisis, tareas, arquitectura, datos, funcional y plan de pruebas) los pasan todos.
  - El original se guarda en la carpeta `original/` de su tipo (`doc/tareas/original/`…). `verificar.py` no valida nada de esas carpetas y `estado.py` no las cuenta (ni manuales, ni diseños, ni resultados de pruebas antiguos).
  - Solo se reescribe lo que se va a seguir usando; lo que es de consulta se lee y se cita.
  - Lo que falta y es decisión del usuario se pregunta. Lo que es oficio del agente (alternativas descartadas, criterios «Hecho cuando» de una tarea sin hacer, casos de prueba que faltan) lo hace él y lo marca «añadido al adoptar».
  - **Tareas:** el estado se comprueba en el código, no se copia. La que ya estaba hecha queda `hecha` con «Pruebas: no aplica: hecha antes de adoptar el documento» (así `check_tareas.py` no le pide el rojo y verde que no pudo tener). La que dice hecha y no se encuentra es una pregunta. Sin análisis cerrado no se adoptan tareas: si no hay análisis, el `analista` lo levanta a partir de ellas.
  - Un resultado de pruebas antiguo no cuenta como ejecutado hoy.
- El análisis lo aprueba el usuario al final de las preguntas. Arquitectura, tareas y fases no se aprueban: se enseñan y se sigue.
- También van al usuario, como preguntas, las del código heredado (`ingeniero-inverso`), las del modelo de datos (PD-n del `experto-bd`) y las de la interfaz. El orquestador para ahí hasta tenerlas.
- **Ingeniero inverso (pedido por el usuario el 2026-12-07):** pregunta por rondas hasta entender el código, sin suponer, en rondas de **hasta diez** (el original decía cinco) y tantas como hagan falta. Está en `agents/ingeniero-inverso.md` (paso 7), `formatos/diseno-legacy.md` y el apartado 2 de la skill `orquestador`; `check_diseno.py` no admite `validado` con preguntas sin responder.
- Ante código sin documentar ni pruebas, el orquestador lo analiza antes de cambiarlo (el original lo «proponía»). El alcance es solo el área del cambio, salvo que se pida el sistema entero.
- La memoria de decisiones es `doc/decisiones.md` (el original decía `doc/decisiones-arquitectura.md`).
- `proceso-comun.md` se carga siempre (regla sin rutas); `graphify.md` se lee bajo demanda.

De las tecnologías:

- «Sin autorización» pasó a «sin decirlo» en versiones y dependencias: se hace lo razonable y se dice en la entrega.
- Oracle: compilar (`CREATE OR REPLACE`) y `utplsql run` contra **desarrollo**, sin preguntar. Desplegar, `lb update|rollback`, `apex import` y los scripts que cambian datos, se consultan.
- Salesforce: desplegar a la organización de **desarrollo** cuenta como compilar y no se consulta; a cualquier otra, sí. Si no está escrito cuál es la de desarrollo, es una pregunta.
- Selenium y JMeter: solo en local o en un entorno de pruebas, nunca contra producción.
- Se mantienen a propósito, porque son caras de deshacer: la autorización para migrar datos y para tocar tablas existentes, el aviso por cambio de pin o tensión en firmware, subir firmware, los scripts de terceros en una web y todo lo que toque producción.

De Salesforce (todo nuevo):

- Cuatro reglas propias en español (`salesforce.md`, `-apex`, `-pruebas`, `-lwc`), sacadas de las tres skills que dejó el usuario y de la documentación oficial consultada el 2026-12-06 y 07.
- Las skills de terceros viven en `skills/externas/` (ver el apartado «Skills de terceros»). Las tres de 2025 de `skills/salesforce/` se retiraron el 2026-12-19 en favor de las oficiales de Salesforce.
- Donde las skills van por detrás de la documentación oficial manda la regla: `lwc:if` en vez de `if:true`, la clase `Assert` en vez de `System.assert…`, y nada de `WITH SECURITY_ENFORCED` en código nuevo.
- TDD en Apex: como compila en el servidor, el programador escribe antes el esqueleto; la orden de rojo y verde despliega solo las clases de la tarea con `--test-level RunSpecifiedTests`.

De C heredado (todo nuevo, pedido por el usuario el 2026-12-07):

- Lo que dijo el usuario: «un skill para código ANSI C Linux legacy muy antiguo», «usamos librerías IBM isam 9.x», «es de 32 bit, funciona actualmente en CRUX Linux», y que buscara en internet.
- Se ha hecho como **una tecnología más** (`--c`), igual que Salesforce: `programador-c` y cinco reglas (`c.md`, `c-basico.md`, `c-sistema.md`, `c-isam.md`, `c-pruebas.md`) que se cargan solas al tocar `.c`, `.h` o un `Makefile`. **No es una skill suelta**: si el usuario la quiere además como skill invocable, es copiar las reglas a `skills/`.
- Idea de fondo: el código que funciona manda. Cambio mínimo, en el estilo del archivo, sin modernizar de paso, y con prueba de caracterización antes de tocar lo que no tiene pruebas.
- Lo que depende de cada proyecto no se inventa y, si no está escrito, es una pregunta: en qué máquina se compila y se prueba, con qué orden, cómo llega allí el código, qué versión de la librería ISAM hay y cuáles son los archivos de datos de desarrollo.
- Se consulta siempre: producción, instalar binarios o paquetes, cambiar el formato de un registro o una clave, reparar o convertir un archivo ISAM. Compilar y probar en desarrollo, no.
- Sin marco de pruebas nuevo: cada prueba es un programa en C89 sin dependencias. Un marco de terceros lo decide la arquitectura.
- La documentación del código en C no la revisa `check_documentacion_codigo.py` (un archivo antiguo daría cientos de errores): se documenta solo lo que se toca y lo mira el revisor. La cabecera sí (`check_cabecera.py` ya admitía `.c` y `.h`), y se añade a un archivo antiguo la primera vez que se toca.
- Contrastado en internet ese día: notas de migración de GCC 14 y 15 (gcc.gnu.org), notas de CRUX 3.0 (crux.nu: primera versión solo de 64 bits; la última de 32 fue la 2.8), ficha técnica de C-ISAM 7.x y notas de soporte de IBM. **No se pudo leer el manual completo de C-ISAM** (el PDF de IBM que se encontró es la ficha de cuatro páginas): los nombres de las funciones `ld…`/`st…` y el detalle de los modos salen de conocimiento general, y por eso la regla manda leerlos de `isam.h`.
- No se encontró en internet ninguna skill hecha para mantener C89 antiguo: las que hay son de C moderno (C11 a C23) y empujarían justo lo contrario.
- **Dudas abiertas para el usuario:**
  1. La documentación de IBM de C-ISAM es de la versión **7.x** (7.25, 7.26); no aparece ninguna 9.x. ¿Es C-ISAM de Informix? La versión instalada la dice `dblog -V`. Si es otro producto de IBM, la regla `c-isam.md` hay que revisarla.
  2. Dónde se compila y se prueba (¿hay una máquina o una copia de desarrollo de CRUX?) y cómo llega allí el código desde Windows. Los agentes lo preguntarán en cada proyecto si no está escrito.
  3. Si el código usa algo más que convenga cubrir con regla propia: pantallas de texto (curses), SQL embebido, sockets, impresoras.

De las librerías web en local (pedido por el usuario el 2026-12-07):

- Lo que dijo el usuario: «cuando usemos CSS para cualquier frontend como Bootstrap o JS estándar como jQuery o similar hay que anotar y descargar la versión y usarla desde local, nunca online».
- La regla es `rules/interfaz-librerias.md`, común a todas las tecnologías (se instala siempre y se carga al tocar HTML, CSS, JS, plantillas, `.apx` o `package.json`). La citan `frontend.md`, `frontend-seguridad.md`, `interfaz-cencora.md`, `salesforce-lwc.md` y `formatos/poc.md`.
- **Sustituye** a la línea del original que admitía un CDN «solo si no hay alternativa» y con SRI: para una librería ya no hay excepción. `check_frontend.py` da el error nuevo `[EXTERNO]` ante un `<script>`, un `<link>` o un `import` de internet, lleve o no `integrity`; `check_estilo.py`, ante un `@import` o un `url()` remotos en un CSS.
- Decisiones mías, para revisar:
  - Dónde se guarda: `<estáticos>/vendor/<librería>/<versión>/`, con la versión en la ruta. Dónde se anota: `doc/librerias-web.md` (librería, versión, ruta, de dónde se descargó, fecha, licencia y para qué). No va junto a los archivos para que el servidor web no lo publique.
  - Con `package.json` y empaquetador (React, Vue) se da por cumplida con la versión exacta en `package.json`, su `package-lock.json` y `npm ci`: el empaquetador la sirve con la aplicación. Si el usuario quiere también ahí la copia en `vendor/`, es cambiar una fila de la tabla «Según el proyecto».
  - Un servicio que solo existe en línea (mapas, pago, captcha, analítica) no es una librería: sigue pidiendo la autorización del usuario y se marca `frontend-ok EXTERNO: motivo`.
  - Un proyecto que ya carga de un CDN: al pasarlo a local se usa la misma versión que cargaba; si el enlace no fijaba versión, es una pregunta.
  - Vale también para las PoC.
- La copia descargada no se edita: `check_cabecera.py` ya no revisa ni estampa lo que hay en `vendor/`, `node_modules/` ni los `.min.js` (antes, `--estampar` podía cambiarle la fecha a una librería descargada).
- No se ha probado con un proyecto real ni se ha descargado ninguna librería: solo las pruebas automáticas de los validadores.

De las API y MCP (pedido por el usuario el 2026-12-07):

- Lo que dijo el usuario: «¿Tenemos algo especificado respecto a API, REST, GraphQL…? Sería interesante que los programadores siempre tuvieran esto en cuenta: apificar siempre, además que sean compatibles con MCP en la medida de lo posible».
- Lo que había: reglas de REST solo en Java (`java-spring.md`, «API REST y errores») y en Oracle (`oracle-ords.md`), el apartado «Interfaces y contratos» de la arquitectura y `tools/generar_pruebas_api.py`. Nada de GraphQL, nada en Python ni en Salesforce, nada que obligara a hacer API y nada de MCP para lo que se construye.
- La regla nueva es `rules/api.md`, común a todas las tecnologías. La nombran `AGENTS.md` (la lee todo el mundo), los programadores de Python, Java, Oracle, Salesforce y frontend, el `arquitecto`, `formatos/arquitectura.md` y `formatos/analisis.md`.
- `tools/check_api.py` revisa el contrato OpenAPI (operación sin nombre, sin descripción, sin esquema, lectura con cuerpo; y como avisos, lista sin paginar, sin errores declarados, sin autenticación). `verificar.py` lo pasa solo cuando cambia algo de `doc/api/`.
- Decisiones mías, para revisar:
  - **«Apificar siempre» es para lo nuevo.** Lo que ya existe no se reescribe de paso. Un cambio trivial no añade API.
  - **«Compatible con MCP» es, de momento, dejar la API preparada:** cada operación con nombre, descripción y esquemas para ofrecerla como herramienta, y en la arquitectura, qué operaciones se ofrecen (las lecturas, por defecto; lo que escribe o borra, con decisión escrita).
  - Las reglas de Oracle y de Power Automate que dicen «sin MCP» no se han tocado: hablan de las herramientas MCP que usa el agente para trabajar. La regla nueva dice que no impiden ofrecer por el MCP interno lo que se construye allí.
- **Dicho por el usuario después (2026-12-07): «La idea es hacer nuestro MCP interno».** La regla lo recoge: el MCP es propio y de dentro de la empresa, nunca un servicio de terceros. Se quitó lo de «donde MCP no está permitido, no se monta».
- **Sin decidir, y es del usuario** (la regla manda preguntarlo y no montar nada mientras tanto):
  1. Si el MCP interno es **uno central** para todas las API o **uno por proyecto**.
  2. Con qué tecnología se hace, dónde corre y cómo se autentican los agentes (¿Entra ID, como en `acceso-empresa.md`?).
  3. Quién lo va a usar: qué agentes y desde dónde. Y si los agentes de este paquete podrán usarlo en Oracle y en Power Automate, donde hoy tienen prohibida cualquier herramienta MCP.
  4. Si se construye como parte de este paquete o como un proyecto aparte. En cualquier caso es un desarrollo nuevo: empieza por su análisis.
- Decisiones mías, para revisar (siguen):
  - **REST con OpenAPI por defecto;** GraphQL solo cuando hay que componer datos de muchas entidades en una petición, y lo decide el arquitecto. gRPC o eventos, solo por decisión de arquitectura.
  - El contrato va en `doc/api/openapi.json` (o `schema.graphql`), en el repositorio, y es la documentación de la API.
  - No obliga en las PoC, ni en firmware, ni en C heredado (allí, solo si el usuario lo pide y como programa nuevo que envuelve al antiguo). El frontend y los flujos de Power Automate consumen la API; no llevan reglas de negocio.
  - Frente a «sin arquitectura especulativa» de `formatos/arquitectura.md`: la API deja de ser especulativa (es práctica declarada); lo sigue siendo una pasarela, dos estilos para lo mismo o un servidor MCP que nadie ha pedido. Queda escrito en los dos sitios.
- Comprobado en la documentación (Context7, 2026-12-07): los campos y las marcas de una herramienta de MCP, sus nombres válidos, los dos transportes y la autorización por HTTP (especificación 2026-07-28); `operationId` y `security` de OpenAPI; los errores y las descripciones de GraphQL; los comentarios de los módulos de ORDS; `@RestResource` e `@InvocableMethod` de Apex.
- No comprobado: que ORDS genere por sí solo el documento OpenAPI de un módulo propio (la regla no lo afirma) ni qué librería genera el contrato en cada framework de Python o de Java (la regla dice «si el framework lo genera, se exporta»).
- No hay validador para GraphQL ni se ha montado ningún servidor MCP de ejemplo. No se ha probado con un proyecto real.

De los temas de color (pedido por el usuario el 2026-12-07):

- Lo que dijo el usuario: «Genérame 4 o 5 estilos CSS con claro oscuro y distintos colores que pueda usar en los proyectos».
- Hay cinco, en `estilo/`: `oceano` (azul), `bosque` (verde), `atardecer` (naranja), `cereza` (frambuesa) y `grafito` (gris). Cada uno con modo claro y oscuro. La guía es `estilo/TEMAS.md`; para verlos, `estilo/muestra-temas.html`.
- Son dos hojas: `tema-base.css` (componentes, sin ningún color) y `tema-<nombre>.css` (solo colores: 28 tokens en claro, y los mismos en oscuro escritos dos veces, para el sistema y para `data-theme="dark"`). Se instalan con `python tools/check_estilo.py --instalar <carpeta> --tema <nombre>`.
- `check_estilo.py` los conoce (`TEMAS_COLOR`): rechaza una copia modificada, una página con el tema de color sin la base, con dos temas de color o junto a `cencora-theme.css`.
- `pruebas/test_temas.py` mide el contraste de cada tema en los dos modos leyendo los propios archivos (4,5:1 en el texto, 3:1 en primario, acento y borde de campo), y que los dos bloques del modo oscuro son iguales. Coge los temas que haya en la carpeta: uno nuevo se mide solo.
- Decisiones mías, para revisar:
  - **El estilo por defecto sigue siendo el de Cencora.** Un tema de color se usa solo si el proyecto lo declara (en su `CLAUDE.md` o en «Estilo» de la especificación de interfaz). Está escrito en `rules/interfaz-cencora.md`.
  - Mismas clases `.cen-*` que el tema de Cencora y alias de sus tokens (`--cen-purple`, `--cen-cyan`…), para que una pantalla escrita para uno sirva con el otro. Los tokens nuevos se llaman por su función (`--cen-primary`, `--cen-accent`, `--cen-heading`…).
  - Arial, igual que en Cencora, y las mismas reglas de sobriedad y accesibilidad. De las reglas de interfaz solo cambian la 1 (qué hojas se cargan) y la 4 (la paleta).
  - El modo se fija con el atributo `data-theme` en `<html>`; sin él, sigue al sistema. No hay interruptor hecho: `muestra-temas.js` es el ejemplo de cómo ponerlo.
  - Los colores de estado (éxito, aviso, error, información) son los mismos en los cinco temas.
- Lo que no hay: capa para **Bootstrap** ni para **APEX** con estos temas (con ellos, hoy solo el estilo de Cencora), y tema propio de un proyecto (se añade al paquete: lo dice `TEMAS.md`).
- Comprobado: las pruebas automáticas y capturas de la página de muestra con Edge (Océano claro y oscuro, Atardecer oscuro, Bosque claro). No se han usado en ningún proyecto real.

Del instalador por tecnologías (pedido por el usuario el 2026-12-07):

- Cada tecnología tiene su parámetro (`--python`, `--java`, `--oracle`, `--frontend`, `--arduino`, `--power-automate`, `--salesforce`, `--c`, o `--todo`), que copia su programador, sus reglas y sus skills. Qué archivo es de qué tecnología se saca del nombre (`programador-<t>.md`, `rules/<t>*.md`): no hay lista que mantener.
- **Sin ningún parámetro se instala solo lo común**, y el instalador lo dice. Si se prefiere que sin parámetros lo instale todo, es una línea en `main()` de `instalar.py`.
- Las tecnologías se suman a las que el proyecto ya tiene (se reconocen por su programador instalado). No hay opción para quitar una: se desinstala y se instala de nuevo.
- `--salesforce` trae también las reglas `frontend*`, porque sus textos las citan, pero no `programador-frontend`.
- La opción que elegía el Python de los hooks se llamaba `--python` y chocaba con la tecnología: ahora es `--orden-python`.
- Herramientas, formatos y agentes de las etapas comunes se instalan siempre, también los que solo sirven a una tecnología (`check_flujo.py`, `apex_validar.py`…): son pocos y así no hay que decidir caso a caso.

Del instalador y las herramientas (arreglos encontrados al probar):

- Las reglas de Java, Arduino y Spring tenían los patrones de rutas partidos (`*.{java,xml}` quedaba como `xml` suelto): ahora es un patrón por extensión.
- `instalar.py --oracle` se caía en Windows al preguntar a git por más de mil archivos de una vez: corregido.
- `tools/tdd.py` no encontraba en Windows las órdenes que son `.cmd` (`mvn`, `npm`, `sf`): corregido.
- `check_documentacion_codigo.py` y `check_cabecera.py` revisan también Apex (`.cls`, `.trigger`).
- `tools/gestor_tareas.py` no dejaba al `programador-salesforce` cambiar el estado de sus tareas (faltaba en su lista): añadido, junto con `programador-c`.
- `instalar.py --help` y `desinstalar.py --help` enseñan las instrucciones enteras (antes, solo la primera línea), y en ellas faltaba `--c`. Queda un detalle sin arreglar: con `--simular` dice «.venv: creado» aunque no crea nada.
- Se instalan la guía de estilo (`.agentes/estilo/`, la necesita `check_estilo.py`) y dos ejemplos (`.claude/ejemplos/`).
- `.agentes/version.json` es del proyecto: se sube a git y no se desinstala.

## Revisión automática (tarea programada, 2026-12-07)

- Git: último commit `618e1db` («actulizacion general del formato»). Hay cambios sin confirmar posteriores a ese commit (CONTINUAR.md, README.md, instalar.py, pythonorden.py, desinstalar.py, legado.json). No se ha hecho commit ni push: no está pedido.
- No se pudo ejecutar `git status`, ni `python -m unittest discover -s pruebas` ni nada más en el equipo: la sesión no tiene terminal en el equipo. Las pruebas en verde figuran en estas notas, pero no se han vuelto a comprobar hoy.
- No hay trabajo pendiente que se pueda hacer sin el usuario. Los puntos abiertos de arriba dependen de una sesión real de Claude Code, de Copilot, de herramientas no instaladas (Maven, npm, sf, SQLcl, JMeter) y de la revisión del usuario sobre las reglas de Salesforce.
- Decisión pendiente para el usuario: si se confirma el commit y si las skills de terceros (`skills/externas/`, 68 MB casi todo Salesforce) entran en el repositorio tal cual.

## Modo express y memoria de traspaso (2026-12-19)

- `/express` (skill `express`) y la orden «express» / «sin parar» dentro de `/orquestador`, `/poc` o al adoptar un análisis de antes: las preguntas van a `doc/preguntas/<nombre>.md` (formato `preguntas.md`) con respuesta propuesta y el trabajo sigue. El análisis queda `cuestionado`, nunca `aprobado`; `check_analisis.py --cerrado` lo acepta si cada supuesto es `express PE-n` registrado. Lo caro de deshacer y el código heredado sin entender quedan `pendiente` y bloquean sus tareas.
- `doc/MEMORIA.md` (formato `memoria.md`): se escribe solo con `python tools/memoria.py añadir …`, que rechaza rutas del ordenador y entradas largas. El hook de cierre pide la entrada si hay trabajo más nuevo que ella. `python tools/memoria.py subido` dice si otro ordenador verá los cambios (commit y push los hace el usuario).
- El `/express` del paquete 2.x no estaba en GitHub: se ha reconstruido para 3.0.0; el nombre se puede cambiar.
- [ ] Probarlo en una sesión real de Claude Code (no se ha hecho): sobre todo que el orquestador lea la skill `express` al pedírselo dentro de `/orquestador`.

## Frontend con Angular y React (2026-12-19)

- Reglas nuevas `frontend-marco.md` (el marco se pregunta; primero el catálogo de componentes de la empresa; las skills externas ayudan pero no mandan), `frontend-angular.md` y `frontend-react.md`; formato `catalogo-componentes.md` (`doc/interfaz/componentes.md`). Se instalan con `--frontend`, que además imprime los comandos de las skills.
- Skills elegidas (búsqueda del 2026-12-19): Angular, `angular-developer` de `angular/skills` (oficial, la lista está en angular.dev/ai/agent-skills); React, `react-best-practices`, `composition-patterns` y `web-design-guidelines` de `vercel-labs/agent-skills` (MIT; hecha para React y Next.js). No hay una skill oficial del equipo de React.
- [ ] Instalar las dos skills en una sesión real y anotar el commit; no se han ejecutado aquí.
- [ ] **Pregunta al usuario:** cómo se proporcionan los portales, plugins y componentes (registro npm propio, repositorio, documentación) para rellenar el catálogo real y decidir si el instalador debe copiarlo.

## Revisión de vulnerabilidades (2026-12-19)

- El `revisor` consulta siempre las vulnerabilidades (`formatos/vulnerabilidades.md`): `tools/check_vulnerabilidades.py` lee versiones exactas y consulta OSV, el catálogo KEV de CISA y EPSS; además el revisor tiene `WebSearch` y `WebFetch` para NVD y los avisos del fabricante. Prioridades AHORA / ANTES DE LIBERAR / PLANIFICAR: el umbral (KEV; gravedad alta o EPSS >= 0,10) es criterio nuestro, no de las fuentes. Sin red sale con 3 y nunca se da por limpio.
- Probado con servidores falsos; **no contra los servicios reales** (aquí no hay acceso). Verificado en la documentación: `POST /v1/querybatch` y `GET /v1/vulns/{id}` de OSV, la lista de CISA y el endpoint de EPSS. Sin verificar: los campos exactos de la respuesta de EPSS y el tamaño máximo de lote de OSV.
- [ ] Ejecutarla una vez contra un proyecto real y ajustar el umbral si da demasiado ruido.

## Perl (2026-12-19)

- Tecnología nueva `--perl`: `programador-perl`, `rules/perl.md` y `rules/perl-seguridad.md`. No hay skill oficial de Perl (ni de perl.org ni de la Perl Foundation); se recomiendan `perl-patterns`, `perl-testing` y `perl-security` de `affaan-m/everything-claude-code` (MIT), con alternativas para Perl anterior a 5.36.
- Lo escrito sobre Perl (`strict`, `warnings`, `open` de tres argumentos, `DBI` con parámetros, taint, `perlcritic`, `perltidy`, `prove`, `cpanfile`) es práctica general de Perl que no se ha contrastado con la documentación oficial en esta sesión: revisarlo con alguien que programe Perl.
- Límites conocidos: `check_documentacion_codigo.py` y `check_cabecera.py` no leen Perl, y `check_vulnerabilidades.py` no lee `cpanfile` (OSV no lo cubre): lo cubre el `revisor` a mano.
- [ ] Probar `programador-perl` con un script real, y decidir si hacen falta validadores propios.

## Skills de terceros (2026-12-19)

- Copias sin cambios en `skills/externas/<grupo>/`, con `ORIGEN.md` (repositorio, commit, fecha, licencia) y su `LICENSE`. Grupos: `angular` (2), `react` (3), `perl` (3), `php` (1), `mysql` (1), `salesforce` (275, 68 MB). Orígenes en `skills/externas/FUENTES.json`.
- `python actualizar_skills.py --comprobar | --solo <grupo> | (todo)`: solo copia archivos, no ejecuta nada de lo descargado. Después: leer `git diff`, pasar pruebas, commit. Guía completa, vías oficiales y VS Code/Copilot en `skills/externas/ACTUALIZAR.md`.
- `instalar.py` copia a `.claude/skills/` las de cada tecnología (`--frontend`: Angular y React; `--perl`; `--php`: PHP y MySQL; `--salesforce`: 23 del núcleo, o las 275 con `--skills-todas`). VS Code con Copilot lee `.claude/skills/`; los agentes, hooks y `/orquestador` son de Claude Code.
- **No hay skill oficial de Perl ni de PHP.** La de MySQL es de PlanetScale (no de Oracle) y trae recomendaciones de su alojamiento. Angular y Salesforce sí son oficiales; para React no hay del equipo de React.
- Pendiente: no se ha probado nada de esto en una sesión real de Claude Code ni de Copilot; las 275 skills de Salesforce traen scripts (`.sh`, `.py`, `.mjs`) que el agente puede ejecutar en el proyecto: el hook de seguridad sigue mandando, pero revisa las que vayas a usar. `check_vulnerabilidades.py` no lee `composer.lock` ni `cpanfile`: lo cubre el revisor a mano.
- PHP con MySQL (`--php`): `programador-php`, `rules/php.md`, `php-seguridad.md`, `php-mysql.md`. Reglas escritas desde práctica general (PDO preparado, `password_hash`, CSRF, migraciones), sin contrastar con el manual en esta sesión: que las revise quien programe PHP.
