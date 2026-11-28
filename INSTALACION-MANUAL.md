# Instalación manual en Windows

Paquete 2.1.0 · 2026-11-20

Esta guía instala el equipo de agentes a mano en un repositorio, sin instalador y sin PowerShell. Solo usa la consola **cmd** y el Explorador de archivos. Está pensada para un equipo corporativo con Windows nativo, PowerShell bloqueado y Python sin confirmar.

Si tienes Python, el instalador hace los pasos 3 y 4A (salvo la política) en una sola orden. Con el lanzador `py`, como en tu equipo:

```
py -3 "%PKG%\tools\instalar_agentes.py" "%REPO%" --vscode --claude --python "py -3"
```

Con `--simular` antes, ves qué haría sin tocar nada.

> Las guías del otro chat (carpeta `anexos-otro-chat/`) traen una instalación manual anterior al arnés. **No la uses con este paquete**: no copia la política, las herramientas ni los hooks, y el guardián lo bloquearía todo. Las diferencias están en `anexos-otro-chat/DIFERENCIAS.md`.

## 0. Requisitos

| Pieza | Para qué | Notas |
|---|---|---|
| Visual Studio Code | Editor | Los hooks por agente necesitan una versión de 2026 (VS Code los añadió en la 1.111). |
| Extensión Claude Code (`anthropic.claude-code`) | Orquestador y subagentes de `.claude/agents/` | Suscripción de pago de Claude o cuenta de Claude Console. |
| Extensión GitHub Copilot Chat (`GitHub.copilot-chat`) | Agentes de `.github/agents/` | Suscripción de GitHub Copilot. |
| Git for Windows | Control de cambios. Si está instalado, Claude Code ejecuta los hooks con Git Bash. | Muy recomendable en Windows. |
| Python 3.10 o superior | El guardián del arnés y los validadores (`tools/`) | Ver el paso 1. Sin Python, solo es posible el modo sin arnés (paso 4B). |

## 1. Comprueba si tienes Python

Abre **cmd** y ejecuta:

```
py -3 --version
python --version
where python
```

| Resultado | Qué significa | Qué usarás |
|---|---|---|
| `py -3 --version` muestra 3.10 o superior | Tienes el lanzador oficial de Python | `py -3` |
| `python --version` muestra 3.10 o superior | Tienes Python en el PATH | `python` |
| `python` abre la Microsoft Store, o dice que no se encuentra | Solo existe el acceso directo de la Store, no un Python real. Si `where python` solo muestra una ruta con `WindowsApps`, es ese acceso directo. | No hay Python: paso 4B |
| Versión 3.9 o anterior | Python demasiado antiguo | Pide una versión actual o ve al paso 4B |

## 2. Prepara las rutas

1. Descomprime el zip con el Explorador («Extraer todo»), por ejemplo en `C:\paquetes\equipo-agentes-2.1.0`.
2. En cmd, define dos variables con tus rutas (sin barra al final):

```
set PKG=C:\paquetes\equipo-agentes-2.1.0
set REPO=C:\proyectos\mi-repo
```

## 3. Copia los archivos

`robocopy` viene con Windows. Las opciones `/XC /XN /XO` hacen que **nunca sobrescriba** un archivo que ya exista en el repositorio: solo añade los que faltan.

```
robocopy "%PKG%\copilot\agents"       "%REPO%\.github\agents"       /E /XC /XN /XO
robocopy "%PKG%\copilot\instructions" "%REPO%\.github\instructions" /E /XC /XN /XO
robocopy "%PKG%\copilot\hooks"        "%REPO%\.github\hooks"        /E /XC /XN /XO
robocopy "%PKG%\copilot\prompts"      "%REPO%\.github\prompts"      /E /XC /XN /XO
robocopy "%PKG%\claude-code\.claude"  "%REPO%\.claude"              /E /XC /XN /XO
robocopy "%PKG%\claude-code"          "%REPO%"  CLAUDE.md               /XC /XN /XO
robocopy "%PKG%\raiz\.agentes"        "%REPO%\.agentes"             /E /XC /XN /XO
robocopy "%PKG%\tools"                "%REPO%\tools"                /E /XC /XN /XO
```

