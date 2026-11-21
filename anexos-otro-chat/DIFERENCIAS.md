# Diferencias entre los documentos del otro chat y este paquete

Los dos documentos de esta carpeta se escribieron en el chat «Instrucciones para orquestador y agentes» mientras este paquete se construía en paralelo. Varias cosas han cambiado desde entonces, y otras se describen allí pero **no están implementadas aquí**. Para probar el paquete, la referencia es `INSTALACION-MANUAL.md` y `GUIA-REVISION.md`.

## Superado: ya no aplica

| Tema | Documentos del otro chat | Este paquete |
|---|---|---|
| Instalación manual | Copia agentes, instrucciones y Claude Code | Además hay que copiar `.agentes/`, `tools/`, `.github/hooks/` y `.vscode/`. Sin ellos, el guardián lo bloquea todo. |
| Script `configurar-vscode.ps1` / `.sh` | Instalación en un paso | No incluido. Se usa `tools/instalar_agentes.py` (requiere Python) o la instalación manual. Además, en tu empresa PowerShell está bloqueado. |
| Arnés | «Pendiente de construir» | Construido: `tools/guardia.py` con la política `.agentes/politica.json`. |
| Orquestador | «La conversación principal de Claude Code» | Un agente propio: la sesión arranca con él (`"agent": "orquestador"`). |
| Copilot | «El relevo lo haces tú; no se invocan solos» | Los agentes se llaman entre sí; el Orquestador es el único visible. |
| Agentes por construir | Faseador, Ingeniero inverso, Probador, Documentador, Programador Python | Construidos. |
| Versión de VS Code | 1.94 o posterior | Los hooks por agente necesitan una versión de 2026 (1.111 o posterior). |

## Diseñado allí, no implementado aquí

Estas reglas son buenas candidatas para la siguiente versión del arnés:

| Regla del otro diseño | Situación en este paquete |
|---|---|
| Análisis, tareas y estado en JSON con esquema (`analisis.json`, `tareas.json`, `estado.json`) y validador que obliga a reintentar | Documentos en Markdown con formato fijo y validadores (`check_tareas.py`, `check_diseno.py`, `check_manual.py`); ENCARGO y ENTREGA son texto con forma fija, sin validador. |
| Fase 2 «Arquitectura y diseño»: interfaces vacías que compilan y `doc/diseno.md` | No hay una fase propia: el programador hace un plan, y el diseño del código existente es del Ingeniero inverso. |
| Tests escritos por el Faseador en rojo antes de implementar (TDD) | El programador escribe la prueba unitaria en la misma tarea. |
| **Tests intocables**: rechazo si el programador modifica o borra tests | No implementado. |
| **Cambios pequeños**: rechazo automático por encima de 3 archivos o unas 300 líneas | Solo orientativo (unos 5 archivos y 200 líneas) en el test de atomicidad; nada lo comprueba. |
| **Tres intentos**: parar y escalar tras tres fallos de la misma tarea | No implementado. |
| `doc/perfil.json` con los comandos de cada puerta por lenguaje | No existe; los comandos los proponen los programadores según sus instrucciones. |
| Programador C# | No existe. |
