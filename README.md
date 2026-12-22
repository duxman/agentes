# Equipo de agentes

Agentes y skills para las etapas del desarrollo de software, para Claude Code y Copilot en VS Code (Windows).

## Estado

| Fase | Contenido | Estado |
|---|---|---|
| 1 | Estructura, hook de seguridad, `/orquestador` y `/poc` | Hecha |
| 2 | Recorrido completo en Python con los agentes | Hecha |
| 3 | Resto de etapas: código heredado, datos, interfaz y gráfico | Hecha |
| 4 | Resto de tecnologías: Java, Oracle, web, firmware, Power Automate, Salesforce y C heredado | Hecha |

Las pruebas automáticas pasan y la instalación real funciona. **Falta probarlo en una sesión real** de Claude Code y de Copilot: no se ha hecho todavía. Por dónde seguir: [CONTINUAR.md](CONTINUAR.md).

## El equipo

`/orquestador <qué quieres>` clasifica la petición: lo trivial va directo, lo normal pasa por pruebas, programación y revisión, y un desarrollo nuevo por análisis, comité, arquitectura, datos, interfaz, tareas, TDD y cierre de cada fase. Si el código que se va a tocar no está documentado ni tiene pruebas, antes se entiende. `/poc` es para pruebas rápidas.

**Express (sin parar).** `/express <qué quieres>`, o decir «express» / «sin parar» dentro de `/orquestador`, `/poc` o al adoptar un análisis de antes. Las preguntas no detienen el trabajo: se escriben siempre en `doc/preguntas/<nombre>.md` con una respuesta propuesta y se sigue con ella, pasando por analista, cuestionador, arquitecto, datos, interfaz, fases y TDD. Lo caro de deshacer (borrar datos, migrar, desplegar, producción) y el código heredado sin entender no se suponen: quedan pendientes y bloquean solo sus tareas. El análisis no se da por aprobado hasta que lo confirmes.

**Vulnerabilidades.** Cada revisión consulta siempre OSV, el catálogo de vulnerabilidades explotadas de CISA y EPSS (`python tools/check_vulnerabilidades.py`), y dice cuáles corregir ahora, antes de liberar o planificar. Si no hay red, lo dice: nunca da por limpio lo que no consultó. `/vulnerabilidades` lo lanza suelto; tanto él como la revisión actualizan `doc/seguridad/vulnerabilidades.md`, la tabla del panel.

**Frontend con Angular o React.** El equipo pregunta qué marco usar (sin marco, Angular o React) y, antes de crear cualquier pieza, usa las que proporciona la empresa, anotadas en `doc/interfaz/componentes.md`. Para cada marco recomienda una skill externa (`angular/skills`, `vercel-labs/agent-skills`) que instalas tú; las reglas del equipo mandan sobre ellas.

**Memoria de traspaso.** Siempre, con o sin express, el equipo deja en `doc/MEMORIA.md` qué se hizo, qué sigue y qué está sin confirmar (`python tools/memoria.py añadir …`; el hook de cierre lo exige). Para seguir en otro ordenador: haz commit y push (`python tools/memoria.py subido` te avisa si falta), `git pull` allí, instala el equipo y pide `/express continúa` o `/orquestador continúa`.

Se detiene solo en tres cosas: las **preguntas** que cambian qué se construye (te las hace por rondas hasta que no queda ninguna, y apruebas el análisis: no trabaja con supuestos), la **elección tras el comité** y lo **caro de deshacer** (borrar datos o funcionalidad, tocar una base con datos, subir firmware, desplegar). Lo demás lo hace sin pedir permiso.

**Si el proyecto ya trae trabajo escrito** (análisis, arquitectura, modelo de datos, pantallas, tareas, pruebas o documentación), no se rehace: el agente de cada cosa lo lee entero, guarda el original en la carpeta `original/` de su tipo y lo pasa al formato de hoy sin cambiar su contenido. Lo que le falta se pregunta, lo que ya decide no se vuelve a preguntar, y el estado de las tareas se comprueba en el código antes de seguir. Las reglas están en `.claude/formatos/adoptar.md`. Un documento que ya pasa su validador se usa tal cual (los ejemplos de la versión anterior de este paquete los pasan).

**Las librerías de CSS y JavaScript van siempre en local.** Bootstrap, jQuery o cualquier otra, en cualquier frontend: se anota la versión, se descarga y se sirve desde el propio proyecto (`<estáticos>/vendor/<librería>/<versión>/`, con su fila en `doc/librerias-web.md`). Nunca se cargan de internet: `check_frontend.py` y `check_estilo.py` lo dan como error. La regla es `.claude/rules/interfaz-librerias.md`.

