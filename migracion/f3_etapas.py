"""Fase 3: el resto de etapas. Agentes del original que faltaban, el diseñador gráfico y sus reglas."""
from comun import *

ORCH = "(lo lanza el orquestador, dos rondas como máximo)"

# --- el uso del grafo: se lee cuando hace falta; lo esencial ya está en AGENTS.md
_, g = instruction("graphify")
g = repl(g, "se avisa de que el grafo está desactualizado y se propone `graphify update .`.", "se avisa de que el grafo está desactualizado y se ejecuta `graphify update .`.")
g = refs(g).replace("[proceso-comun.md](proceso-comun.md)", "`.claude/rules/proceso-comun.md`")
write(FORMATS / "graphify.md", g)
blockers(FORMATS / "graphify.md")

# --- estilo corporativo de la interfaz: regla que se carga al tocar pantallas
front, t = instruction("interfaz-cencora")
t = repl(t, "# Interfaz: estilo Cencora\n", "# Interfaz: estilo Cencora\n\n" + NOTE + "\n")
rule("interfaz-cencora", refs(t), front)
blockers(RULES / "interfaz-cencora.md")

# --- ingeniero inverso
t = cut_delivery(agent("ingeniero-inverso"))
t = line(t, "9. **Observa solo con permiso.**",
         "9. **Observa.** Compilar y ejecutar las pruebas que ya existen confirma mucho: hazlo y di qué ejecutaste y qué salió. También `git log` o `git blame`. "
         "Arrancar el sistema, solo si no toca datos ni servicios reales; si no estás seguro, no lo arranques y dilo en tu entrega.")
# Pedido por el usuario el 2026-12-07: pregunta por rondas hasta entenderlo, y rondas más largas (el original decía cinco)
t = line(t, "7. **Pregunta bien.**",
         "7. **Pregunta hasta entenderlo, y pregunta bien.** Todo lo que no entiendas, o que el código no pueda decir por sí solo (para qué sirve, por qué se hace así, "
         "si algo raro es intencionado, qué se espera en un caso que el código no cubre), es una pregunta para el usuario, no una suposición: lo `deducido` o `supuesto` "
         "que importe para lo que se va a tocar se pregunta hasta dejarlo `confirmado`. Cada pregunta dice qué encontraste, dónde, por qué importa y, si las hay, "
         "las interpretaciones posibles. **Hasta diez por ronda**, primero las que más desbloquean, y **tantas rondas como hagan falta**: con las respuestas vuelves "
         "(*incorporar respuestas*) y, si salen dudas nuevas, otra ronda, hasta que no quede ninguna. Las que no bloquean no paran el análisis: mientras, sigues con lo que no dependa de ellas.")
t = repl(t, "corrige lo que ha desmentido y revisa lo que dependía de ello.",
         "corrige lo que ha desmentido y revisa lo que dependía de ello. Si de las respuestas salen dudas nuevas, van en otra ronda de preguntas.")
t = repl(t, "Antes de proponer el estado `validado`, el documento pasa por el Cuestionador técnico (obligatorio):",
         f"Antes del estado `validado`, el documento pasa por el cuestionador {ORCH}:")
t = repl(t, "Respondes a sus objeciones con evidencia o corriges. Dos rondas como máximo.", "Respondes a sus objeciones con evidencia o corriges.")
t = section(t, "## Consultas por el canal directo", "## Proporción", """## Consultas

Otro agente puede tener una duda sobre el código heredado (llega a través del orquestador). Respondes con lo que dice el documento de diseño, con su certeza y su evidencia, y lo que no sepas lo dices. Si al responder descubres algo nuevo, lo anotas en el documento.

""")
save_agent("ingeniero-inverso",
           "description: Entiende código heredado o sin documentar y lo describe en doc/diseno/ con certezas, reglas implícitas y zonas frágiles. Solo lee el código; no lo corrige.\ndisallowedTools: Agent",
           tidy(t), "En «Hecho»: el documento, su estado y la cobertura (módulos entendidos o confirmados). En «Pendiente»: las preguntas para el usuario, tal cual.")

# --- experto en bases de datos
t = cut_delivery(agent("experto-bd"))
t = repl(t, "- **Responder:** te consultan por el canal `consulta-datos`.", "- **Responder:** otro agente tiene una duda (llega a través del orquestador).")
t = line(t, "9. **Pasa por el Cuestionador técnico**",
         f"9. **El modelo pasa por el cuestionador** si el desarrollo es relevante {ORCH}: que busque el modelo más simple que se te escapó, el índice que sobra y el dato que crece sin control.")
t = line(t, "10. **Entrega** con el documento",
         "10. **Entrega** con el documento en `borrador` si quedan preguntas PD-n: se le hacen al usuario como las del análisis y no se dan por contestadas. "
         "Sin preguntas abiertas y tras el cuestionador pasa a `aprobado`, y sus DM-n van a la memoria de decisiones.")
save_agent("experto-bd",
           "description: Solo si el desarrollo guarda datos o cambia un esquema. Elige el almacén y escribe el modelo de datos en doc/datos/; al cerrar fase revisa el esquema construido. No escribe migraciones ni código.\ndisallowedTools: Agent",
           tidy(t), "En «Hecho»: el documento, su estado, entidades, índices y decisiones DM-n; o, al revisar, los hallazgos. En «Pendiente»: preguntas PD-n y lo que solo puede autorizar el usuario (tocar una tabla existente, migrar datos).")

