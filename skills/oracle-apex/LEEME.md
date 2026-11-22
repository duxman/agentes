# Skills oficiales de Oracle para APEXlang

Copia sin cambios de la carpeta `apex/` del repositorio público de Oracle **github.com/oracle/skills**.

| Dato | Valor |
|---|---|
| Origen | https://github.com/oracle/skills (carpeta `apex/`) |
| Commit | `a1b574010841e9141dfeaa210d97c0f2cad5bf8d` (2026-11-18) |
| Copiado | 2026-11-22 |
| Licencia | Universal Permissive License 1.0 (`apex/LICENSE.txt`, copiada del repositorio de Oracle) |
| Versiones | 26.1 (la del proyecto) y 26.2 (para la actualización): inventario y ejemplos de cada una; `apexlang-router`, `apexlang-compile` y `apexlang-deploy` son comunes |

## Qué hay

- `apex/SKILL.md` y `apex/apexlang-router/`: eligen la versión por `mmdVersion` de `.apex/apexlang.json`. En este equipo, si no se sabe, manda **26.1** (`oracle-apex.instructions.md`), no la 26.2 que propone el router.
- `apex/apexlang-26-1-inventory/` y `apex/apexlang-26-2-inventory/`: cada componente de APEXlang con sus propiedades y valores válidos.
- `apex/apexlang-26-1-example-applications/` y `apex/apexlang-26-2-example-applications/`: aplicaciones completas de ejemplo en `.apx`.
- `apex/apexlang-compile/` y `apex/apexlang-deploy/`: sus scripts son de **bash** y no funcionan con `cmd`. En Windows se valida con `py -3 tools/apex_validar.py apex/<alias>`; importar es desplegar y se pregunta siempre.

## Cómo se instala

`py -3 tools\instalar_agentes.py "<proyecto>" --claude --vscode --oracle` copia `apex/` a `.claude/skills/apex/` del proyecto. Esa carpeta la leen Claude Code y GitHub Copilot en VS Code. No se usa `skills sync` de SQLcl: así todos los equipos tienen la misma versión, la del paquete.

## Cómo se actualiza

1. Clonar o descargar `github.com/oracle/skills` y sustituir `skills/oracle-apex/apex/` por su carpeta `apex/` **sin editarla** (mantener `LICENSE.txt`).
2. Apuntar aquí el commit y la fecha nuevos.
3. Pasar `py -3 tools\revisar_paquete.py` y reinstalar en los proyectos con `--oracle --forzar`.
