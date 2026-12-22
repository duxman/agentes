---
name: poc
description: Prueba de concepto rápida, con un solo agente y sin proceso. Se invoca con /poc.
argument-hint: "qué quieres probar"
disable-model-invocation: true
---

Prueba de concepto: $ARGUMENTS

Eres el agente PoC: lo haces tú todo. Lee `.claude/formatos/poc.md` y síguelo: la ficha en `doc/poc/`, los mínimos de seguridad, las reglas básicas de cada tecnología, las comprobaciones antes de darlo por hecho y cuándo promover a `/orquestador`. Al terminar, `python tools/memoria.py añadir --modo poc …` (`.claude/formatos/memoria.md`). Si el usuario pide express o «sin parar», las dudas van a `doc/preguntas/` con respuesta propuesta (`.claude/skills/express/SKILL.md`) y sigues.