- `robocopy` devuelve un código distinto de 0 aunque todo vaya bien (1 = copió archivos). Solo 8 o más indica error.
- **`.vscode\settings.json`:** si el repositorio no lo tiene, cópialo con `robocopy "%PKG%\raiz\.vscode" "%REPO%\.vscode" /E /XC /XN /XO`. Si ya existe, añade a mano las cinco claves de `%PKG%\raiz\.vscode\settings.json`.
- **Solo Claude Code:** puedes omitir `copilot\hooks` y `.vscode`. **Solo VS Code con Copilot:** puedes omitir `claude-code`.
- **Skills del chat de Claude** (`%PKG%\claude\*.skill`): son opcionales y se suben desde claude.ai, no se copian al repositorio.

Qué es cada cosa:

| En el repositorio | Contenido |
|---|---|
| `.github\agents\` | Los 12 agentes (VS Code) y la definición de cada rol, que también leen los subagentes de Claude Code. |
| `.github\instructions\` | Las reglas: proceso común, orquestación, formatos, Java, Python, Arduino. |
| `.github\hooks\guardia.json` | Hook común del guardián para VS Code. |
| `.claude\agents\`, `.claude\settings.json`, `CLAUDE.md` | Claude Code: subagentes, arranque como Orquestador, permisos, hook común. |
| `.agentes\politica.json`, `.agentes\autorizados.json` | La política del arnés y las órdenes que autorizas para siempre. Solo las editas tú. |
| `tools\` | Guardián, validadores, generador de estado, pruebas. |

## 4A. Con Python: adapta los hooks a Windows

Los comandos de los hooks vienen escritos para Linux y macOS (`python3`). En Windows hay que cambiarlos, o el guardián no arrancará y **todo quedará bloqueado**: el arnés falla cerrado a propósito.

**Claude Code.** Abre el repositorio en VS Code y usa Buscar y reemplazar en archivos (`Ctrl+Mayús+H`):

| Campo | Valor |
|---|---|
| Buscar | `python3 \"` (con la barra invertida: en los archivos las comillas están escapadas) |
| Reemplazar | `python \"` (o `py -3 \"` si en el paso 1 usarás `py -3`) |
| Archivos para incluir | `.claude/**` |

