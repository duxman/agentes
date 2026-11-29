# Modo express (`/express`) · 2.9.0

Es el equipo completo con el Orquestador, **de principio a fin y sin parar**. Primero planifica con todo el flujo. Después eliges qué tareas se hacen, y se ejecutan sin preguntar. El único freno es el `git push`, que lo haces tú. Al terminar deja un informe con todo lo cambiado.

No es un modo nuevo: es `/orquestador` con otra regla de paradas, y la impone `tools/express.py`, que es el hook de la sesión. Express no rebaja ninguna regla de calidad ni de seguridad.

## Uso

| Escribes | Pasa |
|---|---|
| `/express <petición>` | **Planificación.** Arnés normal: puede preguntarte. Pasa por el analista, el Cuestionador, el **comité siempre**, el diseño, el modelo de datos si aplica, el Faseador (todas las tareas) y el plan de pruebas del Probador. Al parar, valida el documento con `check_tareas.py` y genera `doc/tareas/seleccion-express.md` |
| `/express hacer T-01 T-03` · `hacer todas` · `hacer todas menos T-04` · `hacer` (las marcadas con `[x]`) | **Ejecución sin parar**, solo de esas tareas. Si no has planificado con express, usa el documento de tareas que ya existe |
| … `forzar` | Ejecuta aunque la planificación no pasara por todos (el informe lo marca) |
| `continúa` · `sigue` | Reanuda con la misma selección, también en otra sesión |
| `/express fin` · `/orquestador` · `/poc` | Sale de express |
| `python tools/express.py informe` · `estado` | Informe o estado a mano |

## Lo que ya existe no se repite

Express cuenta como hecho lo que ya generó `/orquestador`, `/poc` o un express anterior:

| Paso | Lo da por hecho si existe |
|---|---|
| Analista funcional | `doc/analisis/*.md` |
| Cuestionador | un análisis o una arquitectura en estado `cuestionado`, `aprobado` o `vigente`, o actas en `.agentes/registro/actas/` |
| Comité | `doc/comite/<tema>/voz-*.md` y `acta-comite.md` |
| Ingeniero de diseño | `doc/arquitectura/*.md` |
| Faseador | el documento de `doc/tareas/` (si no hay uno nuevo, el más reciente) |
| Probador (plan) | `doc/pruebas/**/plan.md` |
| Probador en una tarea | el rojo registrado por `tdd.py` (`doc/pruebas/unitarias/<documento>/T-nn.json`); con verde, también el programador |

Al planificar, el hook le dice al Orquestador qué hay y qué falta, y que no lo repita. Si la petición cambia algo, lo actualiza sobre el documento existente, nunca desde cero. Las tareas ya «hecha» no salen en la selección. Si hay una PoC en `doc/poc/`, es el punto de partida y su código se conserva.

**Atajo:** si ya planificaste con `/orquestador`, `/express hacer todas` (o con los ID que quieras) trabaja directamente sobre ese documento de tareas, sin volver a planificar. El informe dice qué se reutilizó.

## El flujo se comprueba, no se confía

Express anota cada subagente que **termina** (PostToolUse de `Agent`/`Task`) y lo cruza con el documento de tareas:

| Momento | Exige | Si falta |
|---|---|---|
| `/express hacer` | Planificación con `analista-funcional`, `cuestionador-tecnico`, `comite-voz`, `comite-presidente`, `ingeniero-diseno`, `faseador` y `probador-funcional`, y documento de tareas sin errores | No ejecuta y dice qué falta |
| `gestor_tareas.py estado … --estado hecha` | Tarea elegida. Si la ficha dice «Pruebas: tdd»: `probador-funcional` **y después** el programador, desde la tarea anterior | Rechaza el cierre. Con el orden al revés, la tarea vuelve a empezar de cero |
| `python tools/express.py fase-cerrada F<n>` | Sus tareas elegidas hechas, bloqueadas o descartadas en el documento, y después `cuestionador-tecnico`, `probador-funcional` y `documentador` | Rechaza el cierre |
| `EXPRESS-TERMINADO` | Todas las tareas elegidas terminadas y todas sus fases cerradas | No deja parar |

Además siguen mandando las comprobaciones de siempre: `gestor_tareas.py` no deja una tarea «hecha» con criterios sin marcar, y `check_tareas.py` exige el rojo y el verde de `tdd.py`.

## Durante la ejecución

| Situación | Resultado |
|---|---|
| El guardián **pregunta** | Se autoriza y queda anotado, **salvo** que choque con `permissions.deny` de `.claude/settings.json` (`curl`, `wget`, `.env`…): eso se deniega |
| El guardián **prohíbe** | Sigue prohibido. El agente recibe el motivo y sigue con otra cosa |
| `git push`, en cualquier forma | Se bloquea siempre. El agente sigue si le quedan tareas |
| `AskUserQuestion` | Se rechaza. El agente decide y lo anota con `[DECISION-EXPRESS]` |
| El agente intenta parar | No le deja, salvo que haya terminado (o que llegue al límite de seguridad de 100 paradas evitadas) |
| Comité o decisión automática | Comité: la opción más conservadora. Decisiones: se registran con `decision_auto.py` como siempre y quedan **por ratificar por ti**. Lo irreversible no se toma |
| Fase entregable, decisiones pendientes o tareas no elegidas | La fase se cierra en express, pero **queda abierta en el documento** para que la cierres tú |

**Informe:** `doc/revision/informe-express-<fecha>.md`. Trae:
- las tareas, con su estado y los pasos comprobados;
- el flujo seguido y los cierres que rechazó el arnés;
- **lo que es tuyo**: decisiones sin ratificar, fases abiertas, lo que queda sin commitear y los commits por subir;
- los archivos cambiados y los commits;
- las decisiones tomadas por defecto;
- los bloqueos;
- lo que se autorizó sin preguntar.

## Configuración

Por defecto no hace falta ninguna: el estado vive en `.agentes/express/`, que es zona protegida y conviene meter en `.gitignore`. Si quieres cambiar algo, crea `.agentes/express/config.json`:

```json
{ "max_vueltas": 100, "comite": "siempre", "roles": { "probador": "^probador-funcional$" } }
```

- `max_vueltas`: número de paradas evitadas antes de cortar (`0` = sin límite).
- `comite`: `"siempre"` (por defecto) o `"segun_reglas"`.
- `roles`: qué subagente cuenta como cada paso.
- `plan_requiere` y `fase_requiere`: qué pasos se exigen al planificar y al cerrar cada fase.

## Límites

- Express comprueba **que cada subagente terminó y en qué orden**, no la calidad de lo que hizo. La calidad la siguen poniendo el guardián, `tdd.py` y los `check_*.py`.
- Solo Claude Code. VS Code con Copilot no tiene los hooks de parada ni de prompt.
- Cada llamada paga unos 25 ms más (medido en Linux), porque express envuelve al guardián en el mismo proceso.
- **No probado en Claude Code real:**
  - que `UserPromptSubmit` reciba `/express …` tal cual (si llega el comando expandido, se lee la línea «Orden express:»);
  - el hook `PermissionRequest`;
  - el campo `subagent_type` en PostToolUse.
- **No usar en la prueba comparativa** del `PLAN-ESTABILIZACION.md`: cambia cuándo se para el Orquestador.