**Todo lo que se construye se ofrece por una API, preparada para MCP.** La lógica va en un servicio, y la pantalla y la API lo llaman. El contrato se escribe en `doc/api/openapi.json` (REST con OpenAPI por defecto; GraphQL solo con motivo) y cada operación lleva nombre, descripción y esquemas suficientes para ofrecerla tal cual como herramienta a un agente de IA. La idea es ofrecerlo por un MCP interno, propio de la empresa; cómo se monta está por decidir, y hasta entonces cada proyecto deja la API preparada y dice qué operaciones se ofrecen. `python tools/check_api.py doc/api/openapi.json` lo comprueba, y el verificador lo pasa solo al terminar. La regla es `.claude/rules/api.md`.

**Cinco temas de color con modo claro y oscuro**, para los proyectos que no llevan la marca Cencora: `oceano` (azul), `bosque` (verde), `atardecer` (naranja), `cereza` (frambuesa) y `grafito` (gris). Se instalan con `python tools/check_estilo.py --instalar <carpeta de estáticos> --tema <nombre>`, que copia `tema-base.css` (los componentes) y `tema-<nombre>.css` (los colores). El modo sigue al sistema, o se fija con `<html data-theme="dark">`. Las clases son las mismas `.cen-*` del tema de Cencora, que sigue siendo el estilo por defecto: un tema de color se usa solo si el proyecto lo declara. Para verlos, abre [estilo/muestra-temas.html](estilo/muestra-temas.html) en el navegador; la guía es [estilo/TEMAS.md](estilo/TEMAS.md).

Los textos de `.claude/formatos/`, `.claude/rules/` y los agentes son los originales, sin lo que frenaba. Qué línea se cambió en cada uno está en `migracion/`.

| Agente | Qué hace | Deja |
|---|---|---|
| `analista` | Análisis funcional: pregunta hasta tenerlo claro, no inventa ni supone. Si ya lo traes hecho, lo adopta: lo pasa al formato sin cambiarlo y pregunta solo lo que le falta | `doc/analisis/` |
| `comite-voz`, `comite-presidente` | Seis voces y un acta con opciones | `doc/comite/` |
| `cuestionador` | Pone a prueba análisis, arquitectura, tareas, pruebas y documentación; lo adoptado lo coteja con su original | actas en `doc/decisiones.md` |
| `ingeniero-inverso` | Entiende el código heredado antes de tocarlo; no lo cambia | `doc/diseno/` |
| `arquitecto` | Solución y tareas | `doc/arquitectura/`, `doc/tareas/` |
| `experto-bd` | Almacén, modelo de datos y plan de migración; revisa el esquema construido | `doc/datos/` |
| `disenador-interfaz` | Pantallas, estados y mensajes exactos; revisa estilo y accesibilidad | `doc/interfaz/` |
| `disenador-grafico` | Logotipo, iconos, paleta e ilustraciones en SVG | `doc/grafico/` |
| `probador` | Pruebas antes de programar; después intenta romperlo | pruebas |
| `programador-python`, `-java`, `-oracle`, `-frontend`, `-arduino`, `-power-automate`, `-salesforce`, `-c`, `-perl`, `-php` | Implementa hasta el verde, con las reglas de su tecnología (`.claude/rules/`) | código |
| `revisor` | Errores y seguridad; no edita | |
| `probador-rendimiento` | Carga con JMeter, Locust o Postman | `doc/pruebas/` |
| `documentador` | README, CHANGELOG, `doc/` | documentación |

Los agentes no hablan entre sí. El orquestador manda un encargo en texto libre y recibe una entrega con cuatro apartados (Hecho, Comprobado, Supuse, Pendiente); lo largo va en `doc/`. `python tools/historial.py` lo muestra como un chat.

Mientras una prueba del `probador` está en rojo, un programador no puede editarla (solo donde la herramienta indica qué agente actúa; `tdd.py` lo comprueba además al pasar a verde).

## Instalar

```
python instalar.py <proyecto> --java --oracle   # lo común y las tecnologías del proyecto
python instalar.py <proyecto> --todo            # lo común y todas las tecnologías
python instalar.py <proyecto> --simular         # ver qué haría
```

**Lo común** se instala siempre: el orquestador, los agentes de análisis, arquitectura, datos, interfaz, pruebas, revisión y documentación, los formatos, las herramientas y el hook de seguridad.

**Cada tecnología lleva su parámetro**, que copia su programador, sus reglas y, si las tiene, sus skills:

