<!-- GENERADO por tools/sync_claude_skill.py desde claude/comun/graphify-memory.md. No editar aquí: edita el origen y vuelve a ejecutar el script. -->

# Grafo de conocimiento (Graphify): la memoria estructural

Adaptado de `.github/instructions/graphify.instructions.md`.

## Qué es

`graphify update .` procesa el AST del repo y genera en `graphify-out/`:

- `GRAPH_REPORT.md`: resumen topológico (hubs, comunidades, frescura). Es la memoria estructural.
- `graph.json`: nodos y aristas (dependencias, herencia, llamadas). Las aristas están en `links`
  con `source` y `target`.
- `graph.html`: vista visual.

El informe indica el commit a partir del que se construyó (`Built from commit`). Si el código que
ves es más nuevo, avisa de que el grafo puede estar desactualizado.

## Cómo usarlo en Claude

- Si `GRAPH_REPORT.md` está en los archivos del Proyecto o en el zip subido, léelo antes de
  diseñar cambios que toquen varios módulos.
- Para dependencias concretas de un nodo, filtra `graph.json` (si tienes entorno de código):

```python
import json
data = json.load(open("graphify-out/graph.json", encoding="utf-8"))
node = "SyncService"
edges = [e for e in data.get("links", []) if node in (e.get("source"), e.get("target"))]
```

- No puedes ejecutar `graphify` aquí. Cuando el cambio sea relevante (arquitectura, dependencias,
  API, módulos, hardware, configuración), indica al usuario que ejecute `graphify update .` y,
  si quiere mantener el contexto de Claude al día, que vuelva a subir `GRAPH_REPORT.md` al Proyecto.

## Flujo multi-agente equivalente

En un solo chat, aplica las tres fases en orden:

1. **Planificar**: con el informe del grafo, estima impacto, dependencias y alcance.
2. **Codificar**: trabaja solo con los módulos afectados.
3. **Revisar**: comprueba acoplamientos nuevos, dependencias circulares y compatibilidad; pide la
   regeneración del grafo.

## Regla de cierre

Cada modificación relevante se cierra con el bloque de cierre de `proceso-comun.md` (punto 10) y
su entrada en la memoria de decisiones del proyecto. `graphify-out/` es salida
generada: no se edita a mano ni guarda decisiones.

Si no consta que Graphify está actualizado, la tarea no está completamente cerrada: dilo en la
línea **Grafo** del bloque de cierre.
