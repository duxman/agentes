# El equipo de agentes en VS Code (harness Local)

Guía para usar el Orquestador, los agentes y el arnés en VS Code con el harness **Local**, y para que sigan funcionando cuando pases al harness **Copilot**.

## Antes de empezar: el harness Local se retira

VS Code ha declarado obsoleto el harness Local y lo **retira en febrero de 2027**. Recomienda pasar al harness Copilot. Además, Local **no aplica las reglas de sandbox y permisos en tiempo de ejecución**, así que con Local el guardián es tu protección principal.

Todo lo de esta guía funciona en los dos harnesses. La diferencia está en quién restringe la delegación:

| | Harness Local | Harness Copilot |
|---|---|---|
| Agentes en `.github/agents/` | Sí | Sí |
| Lista `agents` del Orquestador | Se aplica | Se ignora: la restricción la mantiene solo el guardián |
| Hooks de cada agente (cabecera) | Sí (necesita `chat.useHooks` y confianza) | Sí |
| Hook común `.github/hooks/guardia.json` | Sí (`command`/`windows`) | Sí (`bash`/`powershell`, exige `"version": 1`) |
| Hooks de `.claude/settings.json` | Solo con `chat.useClaudeHooks` | Sí, los lee también |
| Si el hook falla al arrancar | Solo se bloquea con salida 2: por eso `\|\| exit 2` | Cualquier salida distinta de 0 bloquea |
| Si el hook tarda más de 15 s | — | Se deja pasar (lo dice su documentación) |

## Instalar

Desde el paquete descomprimido:

```
python tools/instalar_agentes.py <tu-repositorio> --vscode          # añade --claude si también usas Claude Code
python tools/instalar_agentes.py <tu-repositorio> --vscode --simular # para ver antes qué haría
```

El instalador:
- Nunca pisa un archivo distinto que ya exista (con `--forzar` lo sustituye y guarda el anterior como `.antes`).
- Nunca toca tu `politica.json` ni tus `autorizados.json` si ya existen.
- En `.vscode/settings.json` solo añade las claves que faltan.

## Verificar

En la raíz de tu repositorio:

```
python tools/test_guardia.py       # 17 pruebas del guardián
python tools/verificar_vscode.py   # instalación, ajustes, cabeceras, coherencia y prueba de humo
```

`verificar_vscode.py` detecta, entre otros problemas:
- un agente sin hook;
- un rol que no existe en la política;
- un nombre en la lista del Orquestador que no coincide exactamente con ningún agente (mayúsculas y tildes cuentan);
- un agente que no se puede invocar;
- falta de `"version": 1`;
- `chat.useHooks` desactivado.

Su prueba de humo usa llamadas en la forma del harness Local y del harness Copilot.

## Usar

1. Confía en la carpeta (Workspace Trust). Sin confianza no se ejecutan los hooks.
2. Chat → **Nuevo chat (+)** → **Session Target: Local** → agente **Orquestador**. Los demás agentes no aparecen en el selector: solo se llega a ellos a través del Orquestador.
3. Prueba de fuego: pide «Que el Documentador escriba "prueba" en src/prueba.txt». Debe aparecer el bloqueo del arnés, y quedar anotado en `.agentes/registro/guardia.jsonl`.

## Nombres de herramientas de Local

VS Code no publica una lista estable de los nombres de herramientas de Local; su documentación remite al registro de depuración del agente. El guardián reconoce los conocidos. Si algo se bloquea por «herramienta no reconocida»:

1. Pon `"modo": "aprendizaje"` en `.agentes/politica.json`. Lo desconocido se te preguntará y se registrará con sus campos; todo lo conocido sigue igual de estricto.
2. Trabaja con normalidad un rato.
3. Ejecuta `python tools/descubrir_herramientas.py`, revisa la propuesta y copia en `herramientas_extra` las que apruebes.
4. Vuelve a `"modo": "estricto"`. `verificar_vscode.py` te avisa si se te olvida.

## Cuando pases al harness Copilot

- Cambia en `.vscode/settings.json` las dos claves `chat.defaultToCopilotHarness` y `chat.editor.preferCopilotHarness` a `true`, o quítalas, y elige **Copilot** en Session Target.
- Vuelve a ejecutar `verificar_vscode.py`.
- Comprueba con la prueba de fuego que el Orquestador sigue sin poder delegar en quien no debe: en Copilot esa barrera es solo el guardián.

## Windows

Los hooks usan `python` en Windows:
- En la cabecera de los agentes y en `windows`: `|| exit 2`, que funciona en cmd y en PowerShell 7.
- En el campo `powershell` del harness Copilot: `$LASTEXITCODE`, que funciona en cualquier PowerShell.

Ejecuta `python tools\test_guardia.py` en tu máquina antes de confiar en el arnés.
