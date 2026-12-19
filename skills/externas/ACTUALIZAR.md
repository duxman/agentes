# Skills de terceros: qué hay y cómo se actualizan

Estas skills son **instrucciones de otras personas** que tus agentes van a seguir. Por eso se copian al repositorio con su origen y su commit (`<grupo>/ORIGEN.md`) y su licencia, y se actualizan **a propósito**, leyendo el cambio antes de aceptarlo. Ninguna se ejecuta al copiarla.

| Grupo | Origen | Licencia | ¿Oficial? | Se instala con |
|---|---|---|---|---|
| `angular` (2) | github.com/angular/skills | MIT | Sí (Angular) | `--frontend` |
| `react` (3) | github.com/vercel-labs/agent-skills | MIT | No hay del equipo de React; es de Vercel Labs | `--frontend` |
| `perl` (3) | github.com/affaan-m/everything-claude-code | MIT | No hay oficial | `--perl` |
| `php` (1) | github.com/asyrafhussin/agent-skills | MIT | No hay oficial | `--php` |
| `mysql` (1) | github.com/planetscale/database-skills | MIT | Del proveedor PlanetScale, no de Oracle | `--php` |
| `salesforce` (275) | github.com/forcedotcom/sf-skills | Apache-2.0 | Sí (Salesforce) | `--salesforce` (23 del núcleo) o `--salesforce --skills-todas` (las 275) |

Las de Salesforce son 68 MB; por eso por defecto solo se instala el núcleo (la lista `nucleo` de `FUENTES.json`): cada skill instalada carga su descripción en el contexto del agente y 275 la llenan.

## Actualizar el paquete (lo normal)

En la carpeta del paquete, con git y acceso a github.com:

```
python actualizar_skills.py --comprobar          # dice si hay versión nueva; no cambia nada
python actualizar_skills.py --solo salesforce    # actualiza un grupo (angular, react, perl, php, mysql, salesforce)
python actualizar_skills.py                      # actualiza todos
git diff                                         # LEER el cambio: son instrucciones que seguirán tus agentes
python -m unittest discover -s pruebas           # pasar las pruebas
git add skills/externas && git commit            # solo si lo aceptas
```

El script copia archivos, sustituye la carpeta del grupo entera y reescribe su `ORIGEN.md`. Lo que se haya quitado en el origen se quita aquí (la lista sale en pantalla, y git lo recoge). Si una skill del núcleo desaparece del origen, el script avisa y no copia: se corrige `FUENTES.json`.

## Llevar el cambio a los proyectos

Los proyectos tienen su propia copia en `.claude/skills/`. Tras actualizar el paquete, en cada proyecto:

```
python instalar.py <proyecto> --salesforce       # (o la tecnología que toque) sustituye lo que instaló antes y no hayas tocado
python instalar.py <proyecto> --salesforce --forzar   # si modificaste una skill a mano: guarda copia .antes
```

Con la instalación global o el plugin, se regeneran con `instalar_global.py` o `crear_plugin.py` (ver `README.md`).

## Vías oficiales, sin el paquete

Solo si prefieres no usar la copia del repositorio. Descargan código de un tercero: lee cada `SKILL.md` antes.

| Qué | Cómo |
|---|---|
| Salesforce, plugin completo | `claude plugin install salesforce-development@claude-plugins-official` |
| Salesforce, solo skills | `npx skills add forcedotcom/sf-skills` (Node.js 22.20 o posterior) |
| Angular | `npx skills add https://github.com/angular/skills` |
| React | `npx skills add vercel-labs/agent-skills` |
| Perl | `npx skills add affaan-m/everything-claude-code --skill perl-patterns` (y `perl-testing`, `perl-security`) |
| PHP | `npx skills add asyrafhussin/agent-skills --skill php-best-practices` |
| MySQL | `npx skills add planetscale/database-skills --skill mysql` |

Para volver a traer una versión nueva por esta vía se repite el mismo `npx skills add …`. No se ha probado aquí cuándo una vía u otra sustituye o duplica una skill que ya estaba instalada: si usas el paquete, no mezcles las dos en el mismo proyecto.

## VS Code y GitHub Copilot

- **VS Code con Copilot lee las skills de `.claude/skills/` del proyecto** (también las de `.github/skills/` y `.agents/skills/`; las personales, de `~/.claude/skills/`), así que lo que instala este paquete las ve sin copiarlas a otro sitio. Fuente: code.visualstudio.com/docs/agents/reference/agent-skills-reference.
- Cada skill se activa cuando la petición se parece a su descripción, igual que en Claude Code.
- Lo que **no** viaja a Copilot: los agentes (`.claude/agents/`), los hooks y las órdenes `/orquestador`, `/poc` y `/express` son de Claude Code. En un proyecto donde se use Copilot sin Claude Code, las reglas de `.claude/rules/` se pueden leer a mano o enlazar desde `.github/copilot-instructions.md`, pero ese archivo no lo genera este paquete y no se ha probado.
- Para quien use solo Copilot, las skills sueltas se pueden copiar a `.github/skills/<nombre>/` (carpeta entera, con su `LICENSE`).
