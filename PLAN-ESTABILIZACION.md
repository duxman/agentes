# Plan de estabilización del enjambre (v2.8.0)

**Fecha:** 2026-11-22 · **Estado:** aprobado, pendiente de ejecutar en el entorno real (Windows, `cmd`, `py -3`)
**Objetivo:** comprobar con datos que la arquitectura funciona y compensa, quitar la deuda documental y decidir qué se poda **antes** de añadir nada nuevo.

> Nota: este repositorio está en la **2.6.0**; la 2.7.0 (acceso de empresa) y la 2.8.0 (Experto en bases de datos) están en la copia local y se subirán aparte. El plan se refiere a la 2.8.0.

---

## 1. Diagnóstico

| # | Punto | Riesgo | Prioridad |
|---|---|---|---|
| D1 | Más funciones que verificación: de la 2.2 a la 2.8 en unos dos días. Sin probar: harness Copilot, `cmd` con `py -3`, latencia en Windows, tokens reales, comité real, ciclo TDD completo, `/poc` real, APEXlang y Experto en bases de datos. | Alto | 1 |
| D2 | Coste: 18 roles y unos 10 pasos en `/orquestador` (6 fases). Sin `medir_tokens.py` con datos no se sabe si compensa frente a `/poc` (que, además, no da las mismas garantías ni trazabilidad). | Alto | 1 |
| D3 | `SubagentHandback`: la validación de la ENTREGA depende de que el evento traiga el texto completo, y no está comprobado. | Alto (punto único de fallo) | 1 |
| D4 | Contradicciones documentales: `HISTORIAL-PROYECTO.md` (1.9.0-home, 7 canales, sin Frontend, Diseñador de interfaz ni Experto en bases de datos), `RESUMEN.md` (2.8.0, 8 canales), «Cómo retomar» apunta a la 2.4.0, Claude Docs sigue en la 1.5.0 y GitHub en la 2.6.0. | Medio | 2 |
| D5 | Garantías rebajadas por fluidez (`autorizar_todo`, `acceptEdits`, zonas rebajadas, contratos mínimos). Órdenes analizadas por texto: protege del descuido, no de un agente que ofusque. DDL leído con expresiones regulares. | Medio (aceptado y documentado) | 3 |
| D6 | `--rol` declarado por el agente en `gestor_tareas.py` y `decision_auto.py`. El guardián **ya comprueba** que coincide con el agente que llama, así que el margen que queda es pequeño. | Bajo | 4 |

---

## 2. Plan de acción

### 2.1 Congelación (inmediato)
- No se añaden roles, canales, tecnologías ni modos hasta cerrar la prueba real (§3).
- **Sí se permite:** corregir fallos que salgan del uso real y los cambios de diagnóstico que necesite la prueba (por ejemplo, el volcado temporal de `SubagentHandback`).

### 2.2 Documentación
- `RESUMEN.md` = fotografía del estado vigente y mapa de arquitectura. `HISTORIAL-PROYECTO.md` = bitácora cronológica (nombra versiones antiguas a propósito).
- Actualizar en `HISTORIAL-PROYECTO.md` la cabecera, la tabla de roles (18) y los canales (8). Corregir «Cómo retomar» de `RESUMEN.md` (no la 2.4.0). Rehacer o archivar los documentos de Claude Docs (1.5.0). Subir la 2.7.0 y la 2.8.0 a GitHub.
- `revisar_paquete.py`: comprobación nueva que cruza **solo campos de cabecera** (versión vigente, número de roles, número de canales) entre `politica.json`, `RESUMEN.md`, `HISTORIAL-PROYECTO.md`, `VERSION` y las carpetas de agentes. No se cruza el texto de la bitácora.

### 2.3 Endurecimiento de bajo coste
1. **`SubagentHandback` (D3):** primero, volcado temporal de la carga cruda del evento a `.agentes/registro/handback-crudo.jsonl` en una sesión real.
   - Si el texto llega entero: se queda como está y se quita el volcado.
   - Si llega recortado o vacío: el subagente escribe la ENTREGA en `.agentes/registro/entregas/<id>.json` y el hook valida ese archivo, sin depender del evento.
2. **Escrituras fuera de la tarea:** primero se mide en `guardia.jsonl` cuántas hay en la prueba real. Si se decide bloquear, solo en implementación, respetando las rutas exentas y con salida limpia: ampliar los «Archivos» de la tarea con `gestor_tareas.py`.
3. **`--rol` (D6):** prioridad baja. Solo si la prueba muestra desvíos, sacar el rol del harness (registro) en vez de la declaración.

### 2.4 Cuándo entra el comité completo
Con piezas que el paquete ya tiene, sin umbrales nuevos:
- análisis de tamaño **L**, o
- una decisión del **carril síncrono** (arquitectura, dependencias, seguridad o algo irreversible), o
- **«Acceso de empresa: sí»**.

En los demás casos, recorrido abreviado sin comité. Se confirma o ajusta con los datos de §3.

---

## 3. Prueba real y métricas