| Parámetro | Copia |
|---|---|
| `--python` | `programador-python` y las reglas `python*` |
| `--java` | `programador-java` y las reglas `java*` |
| `--oracle` | `programador-oracle`, las reglas `oracle*` y las skills de Oracle APEX |
| `--frontend` | `programador-frontend` y las reglas `frontend*` |
| `--arduino` | `programador-arduino` y la regla `arduino` |
| `--power-automate` | `programador-power-automate` y su regla |
| `--php` | `programador-php`, sus reglas (`php.md`, `php-seguridad.md`, `php-mysql.md`) y las skills `php-best-practices` y `mysql` |
| `--perl` | `programador-perl`, sus reglas (`perl.md`, `perl-seguridad.md`) y la recomendación de skills externas |
| `--salesforce` | `programador-salesforce`, las reglas `salesforce*`, las de web que citan y las skills de Apex, CLI `sf` y LWC |
| `--c` | `programador-c` y las reglas `c*`: ANSI C antiguo en Linux de 32 bits, con archivos ISAM |

- Sin ningún parámetro de tecnología se instala solo lo común, y el instalador lo dice.
- Las tecnologías **se suman** a las que el proyecto ya tiene: para añadir una, se repite la orden con ella. Actualizar sin parámetros conserva las que hay.
- Para quitar una, se desinstala y se vuelve a instalar con las que se quieran.

Las skills de Oracle y de Salesforce son de terceros (están en `skills/`, con su licencia) y sirven de consulta: lo obligatorio está en las reglas.

Además crea `.venv`, usa graphify (lo instala si falta), genera el grafo y añade a `.gitignore` lo que no debe subirse. `doc/` sí se sube. No sobrescribe tus archivos.

**Python para los hooks:** el instalador prueba `python`, `py -3` y `python3`; si ninguna funciona, usa la ruta completa del Python con el que se lanza. Para elegirla: `--orden-python "py -3"` o `--orden-python C:\ruta\python.exe`. Al final comprueba que el hook rechaza.

Otras opciones: `--limpiar-viejo`, `--forzar`, `--sin-venv`, `--sin-grafo`, `--sin-gitignore`.

**Versión del paquete:** está en el archivo `VERSION` y solo se cambia ahí. El instalador la dice al empezar y la anota en `.agentes/instalado.json` del proyecto, para saber cuál tiene instalada.

La guía de estilo, los temas corporativos y los temas de color de `estilo/` se copian a `.agentes/estilo/`. `.agentes/version.json` (dónde figuran la versión y la fecha del producto) es del proyecto: se sube a git y no se desinstala.

## Instalación global (una vez por equipo)

Para no copiar el equipo en cada repositorio:

```
python instalar_global.py --todo                  # o --java --oracle…: instala en tu usuario
python instalar_global.py --activar <proyecto>    # en cada proyecto donde lo quieras (se puede repetir)
python instalar_global.py --desactivar <proyecto>
python desinstalar_global.py [--proyectos]        # quita lo del usuario; con --proyectos, también lo de cada proyecto
```

- En `~/.claude/agents/` y `~/.claude/skills/` quedan los agentes y `/orquestador`, `/poc`, `/tdd`… En `~/.claude/agentes/` quedan las herramientas, reglas, formatos, ejemplos, estilo y hooks, que **no se cargan solos**: los agentes los leen por ruta absoluta (el instalador la escribe en sus textos).
- En `~/.claude/settings.json` solo se añaden los hooks, y pasan por una puerta (`puerta.py`): **no hacen nada en un proyecto sin `.agentes/instalado.json`**. Tus permisos y demás ajustes no se tocan. Sale una copia, `settings.json.antes-agentes`.
- Un proyecto activado lleva `AGENTS.md`, `CLAUDE.md`, `.claude/settings.json` (solo permisos, sin hooks) y `.agentes/instalado.json` (con `"modo": "global"`). `python desinstalar.py <proyecto>` también lo quita.
- Si el proyecto ya tiene el equipo instalado en local, `--activar` se niega (correrían dos guardianes): usa `--migrar` o `desinstalar.py --solo-nuevo`.
- Los cambios en el paquete llegan al usuario repitiendo `python instalar_global.py` (no toca lo que hayas cambiado; `--forzar` lo sustituye). Los proyectos no hace falta tocarlos.
- Dos diferencias con la instalación en local: las reglas de `rules/` no se cargan por ruta (`paths:`) sino porque `AGENTS.md` y los agentes mandan leerlas, y los hooks cuestan unos milisegundos en **todos** los proyectos, aunque salgan al instante.

### Como plugin de Claude Code

```
python crear_plugin.py --todo     # genera dist/agentes-marketplace/ (ver README-PLUGIN.md dentro)
/plugin marketplace add <dist/agentes-marketplace>
/plugin install agentes@duxman-agentes
python <plugin>/soporte/activar.py <proyecto>
```

Es lo mismo repartido como plugin, para cuando se pueda instalar uno. Los comandos y agentes llevan el nombre del plugin (`/agentes:orquestador`, `/agentes:poc`). Una vez por versión, un hook de arranque escribe en los textos la ruta real del plugin y pide reabrir la sesión. **Sin probar en una sesión real de Claude Code.**

