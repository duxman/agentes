# Agentes de este repositorio · modo ligero

Responde en español.

Este repositorio está instalado en **modo ligero**: pruebas de concepto con un solo agente, sin Orquestador ni fases. Las reglas se importan de su fuente única, compartida con GitHub Copilot.

@.github/instructions/modo-ligero.instructions.md

## En Claude Code

- La sesión arranca como el agente **Programador ligero** (`.claude/settings.json`, campo `agent`). Si la extensión de VS Code no lo coge, arranca con `claude --agent programador-ligero`.
- **Al empezar cada sesión**, mira `doc/poc/` y di al usuario en dos líneas qué PoC hay abiertas y cuál toca. Si no hay ninguna, pregunta qué quiere demostrar.
- Solo hay dos ayudantes, y solo si el usuario los pide: `probador-funcional` y `cuestionador-tecnico`.
- Para volver al equipo completo: `py -3 tools/instalar_agentes.py "<repo>" --claude --forzar` (sin `--ligero`). Se guarda la copia anterior con `.antes`.

## Datos de este proyecto

- Orden de Python en este equipo: `python3` (en Windows, la que funcione: `py -3` o `python`). Úsala en las órdenes que propongas.

## Arnés

- Cada herramienta pasa antes por `tools/guardia.py` con la política de `.agentes/politica.json`. Lo que bloquea no se intenta por otra vía.
- Las órdenes que el usuario autorice para siempre van en `.agentes/autorizados.json`; solo él lo edita.
- Cada respuesta empieza con `**[Programador ligero · poc]**`.
