# Skill caveman (voz breve)

Copia sin cambios de la skill `caveman` del repositorio público **github.com/JuliusBrussee/caveman**. Es solo un `SKILL.md` de instrucciones de estilo: no ejecuta nada, no usa red ni MCP.

| Dato | Valor |
|---|---|
| Origen | https://github.com/JuliusBrussee/caveman (carpeta `skills/caveman/`) |
| Versión | `v4.0.1` · commit `d262ab3882952a59312ff3537cd86d894523c5ab` (2026-10-13) |
| Copiado | 2026-11-29 |
| Licencia | Apache 2.0 (`caveman/LICENSE` y `caveman/NOTICE`, copiados del repositorio) |
| Huella de `caveman/SKILL.md` | SHA-256 `415d43518f2b1a9498c15a445d4657117b129ee5e81b19454ce348439cc6672b` (la comprueba `revisar_paquete.py`) |

## Qué se ha traído y qué no

- **Sí:** `skills/caveman/SKILL.md` (la voz breve), con su licencia y su aviso.
- **No:**
  - el instalador (`install.ps1`, que tira de `npx` y fusiona JSON en tu configuración);
  - el servidor MCP (`caveman-shrink`), el proxy y el motor;
  - el resto de skills: `caveman-compress` reescribiría las instrucciones, que son la fuente única.

## Cómo se usa en el equipo

La regla está en `contrato.instructions.md`, en «Economía de contexto».
- **Los subagentes la usan siempre** en su texto libre: el que acompaña a la entrega y los avisos al Orquestador. Mantienen la ENTREGA en JSON tal cual.
- **El Orquestador** la usa en los encargos y en sus notas de seguimiento.
- **Lo que se guarda o lee Antonio va en prosa normal**, como dice la propia skill: documentos, código, comentarios, commits, actas, informes, preguntas al usuario, avisos de seguridad y acciones irreversibles.
- **Con Antonio, solo si la pide:** `/caveman` la activa en la conversación y «stop caveman» la quita.

## Cómo se instala

`py -3 tools\instalar_agentes.py "<proyecto>" --claude` la copia en `.claude/skills/caveman/`, que leen Claude Code y GitHub Copilot en VS Code. `--sin-caveman` la deja fuera.

## Cómo se actualiza

1. Descargar la etiqueta nueva de `github.com/JuliusBrussee/caveman` y sustituir `caveman/SKILL.md`, `LICENSE` y `NOTICE` **sin editarlos**.
2. Revisar que siga sin red, sin MCP y sin órdenes.
3. Apuntar aquí la versión, el commit y la huella nuevos.
4. Pasar `py -3 tools\revisar_paquete.py` y reinstalar con `--forzar`.