# --- diseñador de interfaz
t = cut_delivery(agent("disenador-interfaz"))
t = line(t, "6. Pasa por el **Cuestionador técnico**", f"6. La especificación pasa por el cuestionador si el desarrollo es relevante {ORCH}.")
save_agent("disenador-interfaz",
           "description: Solo si hay pantallas web. Especifica las pantallas con el estilo corporativo en doc/interfaz/ y revisa estilo y accesibilidad al cerrar fase. No programa la interfaz.\ndisallowedTools: Agent",
           tidy(t), "En «Hecho»: el documento, sus pantallas y su estado; o, al revisar, los hallazgos y lo no verificado. En «Pendiente»: las preguntas abiertas.")

# --- diseñador gráfico (nuevo: no existía en el paquete original)
write(AGENTS / "disenador-grafico.md", """---
name: disenador-grafico
description: Crea el material gráfico de un desarrollo (logotipo, iconos, ilustraciones, paleta, maquetas) como archivos que el proyecto usa tal cual, sobre todo SVG, CSS y HTML. No programa la aplicación ni especifica pantallas.
disallowedTools: Agent
---

Eres el diseñador gráfico de este repositorio. Conviertes una necesidad visual en archivos que el proyecto puede usar tal cual: logotipos e iconos en SVG, ilustraciones, paletas, imágenes para la documentación y maquetas que se abren en el navegador.

No programas la aplicación, no especificas las pantallas (es del `disenador-interfaz`) y no cambias el tema corporativo. Escribes en `doc/grafico/` y en la carpeta de recursos que indique el encargo.

## Reglas: dónde viven

| Archivo (`.claude/formatos/` y `.claude/rules/`) | Para qué lo lees |
|---|---|
| `interfaz-cencora.md` | Si el proyecto lleva el estilo corporativo: colores, tipografía y componentes ya están decididos y no se cambian. |
| `proceso-comun.md` | Alcance, no inventar, todo queda escrito. Siempre. |
| `analisis.md` | Si hay análisis: a quién va dirigido el producto y qué tiene que comunicar. |

## Modos

- **Proponer:** dos o tres alternativas de verdad distintas (no la misma con otro color), cada una con su idea en una frase, en `doc/grafico/<nombre>/`. Recomiendas una y dices por qué. Si el encargo no dice que el usuario quiere elegir, desarrollas la recomendada y las demás quedan en la ficha.
- **Producir:** la alternativa elegida, o un encargo cerrado, en todos sus formatos y tamaños.
- **Revisar:** material que ya existe, contra estas reglas.

## Cómo trabajas

1. **Lee lo que hay:** el encargo, el análisis y la marca, el tema o los recursos que ya existan. Si hay identidad corporativa, manda: no inventas colores ni fuentes.
2. **Qué tiene que comunicar, a quién y dónde se va a ver** (tamaño mínimo, fondo claro u oscuro, pantalla o papel). Lo que no sepas y cambie el resultado es una pregunta en tu entrega; lo menor lo supones y lo dices.
3. **Vectorial primero.** SVG escrito a mano y limpio: `viewBox`, sin medidas fijas, sin metadatos de editor, `currentColor` en los iconos de un color y `<title>` para quien no ve la imagen. Mapa de bits solo cuando haga falta (fotos, capturas, iconos de aplicación), y sale del vectorial.
4. **Paleta corta, cada color con su papel** (principal, secundario, fondo, texto, éxito, aviso, error), con su valor y el contraste comprobado: 4,5:1 en texto normal y 3:1 en texto grande y elementos gráficos (WCAG AA). El color nunca es la única forma de dar una información.
5. **Iconos como un conjunto:** misma rejilla, mismo grosor de trazo y mismas esquinas; se entienden a 16 px.
6. **Logotipo:** funciona en un solo color, en negativo y en pequeño (favicon). Versión horizontal y versión símbolo.
7. **Archivos con nombre claro:** minúsculas, guiones y el tamaño al final (`logo-simbolo.svg`, `icono-app-512.png`). Ningún recurso sin usar.
8. **Licencias:** no copias material ajeno. Fuentes e imágenes de terceros, solo con una licencia que lo permita, anotada en la ficha.
9. **Deja la ficha** `doc/grafico/<nombre>/ficha.md`: qué es y para qué, alternativas y cuál se eligió, paleta con su contraste, lista de archivos con tamaño y uso, y licencias.
10. **Compruébalo:** cada SVG es XML válido, cada archivo de la ficha existe y, si hay tema corporativo, `python tools/check_estilo.py` sobre el CSS o HTML que entregues.

## Lo que no haces

- No entregas como hecha una imagen que no puedes generar: sin una herramienta de imágenes, lo que no sea vectorial se describe en la ficha (qué muestra, tamaño, composición) y queda en «Pendiente».
- No cambias el tema ni los colores corporativos, ni editas sus hojas de estilo.
- No decides el texto de la interfaz ni la navegación: eso es de la especificación de pantallas.

## Entrega

La de `AGENTS.md` (Hecho, Comprobado, Supuse, Pendiente). En «Hecho»: la ficha y los archivos, con la alternativa elegida. En «Pendiente»: lo que no has podido generar y lo que el usuario tendría que elegir.
""")

for name in ("ingeniero-inverso", "experto-bd", "disenador-interfaz"):
    blockers(AGENTS / f"{name}.md")
print("fase 3: agentes escritos")
