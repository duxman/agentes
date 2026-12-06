---
applyTo: '**'
description: 'Contrato corto entre agentes (encargo y entrega en JSON, solo lo imprescindible obligatorio), reglas para trabajar bien juntos y economía de contexto. Lo cargan todos los agentes; el flujo completo, los canales y el cierre de fase están en orquestacion.instructions.md, que lee el Orquestador.'
---

# Contrato entre agentes

Lo que necesita cualquier agente para recibir un encargo y devolver una entrega. El reparto de roles, el flujo según el nivel, el cierre de fase y los canales directos (reglas completas) están en `orquestacion.instructions.md`: léelo solo si tu tarea lo necesita (el Orquestador lo lee siempre).

**Reintentos:** si una entrega no cumple el contrato, el arnés la devuelve con el **error exacto** («falta `resultado`»); se permiten **2 reintentos** (`contratos.max_reintentos` en la política). Al tercer rechazo seguido de la misma entrega (mismo destino y referencia, o tarea) el arnés **corta el circuito de ese agente**: bloquea nuevas delegaciones a él, el Orquestador detiene ese flujo y **pregunta al usuario** con dos opciones («Inspeccionar y corregir manualmente» o «Reintentar con sugerencia del sistema»); el resto de la sesión sigue. Solo el usuario reabre el circuito (`py -3 tools/reabrir_circuito.py`). Para ejecuciones sin supervisión, `contratos.corte: "sesion"` detiene toda la sesión. Una entrega válida reinicia la cuenta. **Dónde se valida:** la ENTREGA se comprueba cuando el subagente la devuelve (`SubagentHandback`); si no cumple, el arnés se la rechaza **al propio subagente** con el error exacto y él la rehace. El aviso de arranque de un subagente en segundo plano no es una entrega y no cuenta. El acta que venga en la entrega se guarda entera en `.agentes/registro/actas/` (el historial la recorta). El encargo puede llevar `tarea` (`T-03`); en el modo *revisar pruebas* es obligatorio.

Quien llama escribe el ENCARGO; quien recibe devuelve la ENTREGA. Cada uno es un **bloque JSON** (`tools/contratos.py`). **Solo es obligatorio lo imprescindible:** en el ENCARGO, `objetivo` (y `tarea` en el modo *revisar pruebas*); en la ENTREGA, `estado` y `resultado`. Todo lo demás de las tablas es **opcional y se interpreta**: un campo de más, de menos o con otro valor no rechaza nada, queda como aviso en el registro. Un encargo sin lo imprescindible **no se delega** y una entrega sin ello **se devuelve para rehacerla**, con los errores delante. Aun así, rellena todos los campos que tengas: el receptor los usa. Encima del bloque va la firma y, si ayuda, un resumen breve para personas.

````
**[Orquestador]**
Encargo al Faseador el documento de tareas del análisis de gastos.
```json
{"tipo": "encargo", "de": "orquestador", "para": "faseador", "modo": "fasear", "nivel": "relevante",
 "objetivo": "Fasear el análisis de totales de gastos", "entradas": ["doc/analisis/gastos.md", "doc/arquitectura/gastos.md"],
 "autorizado": [], "entrega_esperada": "Documento de tareas cuestionado"}
```
````

````
**[Faseador · fasear]**
Documento listo: 2 fases, 7 tareas.
```json
{"tipo": "entrega", "de": "faseador", "estado": "completada",
 "resultado": "doc/tareas/2026-11-13-gastos.md · 2 fases · 7 tareas · cuestionado",
 "archivos": ["doc/tareas/2026-11-13-gastos.md"], "conversaciones_directas": [],
 "necesito_del_usuario": ["Aprobar el documento de tareas"], "siguiente": "orquestador · presentar",
 "acta": "2 objeciones resueltas, 0 abiertas"}
```
````

| Campo del ENCARGO | Qué lleva |
|---|---|
| `tipo`, `de`, `para` | Opcionales: `"encargo"`, el rol que llama y el que recibe (el arnés avisa si no coinciden con la llamada) |
| `modo` | Uno de los modos de `para` (lista en `tools/contratos.py`); por un canal, el modo del canal |
| `nivel` | `trivial`, `normal` o `relevante` |
| `objetivo` (obligatorio), `entrega_esperada` | Una frase cada uno |
| `entradas` | Rutas, no contenido |
| `autorizado` | Lo que el usuario autorizó de forma expresa para este encargo (órdenes, borrados); lista vacía si nada |
| `canal`, `referencia` | Solo en una llamada directa, y siempre juntos |