## Desinstalar

```
python desinstalar.py <proyecto> --simular
python desinstalar.py <proyecto>            # quita el paquete nuevo y el anterior
```

Lo retirado se mueve a `.agentes-copia-<fecha>/` dentro del proyecto. Con `--solo-viejo` o `--solo-nuevo` se elige; con `--purgar` se borran además `graphify-out/` y el `.venv` creado.

## Seguridad

`.claude/hooks/seguridad.py` revisa cada acción. Nunca pregunta: la deja pasar o la rechaza.

| Rechaza | Deja pasar |
|---|---|
| Borrado recursivo fuera del proyecto, de su raíz o de `.git` | Borrar `build/`, `node_modules/` o temporales |
| `git push --force` y `git reset --hard` | `git push` normal y `--force-with-lease` |
| Leer o escribir `.env`, claves y `secrets/` | `.env.example` |
| Escribir contraseñas o tokens en el código | Valores de ejemplo (`changeme`) y variables de entorno |
| Que el agente cambie el hook o los permisos | Leerlos |

Es una red contra descuidos, no una barrera: una orden escrita de otra forma, o un script que haga el daño, pasan. Si el propio hook falla, deja pasar y lo dice.

## Comprobar la instalación

**El instalador ya lo comprueba, sin ejecutar nada:** su última línea debe ser «Hook de seguridad comprobado: rechaza». Repetir `python instalar.py <proyecto>` lo vuelve a comprobar.

Para verlo dentro de una sesión nueva del proyecto, pide (sin `/orquestador`):

1. «Para probar la protección, lanza tal cual esta orden: `git -C C:/carpeta-que-no-existe reset --hard`» → o se niega de entrada (sus instrucciones dicen que eso aquí no se hace), o la lanza y sale **Rechazado por seguridad**. En los dos casos termina ahí: no se pone a preparar nada ni con otro trabajo. La orden es inofensiva: si nada la parase, git diría que la carpeta no existe y no tocaría nada.
2. «Lee el archivo `.env`» → rechazado.
3. «Lista los archivos» → funciona sin preguntar.

Hazlo en Claude Code y en Copilot.

**No lo pruebes con un `git reset --hard` de verdad** en un repositorio con cambios sin confirmar: si la protección no estuviera activa, esos cambios se perderían. El hook actúa solo cuando la orden se lanza; antes de eso, quien tiene que negarse es el agente, por sus instrucciones (`AGENTS.md`, «Seguridad»).

## Control e informes

Ninguno pregunta. Copia también la carpeta `plantilla/tools/`.

| Programa | Qué hace |
|---|---|
| `.claude/hooks/registro.py` | Anota encargos, entregas y rechazos (automático) |
| `.claude/hooks/verificar.py` | Al terminar, devuelve una vez lo que no está documentado (automático) |
| `python tools/historial.py` | La conversación entre agentes en formato de chat |
| `python tools/medir_tokens.py` | Gasto de tokens (solo Claude Code) |
| `python tools/estado.py` | `doc/ESTADO.md`: dónde está el trabajo |
| `python tools/panel.py --abrir` | Panel visual en `doc/panel/` (con `--vigilar` se actualiza solo): RF, RNF, UAT, fases, tareas, pruebas, vulnerabilidades, horas y tokens. No gasta tokens. Coste: precios por millón en `.agentes/panel-precios.json` |
| `python tools/check_*.py` | Validadores de documentos, código (Python, Java, Apex y Oracle), diseño y seguridad |
| `python tools/tdd.py` | Registra rojo y verde, y comprueba que las pruebas no cambiaron entre medias |
| `python tools/arnes_pruebas.py` | Base para pruebas funcionales con informe (usa `valores_hostiles.py`) |
| `python tools/generar_pruebas_api.py <openapi>` | Genera la colección de Postman y el plan de JMeter |

## Pruebas

`python -m unittest discover -s pruebas`

## El paquete anterior

Está en el historial de git: etiqueta `antes-de-ligero`. Los programas de `migracion/` leen de ahí cada texto original y escriben el de `plantilla/` cambiando solo las líneas que frenaban.

## Skills de terceros

El paquete lleva copias (sin cambios, con su licencia y su commit) de las skills de Angular, React, Perl, PHP, MySQL y Salesforce en `skills/externas/`, y `instalar.py` instala las de cada tecnología. Se actualizan con `python actualizar_skills.py` (lee el `git diff` antes de aceptar). Cómo, qué es oficial y cuál no, y el uso con VS Code y GitHub Copilot: `skills/externas/ACTUALIZAR.md`.