### 3.1 Diseño
- **Caso:** una tarea real de Python de la cartera del usuario, que quepa en una fase (3 a 5 archivos, unas 200 líneas) y que **valide datos de entrada**, para que el Probador y sus valores hostiles tengan algo que morder. Python porque es lo más barato de montar en `cmd` con `py -3`.
- **Base común:** el mismo commit de partida y la misma petición escrita, palabra por palabra.
- **Ramas:** `prueba/poc-1`, `prueba/poc-2`, `prueba/orq-1`, `prueba/orq-2` (dos pasadas por modo como mínimo; una sola es ruido).
- **Calidad comparable:** la batería adversaria que escribe el Probador en `/orquestador` se pasa también contra el resultado de `/poc`.
- **Segunda ronda (después):** APEX 26.1 con APEXlang y el Experto en bases de datos.

### 3.2 Cuadro de mando

Los umbrales son propuestas iniciales; se pueden ajustar antes de empezar, pero no después de ver los datos.

| Métrica | Cómo se obtiene | Umbral o decisión |
|---|---|---|
| M1 · Tokens por pasada | `py -3 tools\medir_tokens.py --ultima --json` al acabar cada pasada | Si `/orquestador` gasta más de 3 veces lo de `/poc` **y** M5 no muestra más defectos cazados, se abrevia el recorrido por defecto |
| M2 · Tiempo de reloj | Primera y última marca de tiempo de la pasada en `guardia.jsonl` | Informativa; se compara con M1 |
| M3 · Preguntas al usuario | Decisiones «preguntar» en `guardia.jsonl` | Más de 1 por cada 20 llamadas → revisar la política de órdenes |
| M4 · Bloqueos falsos y verdaderos | Revisión a mano de cada «bloquear» de `guardia.jsonl` | Si más del 20 % son falsos, se corrige la regla que los produce |
| M5 · Defectos cazados | Hallazgos aceptados del Probador y del Cuestionador antes de la entrega, y fallos de la batería adversaria pasada contra cada rama | Mide lo que aporta el protocolo frente a `/poc` |
| M6 · Escrituras fuera de la tarea | Avisos de `archivos_fuera` en `guardia.jsonl` | Decide el punto 2.3.2 (bloquear o seguir preguntando) |
| M7 · Latencia de los hooks | `py -3 tools\medir_hooks.py` en `cmd` | Si una llamada típica supera unos 500 ms, se optimiza el guardián antes de seguir |
| M8 · `SubagentHandback` | `.agentes/registro/handback-crudo.jsonl` | Decide el punto 2.3.1 |
| M9 · Aportación por rol | Tokens por agente (de `medir_tokens.py` si lo desglosa; si no, del registro de conversaciones con `historial.py`) y si cambió algo del resultado | **Poda:** un rol o voz que en dos ciclos no cambia ningún resultado y cuesta más del 10 % de los tokens pasa a opcional o se quita |

### 3.3 Checklist de ejecución

**Preparación**
1. Reinstalar en el repositorio de prueba: `py -3 tools\instalar_agentes.py "<repo>" --claude --vscode --python "py -3" --forzar`.
2. `py -3 tools\revisar_paquete.py` (0 fallos), `py -3 tools\test_guardia.py` y `py -3 tools\aplicar_politica.py "<repo>"`.
3. Activar el volcado temporal de `SubagentHandback`.
4. `py -3 tools\medir_hooks.py` en `cmd` → M7.
5. Escribir la petición del caso y crear las cuatro ramas desde el commit base.

**Pasadas** (una sesión nueva o `/clear` entre pasadas)
6. `prueba/poc-1` y `prueba/poc-2` con `/poc`. Al acabar cada una, `medir_tokens.py --ultima --json` y copia del registro.
7. `prueba/orq-1` y `prueba/orq-2` con `/orquestador`, ciclo TDD completo (Probador en rojo → revisión previa del programador → programador en verde) y comité solo si se cumple §2.4.
8. Pasar la batería adversaria de `orq-1` contra `poc-1` y `poc-2` → M5.

**Copilot**
9. `py -3 tools\verificar_vscode.py` y una pasada corta con el harness Copilot: arranque, modo con barra y guardián que bloquea.

**Recogida y decisión**
10. Guardar `guardia.jsonl`, `conversaciones.jsonl`, las salidas de `medir_tokens.py` y `historial.py` de cada pasada.
11. Rellenar el cuadro de §3.2 y anotar las decisiones en §4.
12. Levantar la congelación solo cuando §4 tenga respuesta para M1, M5, M8 y M9.

---

## 4. Decisiones y resultados

| Fecha | Tema | Decisión |
|---|---|---|
| 2026-11-22 | Congelación | Congelar funciones; se permiten correcciones del uso real y cambios de diagnóstico. |
| 2026-11-22 | Caso de prueba | Python con validación de entrada, 3 a 5 archivos y unas 200 líneas; APEX y Experto en bases de datos en segunda ronda. |
| 2026-11-22 | Comité | Completo solo con tamaño L, carril síncrono o «Acceso de empresa: sí» (pendiente de confirmar con datos). |
| 2026-11-22 | `SubagentHandback` | Verificar con volcado; respaldo en `.agentes/registro/entregas/<id>.json` si llega recortado o vacío. |
| 2026-11-28 | Modo express | Excepción a la congelación por petición expresa del usuario (2.9.0, `EXPRESS.md`). No se usa en las ramas de la prueba comparativa: cambia cuándo se para el Orquestador. |
| — | Resultados M1–M9 | Pendiente de la prueba real. |