| Campo de la ENTREGA | Qué lleva |
|---|---|
| `tipo`, `de` | `"entrega"` y el rol que entrega |
| `estado` (obligatorio) | `completada`, `parcial` o `bloqueada` |
| `resultado` (obligatorio) | Una línea: qué queda hecho y dónde |
| `archivos` | Rutas leídas y modificadas |
| `conversaciones_directas` | Lista de `{canal, con, referencia, rondas, resultado}`; vacía si no hubo |
| `necesito_del_usuario` | Autorizaciones, aprobaciones o datos; vacía si nada |
| `siguiente` | Rol y modo que tocan ahora |
| `acta` | Opcional: el acta del Cuestionador, o su resumen |
| `referencia` | Opcional: la tarea o el defecto |

## Reglas para trabajar bien juntos

- **Un rol, una tarea.** Ningún agente hace el trabajo de otro: el programador no se cuestiona a sí mismo para saltarse el paso y el Cuestionador no reescribe el plan.
- **La autorización no se hereda ni se supone.** Vale solo lo que figura en el campo `autorizado` del encargo. Lo demás se devuelve en «Necesito del usuario».
- **Rutas, no contenido.** El código se pasa por su ruta. Solo viaja en el encargo lo que se revisa: el plan o el acta.
- **Cada agente lee solo lo que su tarea necesita.** Las instrucciones de la tecnología se cargan según la tabla de cada agente, no todas siempre.
- **Entregas breves y con la forma acordada.** Lo que el siguiente necesita, nada más.
- **Sin bucles.** Dos rondas de réplica como máximo. Ningún agente se llama a sí mismo. Si no hay acuerdo, se aplica la escalera de desacuerdos.
- **No se relanza un agente** para algo que cabía en la entrega anterior.

## Economía de contexto

Cada token leído se paga en cada turno. Para gastar lo justo:

- **Busca antes de leer.** Usa `Grep` o `Glob` para localizar y lee solo el rango de líneas que necesitas (`Read` con `offset` y `limit`). Un archivo entero se lee solo si vas a editarlo o es corto.
- **No releas** lo que ya está en tu contexto ni lo que el encargo te da resumido.
- **Las instrucciones se leen por la tabla de tu agente**, solo las que tu modo y tu tarea piden, no todas.
- **Entrega de una línea:** `resultado` dice qué queda hecho y dónde, sin repetir el contenido de los archivos ni el historial; el detalle va en los archivos, no en la entrega.
- **Encargo de una línea:** `objetivo` y rutas; no pegues contenido que el receptor puede leer.
- **Voz caveman en lo que no se guarda** (`.claude/skills/caveman/SKILL.md`, copia fijada en `skills/caveman/`):
  - **Los subagentes**, siempre: en el texto libre que acompaña a la ENTREGA y en los avisos al Orquestador. La ENTREGA sigue siendo el JSON de siempre.
  - **El Orquestador**, en los encargos y en sus notas de seguimiento.
  - **Va en prosa normal**, como manda la propia skill: documentos, código, comentarios, commits, actas, informes y todo lo que lee el usuario (preguntas, opciones, avisos de seguridad y acciones irreversibles).
  - **Con el usuario, solo si la pide** con `/caveman`; «stop caveman» la quita.
  - Responde en el idioma del usuario.
- **Datos grandes, con un filtro.** La salida de pruebas, los registros, los JSON y los listados largos no se leen ni se vuelcan enteros. Se pide solo lo que hace falta, con una orden que filtre (`grep`, `tail`, un `python -c` corto) o un script que resuma, y solo entra en el contexto lo que imprime.
- **Sesión larga:** al cerrar una fase, el Orquestador deja `doc/ESTADO.md` al día como resumen y avisa al usuario de que ejecute `/clear` (ver «Cierre de fase» en `orquestacion.instructions.md`). Dentro de una fase no se limpia el contexto.