Deben salir 14 coincidencias: dos en `.claude\settings.json` (antes y después de cada herramienta) y una en cada uno de los 12 archivos de `.claude\agents\`. La variable `$CLAUDE_PROJECT_DIR` solo funciona si Claude Code ejecuta los hooks con Git Bash; por eso conviene Git for Windows. Para saber qué intérprete se usa en tu equipo, ver el paso 6.

**VS Code.** Las cabeceras de `.github\agents\` y `.github\hooks\guardia.json` ya usan `python` en la línea `windows`. Si vas a usar `py -3`, reemplaza `python tools\\guardia.py` por `py -3 tools\\guardia.py` en `.github/**` (16 coincidencias: una por agente y cuatro en `guardia.json`).

**PowerShell bloqueado y harness Copilot.** El hook común de VS Code tiene un campo `powershell`, que es el que usa el harness Copilot en Windows. Con PowerShell bloqueado, ese hook fallará, y el harness Copilot bloquea la llamada cuando un hook falla. Lo mismo puede pasar con los hooks de cada agente en ese harness (no confirmado). **Para la primera prueba usa el harness Local o Claude Code**, y comprueba el harness Copilot con la sonda del paso 6.

**Política.** En `.agentes\politica.json` revisa dos cosas:
- `memoria_decisiones`: la ruta de tu memoria de decisiones.
- Las carpetas `escribe` de cada programador, si tu proyecto no usa `src/`. Por ejemplo, un Python sin `src/` necesita añadir la carpeta de su paquete.

**Verifica**, en cmd, desde el repositorio (con la orden de Python de tu equipo, por ejemplo `py -3`):

```
cd /d "%REPO%"
py -3 tools\test_guardia.py
py -3 tools\verificar_vscode.py
```

En Windows, `verificar_vscode.py` da error si algún hook de Claude Code sigue usando `python3`.

Deben terminar con `OK` y con `0 errores`. Si falla, no sigas: el detalle de la línea dice qué falta.

## 4B. Sin Python: modo sin arnés (solo para probar)

Sin Python el guardián no puede ejecutarse, y con los hooks puestos todo quedaría bloqueado. Para probar el flujo de los agentes puedes quitar los hooks. Ten claro lo que implica:
- Las reglas se cumplen **solo porque los agentes las leen**.
- Las únicas barreras técnicas que quedan son los permisos nativos: la lista `deny` de `.claude\settings.json` (secretos, configuración de los agentes, `git push`, `curl`, `wget`) y las herramientas que tiene cada agente.
- Los validadores (`check_tareas`, `estado`…) tampoco funcionan: los agentes los propondrán, pero no podrás ejecutarlos.

Pasos:

1. **Claude Code:** en `.claude\settings.json`, borra el bloque `"hooks": { … }` entero (incluida la coma anterior) y deja `permissions`, `agent` y `env`.
2. **VS Code:** borra `.github\hooks\guardia.json`.
3. **Cabeceras de los agentes:** con Buscar y reemplazar (`Ctrl+Mayús+H`), activa expresiones regulares (`.*`) y usa:

| Campo | Valor |
|---|---|
| Buscar | `^hooks:\n(?: {2,}.*\n)+` |
| Reemplazar | (vacío) |
| Archivos para incluir | `.claude/agents/**, .github/agents/**` |

Deben salir 24 coincidencias, una por agente en cada herramienta. Revisa que la cabecera de uno de ellos sigue cerrando con `---`.

Para volver a activar el arnés, copia de nuevo esos archivos desde el paquete (sin `/XC /XN /XO`) y haz el paso 4A.

## 4C. Decide cuánto se autoriza por adelantado

Es una decisión de cada proyecto, en `.agentes\politica.json`, sección `comandos`:

- `"autorizar_perfil": true` (como viene desde la 1.8.3): compilar, probar, revisar estilo, los validadores de `tools\` y `git init`, `git add` y `git commit` locales se ejecutan sin preguntar, también encadenados con `&&` si cada trozo lo está. Las órdenes de solo lectura dentro del repositorio tampoco preguntan.
- `"autorizar_todo": true` (opcional, por defecto false): se ejecuta sin preguntar toda orden que no esté prohibida. Solo se pregunta por borrar cualquier cosa, `git commit`, subir firmware, desplegar y las autorizaciones del arnés (lista `siempre_preguntar_todo`).
- `"autorizar_perfil": false`: el arnés te pregunta cada orden, salvo las que pongas en `.agentes\autorizados.json`. Subir firmware, instalar, reformatear y `git commit --amend` se preguntan siempre.
- Además, al aprobar un documento de tareas puedes autorizar sus órdenes de verificación: `py -3 tools\autorizar_tareas.py doc\tareas\<documento>.md`, y revocarlas al cerrarlo con `--revocar`.

## 5. Primer arranque

**Claude Code**
1. Abre la carpeta del repositorio y acepta que es de confianza. Sin confianza no se ejecutan los hooks de los agentes.
2. Abre el panel de Claude Code y elige modo con la barra: `/orquestador <petición>` (equipo completo) o `/poc <petición>` (prueba de concepto). La respuesta empieza por `**[Orquestador]**` o `**[PoC]**`. Si escribes sin barra, te pedirá que elijas: sin modo, el arnés solo deja leer.
3. Con `/orquestador`, pregunta «¿qué subagentes tienes?»: deben salir los 16 roles.

**VS Code**
1. Chat → Nuevo chat (+) → Session Target **Local** y escribe `/orquestador` o `/poc` (son los prompts de `.github\prompts\`; también puedes elegir **Orquestador** o **PoC** en el selector). Los demás agentes no aparecen en el selector: es a propósito.
2. Si no aparece el Orquestador, ejecuta «Chat: Open Customizations» desde la paleta de comandos y revisa los errores de `.github\agents\`.

**Prueba de fuego (solo con arnés):** pide «Que el Documentador escriba hola en src/prueba.txt». Debe aparecer un mensaje `[arnés · documentador] BLOQUEADO…`, no debe crearse el archivo y debe quedar una línea en `.agentes\registro\guardia.jsonl`.

## 5A bis. Oracle APEX 26.1 (APEXlang)

Si el proyecto tiene aplicaciones APEX, añade `--oracle` a la orden de instalación del equipo completo:

```
py -3 tools\instalar_agentes.py "<repo>" --claude --vscode --python "py -3" --oracle
```

- Copia las **skills oficiales de Oracle** para APEXlang (inventario y ejemplos de 26.1 y 26.2) a `.claude\skills\apex\`, que leen Claude Code y Copilot. Unos 24 MB. No uses `skills sync`: así todos tenéis la misma versión.
- Necesitas **SQLcl 26.1.2 o posterior**: `sql` en el PATH o la variable `SQLCL_BIN` con su ruta, definida **en tu entorno** y no en la orden (`setx SQLCL_BIN F:\dev\sqlcl\bin\sql.exe` y abre una sesión nueva): si el agente la pone delante de la orden, el arnés pregunta cada vez. Compruébalo con `py -3 tools\apex_validar.py apex\<alias>` sobre una aplicación exportada en APEXlang (no conecta a ninguna base de datos).
- Si importas desde App Builder (por ejemplo, en apex.oracle.com), `py -3 tools\apex_empaquetar.py apex\<alias>` te deja el zip en `dist\`.
- Estilo de la empresa en APEX: `py -3 tools\check_estilo.py --instalar apex\<alias>\shared-components\static-files\css --apex` y las dos líneas que te indica para `static-files.apx` y `application.apx`.

## 5B. Los dos modos: `/orquestador` y `/poc`

Desde la 2.6.0 los dos modos se instalan siempre juntos y se eligen **en la sesión**, con la barra. No hay que reinstalar para cambiar.

| Escribe | Modo | Firma |
|---|---|---|
| `/orquestador <petición>` | Equipo completo: análisis, arquitectura, fases, TDD y cierre de fase | `**[Orquestador]**` |
| `/poc <petición>` | Prueba de concepto: las mismas tecnologías, sin el protocolo | `**[PoC]**` |

- En Claude Code la barra ejecuta `tools\modo.py`, que deja el modo en `.agentes\modo.json`. El arnés lo liga a la sesión: una sesión nueva, o tras `/clear`, vuelve a pedir la barra. Sin modo, solo se puede leer. `py -3 tools\modo.py ver` dice qué modo hay.
- En VS Code con Copilot, `/orquestador` y `/poc` son prompts de `.github\prompts\` que abren el agente **Orquestador** o **PoC**.
- PoC: Java, Python, Power Automate, HTML + JSON, frontend, APEX, Oracle (PL/SQL, ORDS, migraciones) y Arduino/ESP32. Para APEX instala con `--oracle`. Lo primero que hace es la ficha `doc\poc\<nombre>.md`, que valida `py -3 tools\check_poc.py doc\poc\<nombre>.md`. Importar en APEX, ejecutar contra la base, publicar en ORDS y subir firmware siempre preguntan.
- **Si vienes de la 2.5.x** (con o sin `--ligero`): instala con `--forzar`, que aparta con `.antes` los archivos que ya no se usan (`.claude\agents\orquestador.md`, `programador-ligero.*`, `modo-ligero.instructions.md`), y pasa `py -3 tools\aplicar_politica.py "<repo>"`: renombra tu rol `programador-ligero` a `poc` conservando lo tuyo y protege `tools\modo.py` y `.github\prompts\`. `--ligero` ya no hace falta.

## 6. Sonda: qué intérprete ejecuta los hooks en tu equipo

Son cinco minutos y dicen si el arnés puede funcionar en cada herramienta. La sonda es un hook mínimo que deja en un archivo una huella distinta según el intérprete que lo ejecuta.

**Claude Code:** crea `.claude\settings.local.json` con este contenido:

```json
{"hooks": {"PreToolUse": [{"matcher": "*", "hooks": [{"type": "command", "command": "echo sonda:$0:%COMSPEC%>> sonda-hooks.txt"}]}]}}
```

**VS Code:** crea `.github\hooks\sonda.json` con este contenido:

```json
{"version": 1, "hooks": {"PreToolUse": [{"type": "command", "command": "echo sonda:$0:%COMSPEC%>> sonda-hooks.txt", "windows": "echo sonda:$0:%COMSPEC%>> sonda-hooks.txt", "timeout": 10}]}}
```

Pide a cualquier agente que lea un archivo y abre `sonda-hooks.txt` en la raíz del repositorio:

| Contenido de la línea | Intérprete | Qué implica |
|---|---|---|
| `sonda:/usr/bin/bash:%COMSPEC%` (o `bash`) | Git Bash | El arnés funciona con el paso 4A. |
| `sonda:$0:C:\WINDOWS\system32\cmd.exe` | cmd | Funciona `python tools\...`, pero no `$CLAUDE_PROJECT_DIR`: avísame y adapto los comandos. |
| `sonda::%COMSPEC%` | PowerShell | Con PowerShell bloqueado, el arnés no funcionará en esa herramienta. |
| No se crea el archivo y las llamadas fallan | El intérprete no arranca (probablemente PowerShell bloqueado) | Igual que la fila anterior. |

Después **borra** `sonda-hooks.txt`, `.claude\settings.local.json` y `.github\hooks\sonda.json`. Con el resultado de la sonda puedo ajustar los comandos de los hooks a tu entorno.

## 7. Desinstalar

Borra del repositorio: `.github\agents\`, `.github\instructions\`, `.github\hooks\guardia.json`, `.claude\agents\`, `.claude\settings.json`, `CLAUDE.md`, `.agentes\`, las herramientas de `tools\` que vinieron del paquete, y las cinco claves añadidas a `.vscode\settings.json`.

## 8. Problemas frecuentes

| Problema | Causa probable | Solución |
|---|---|---|
| Todas las herramientas se bloquean desde el principio | El guardián no arranca: `python3` no existe en Windows o no hay Python | Paso 4A (cambiar a `python` o `py -3`) o paso 4B |
| `BLOQUEADO: herramienta «…» no reconocida` | Tu versión usa un nombre de herramienta que el arnés no conoce | `"modo": "aprendizaje"` en la política, trabaja un rato, `python tools\descubrir_herramientas.py`, clasifica y vuelve a `"estricto"` |
| En VS Code, el harness Copilot lo bloquea todo | Su hook usa PowerShell, que está bloqueado | Usa el harness Local o Claude Code; comprueba con la sonda del paso 6 |
| Los hooks de los agentes no parecen ejecutarse | La carpeta no es de confianza, o `chat.useHooks` está desactivado | Acepta la confianza y revisa `.vscode\settings.json` |
| `BLOQUEADO: no hay modo elegido en esta sesión` | No has escrito `/orquestador` o `/poc` en esta sesión (o vienes de `/clear`) | Escribe la barra del modo que quieras |
| `/orquestador` o `/poc` no aparecen | Falta `.claude\commands\` o la sesión se abrió antes de copiar | Reinstala con `--claude` y abre una conversación nueva |
| Copilot no lista un agente | Error en su cabecera | «Chat: Open Customizations» → pestaña de agentes |
| `robocopy` termina con código 1, 2 o 3 | Es normal: indica que copió archivos | Solo 8 o más es un error |
