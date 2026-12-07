# Skills de Salesforce (de terceros)

Copia sin cambios de tres skills para Claude Code: Apex, CLI `sf` y Lightning Web Components.

| Dato | Valor |
|---|---|
| Origen | Paquete `claude-sf-skills-main` que entregó el usuario. Su README no dice la dirección del repositorio. |
| Copiado | 2026-12-07 |
| Licencia | MIT (`LICENSE`, copiada del paquete original: «Salesforce Claude Code Skills Contributors», 2025) |

## Qué hay

- `sf-apex-development/`: estilo de Apex, pruebas, operaciones masivas, patrones y antipatrones.
- `sf-cli-deployment/`: despliegue durante el desarrollo con la CLI `sf`.
- `sf-lwc-development/`: componentes base `lightning-*`, SLDS, patrones, antipatrones y catálogo de componentes.

## Cómo se instala

`python instalar.py <proyecto> --salesforce` copia cada carpeta a `.claude/skills/` del proyecto, con la licencia dentro.

No hacen falta para trabajar: lo obligatorio está en `plantilla/.claude/rules/salesforce.md`, que se instala siempre. Las skills son material de consulta (ejemplos y catálogo).

## Dónde manda la regla del equipo y no la skill

Las skills son de 2025 y están en inglés. Donde digan otra cosa, manda `.claude/rules/salesforce.md`:

| La skill dice | En este equipo |
|---|---|
| `if:true` / `if:false` en las plantillas LWC | `lwc:if`, `lwc:elseif` y `lwc:else`: las otras están en desuso según la documentación oficial. |
| `System.assertEquals` y similares en los ejemplos | La clase `Assert` (`Assert.areEqual`, `Assert.isTrue`, `Assert.fail`), con mensaje. |
| Desplegar es parte normal del desarrollo, a cualquier organización | Sin preguntar, solo a la organización de **desarrollo** (scratch o sandbox de desarrollo). Producción la despliega el usuario. |
| Guía de estilo NimbleUser | Vale mientras no contradiga el código existente ni la regla del equipo. |

## Cómo se actualiza

1. Sustituir las tres carpetas por las del paquete nuevo, **sin editarlas** (mantener `LICENSE`).
2. Apuntar aquí la fecha y revisar la tabla de diferencias.
