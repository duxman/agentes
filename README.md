# Equipo de agentes · paquete 2.4.0 (2026-11-22)

Equipo de agentes de IA para desarrollar Java, Python y firmware Arduino de forma determinista, con un arnés que hace cumplir las reglas. Funciona en Claude Code y en VS Code (harness Local y harness Copilot). El equipo tiene diecisiete agentes (con el Analista funcional, el Diseñador de interfaz, los programadores de frontend y Power Automate y el comité de decisión). Para pedir algo nuevo, rellena `ejemplos/plantilla-peticion.md`.

Para **pruebas de concepto** hay un **modo ligero**: un solo agente (Programador ligero), sin Orquestador, fases ni comité, con Java, Python, Power Automate y HTML + JSON. Se instala con `--claude --ligero` y sus reglas están en `copilot/instructions/modo-ligero.instructions.md`.

## Empezar en un minuto

```
python tools/revisar_paquete.py                                   # revisión automática: 24 comprobaciones
python tools/instalar_agentes.py <repositorio> --vscode --claude  # instalar en un repositorio (sin Python: INSTALACION-MANUAL.md)
python tools/instalar_agentes.py <repositorio> --claude --ligero   # modo ligero para pruebas de concepto
```

## Documentos

| Archivo | Para qué |
|---|---|
| `INSTALACION-MANUAL.md` | **Instalación a mano en Windows** con cmd, sin PowerShell; con o sin Python; sonda para saber qué intérprete ejecuta los hooks. |
| `GUIA-REVISION.md` | Qué hay, cómo encaja y cómo revisarlo desde fuera, paso a paso, con plantilla de informe. |
| `VSCODE-LOCAL.md` | Instalación, verificación y uso en VS Code; paso del harness Local al Copilot. |
| `RESUMEN.md` | Estado final, decisiones vigentes, pendientes y cómo retomar. |
| `VERIFICACION-ENTORNO-REAL.md` | Lista de comprobación en Windows nativo y **resultados de la primera sesión real** (2026-11-14). |
| `GUIA-MOVIL-NUBE.md` | Uso desde el móvil y en la nube: repositorio de GitHub, hooks con `python3`, primera sesión y límites. |
| `anexos-otro-chat/` | Las dos guías del chat «Instrucciones para orquestador y agentes» y `DIFERENCIAS.md` con lo que cambia o falta respecto a este paquete. |
| `REESTRUCTURACION.md` | Historial de las fases de construcción (1 a 27) y el porqué de cada decisión. |

## Carpetas

`copilot/` (agentes, instrucciones y hooks → `.github/`) · `claude-code/` (Claude Code → raíz) · `raiz/` (política del arnés y ajustes de VS Code → raíz) · `tools/` (herramientas) · `claude/` (skills del chat de Claude) · `ejemplos/` (documentos de ejemplo usados por las pruebas) · `estilo/` (temas corporativos: HTML, Bootstrap y APEX) · `skills/oracle-apex/` (skills oficiales de Oracle para APEXlang, se instalan con `--oracle`).
