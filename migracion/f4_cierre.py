"""Fase 4, cierre: con las reglas de todas las tecnologías ya escritas, los formatos dejan de citar los nombres de archivo antiguos.

Solo cambia nombres de archivo (X.instructions.md -> X.md) y la nota de cabecera. No toca el método.
Se puede ejecutar las veces que haga falta.
"""
from comun import *

OLD_NOTE = re.compile(r"^> Texto original\. Nombres de antes:.*$", re.M)

# Líneas corregidas después de la primera pasada: (archivo dentro de .claude, antes, después). Se aplican si el «antes» sigue ahí.
LATER = [
    # frenos que se habían quedado
    ("formatos/diseno-legacy.md", " Es un comando: se ejecuta con autorización.", ""),
    ("formatos/documentacion-usuario.md", " Es un comando: se ejecuta con autorización.", ""),
    # pedido por el usuario el 2026-12-07: el ingeniero inverso pregunta por rondas hasta entenderlo, y rondas de hasta diez
    ("formatos/diseno-legacy.md", "Como mucho cinco por ronda, ordenadas por lo que desbloquean. Las preguntas que no bloquean no paran el análisis.",
     "Lo que no se entiende se pregunta, no se supone: hasta diez por ronda, ordenadas por lo que desbloquean, y tantas rondas como hagan falta "
     "hasta que no quede ninguna. Las preguntas que no bloquean no paran el análisis."),
    # pedido por el usuario el 2026-12-07: las rondas del análisis, también de hasta diez (el original decía tres)
    ("formatos/analisis.md", "Tandas cortas (tres como máximo), ordenadas", "Tandas de hasta diez preguntas, ordenadas"),
    ("formatos/seguridad-minimos.md", "es la excepción a las tandas de tres preguntas de", "es la excepción a las tandas de hasta diez preguntas de"),
    ("agents/analista.md", "Las preguntas van en tandas de tres como máximo, por prioridad", "Las preguntas van en tandas de hasta diez, por prioridad"),
    ("skills/orquestador/SKILL.md", "en tandas de tres como máximo y cada una con la respuesta propuesta",
     "en tandas de hasta diez y cada una con la respuesta propuesta"),
    # nombres de agente de hoy
    ("formatos/poc.md", "   - `probador-funcional`, modo *poc*:", "   - `probador`, modo *PoC*:"),
    ("formatos/poc.md", "   - `cuestionador-tecnico`, modo *cuestionar*:", "   - `cuestionador`, modo *PoC*:"),
]

# Pedido por el usuario el 2026-12-07: los documentos de antes se leen, se entienden y se pasan al formato (formatos/adoptar.md).
# Modo «Adoptar» de los agentes que genera f3_etapas.py: (archivo, línea tras la que va, línea nueva). Los demás agentes se editan a mano.
ADOPT = [
    ("agents/ingeniero-inverso.md", "- **Actualizar:** el código ha cambiado desde el commit analizado. Revisa lo afectado y deja constancia en «Cambios».",
     "- **Adoptar:** el código ya tiene documentación de antes (diseño, manual técnico, notas). Léela entera y guarda el original sin tocar "
     "en `doc/diseno/original/` (`.claude/formatos/adoptar.md`). Es una fuente más, no la verdad: lo que dice entra en el documento de diseño "
     "como `deducido` hasta verlo en el código o hasta que el usuario lo confirme. Donde no casa con el código, el código dice lo que hay hoy "
     "y la diferencia es una pregunta."),
    ("agents/experto-bd.md", "- **Modelar:** desarrollo nuevo o primer modelo. Escribes `doc/datos/<nombre>.md` completo con el formato de `datos-modelado` (§14).",
     "- **Adoptar:** el proyecto ya trae su modelo de datos, su esquema o su diccionario de datos escritos de antes. No lo rehaces: lo lees "
     "entero, guardas el original sin tocar en `doc/datos/original/` y lo pasas al formato de hoy sin cambiar su contenido "
     "(`.claude/formatos/adoptar.md`). La base que existe manda: el documento describe lo que hay y lo cotejas con el esquema real "
     "(`--heredado`); donde no casen, es una pregunta. Adoptar el documento no cambia ni una tabla."),
]
LATER += [(name, anchor, anchor + "\n" + line) for name, anchor, line in ADOPT]
LATER.append((
    "agents/disenador-interfaz.md", "- **Responder:** te consultan sobre la especificación; respondes con lo que dice.",
    "- **Adoptar:** el proyecto ya trae pantallas, maquetas o una guía de interfaz de antes. No las rediseñas: las lees enteras, guardas el "
    "original sin tocar en `doc/interfaz/original/` y las pasas al formato de hoy sin cambiar su contenido (`.claude/formatos/adoptar.md`): "
    "cada pantalla con el requisito que cubre, y los textos y mensajes del original tal cual. Lo que le falte y sea decisión del usuario es "
    "una pregunta abierta.\n- **Responder:** te consultan sobre la especificación; respondes con lo que dice."))

# Pedido por el usuario el 2026-12-07: las librerías de CSS y JavaScript (Bootstrap, jQuery…) se anotan, se descargan y se usan
# en local, nunca de internet. La regla es rules/interfaz-librerias.md (escrita a mano); aquí, las líneas del original que la contradecían.
LOCAL_LIBS = "[interfaz-librerias.md](interfaz-librerias.md)"
LATER += [
    ("rules/frontend-seguridad.md", "## 2. Política de seguridad de contenido y recursos [CSP, SRI, MIXTO]",
     "## 2. Política de seguridad de contenido y recursos [CSP, EXTERNO, SRI, MIXTO]"),
    ("rules/frontend-seguridad.md", "- **Recursos externos** (CDN, fuentes, scripts) **solo si no hay alternativa**, siempre con `integrity` (SRI)",
     "- **Las librerías de CSS y JavaScript (Bootstrap, jQuery o cualquier otra) nunca se cargan de internet:** se descargan en una versión "
     f"concreta, se anotan y se sirven desde el propio proyecto ({LOCAL_LIBS}; decidido por el usuario el 2026-12-07).\n"
     "- **Recursos externos** que no se pueden descargar (un servicio de mapas, de pago o de analítica) **solo si no hay alternativa**, "
     "siempre con `integrity` (SRI)"),
    ("rules/frontend.md", "- Los binarios se ejecutan del proyecto (`npx --no-install …`), nunca descargando de internet un paquete al vuelo.",
     "- Los binarios se ejecutan del proyecto (`npx --no-install …`), nunca descargando de internet un paquete al vuelo.\n"
     "- Las librerías de CSS y JavaScript (Bootstrap, jQuery o similares) se descargan en una versión concreta, se anotan y se usan desde "
     f"el proyecto; nunca desde un CDN ni otra dirección de internet: {LOCAL_LIBS}."),
    ("rules/interfaz-cencora.md", "`cencora-bootstrap.css` cargado **después** de `bootstrap.min.css`; en **Oracle APEX 26.1**",
     "`cencora-bootstrap.css` cargado **después** de `bootstrap.min.css` (copia local con su versión anotada, nunca de un CDN: "
     f"{LOCAL_LIBS}); en **Oracle APEX 26.1**"),
    ("formatos/poc.md", "Una dependencia nueva o una librería por CDN se dice.",
     "Una dependencia nueva se dice. Una librería de CSS o de JavaScript no se carga por CDN: se descarga, se anota su versión y se usa "
     "en local (`interfaz-librerias.md`)."),
    ("formatos/poc.md", "- Nada de **recursos externos** (CDN, fuentes, analítica) sin decisión escrita en la ficha; si se aprueba, con `integrity` (SRI).",
     "- Nada de **recursos externos** (fuentes, analítica) sin decisión escrita en la ficha; si se aprueba, con `integrity` (SRI). Las "
     "librerías de CSS y JavaScript, **nunca por CDN**: descargadas, con su versión anotada y en local (`interfaz-librerias.md`)."),
]

# Pedido por el usuario el 2026-12-07: cinco temas de color con modo claro y oscuro (estilo/tema-*.css y estilo/TEMAS.md).
# En la regla de interfaz, el apartado que dice cuándo se usan y la opción en «Estilo» de la especificación.
THEMES_ANCHOR = "Mientras tanto, el que declare el `CLAUDE.md` del proyecto manda sobre `cencora-apex.css`."
THEMES = """

## Temas de color, con modo claro y oscuro

Añadidos el 2026-12-07 a petición del usuario, para los proyectos que **no llevan la marca Cencora**: `oceano`, `bosque`, `atardecer`, `cereza` y `grafito`. Se usan **solo si el proyecto lo declara** (en su `CLAUDE.md` o en «Estilo» de la especificación de interfaz); si no declara nada, el estilo es el de Cencora.

- Son dos hojas: `tema-base.css` (los componentes, con las mismas clases `.cen-*`) y `tema-<nombre>.css` (los colores). Se instalan con `python tools/check_estilo.py --instalar <carpeta de estáticos> --tema <nombre>` y no se editan.
- El modo sigue al sistema; `<html data-theme="light">` o `data-theme="dark"` lo fija.
- De las reglas de arriba cambian la 1 (qué hojas se cargan) y la 4 (la paleta es la del tema). Las demás siguen igual, y la 2 sin excepciones: un color escrito a mano no cambia con el modo.
- Para texto sobre el fondo se usa `--cen-heading`, no el primario. Tokens, colores de cada tema y lo que no hay (capa para Bootstrap y para APEX): `.agentes/estilo/TEMAS.md`. Para verlos: `.agentes/estilo/muestra-temas.html`."""
LATER += [
    ("rules/interfaz-cencora.md", THEMES_ANCHOR, THEMES_ANCHOR + THEMES),
    ("rules/interfaz-cencora.md", "- **Estilo:** cencora-theme | cencora-bootstrap | cencora-apex (APEX 26.1) | el que declare el proyecto",
     "- **Estilo:** cencora-theme | cencora-bootstrap | cencora-apex (APEX 26.1) | tema-<nombre> (tema de color) | el que declare el proyecto"),
]

# Pedido por el usuario el 2026-12-07: se apifica siempre, y las API se hacen compatibles con MCP en la medida de lo posible,
# porque la idea es tener un MCP interno propio. La regla es rules/api.md (escrita a mano); aquí, dónde la nombran los textos
# que vienen del original.
SERVER_ROW = "| `observabilidad.md` | Traza de extremo a extremo, logs estructurados y datos que nunca se registran. | Si el cambio toca trazas, registros o llamadas a otros sistemas. |"
NEW_FEATURE = "Siempre que el cambio añade o cambia funcionalidad."
API_ROWS = [  # (agente, fila de su tabla de reglas tras la que va, qué dice, cuándo se lee)
    ("agents/programador-python.md", SERVER_ROW,
     "Todo lo que se construye se ofrece por una API con su contrato en `doc/api/`, preparada para MCP: la lógica en el servicio, y la "
     "pantalla y la API lo llaman.", NEW_FEATURE),
    ("agents/programador-java.md", SERVER_ROW,
     "Todo lo que se construye se ofrece por una API con su contrato en `doc/api/`, preparada para MCP: la lógica en el servicio, y la "
     "pantalla y la API lo llaman.", NEW_FEATURE),
    ("agents/programador-oracle.md", "| `observabilidad.md` | Traza hasta la sesión de base de datos. | Si el cambio toca trazas o registros. |",
     "Todo lo que se construye se ofrece por una API con su contrato en `doc/api/`, preparada para MCP: la lógica en el paquete, y la "
     "página de APEX y el manejador de ORDS lo llaman. No cambia que tú no uses herramientas MCP.", NEW_FEATURE),
    ("agents/programador-frontend.md",
     "| `observabilidad.md` | Datos que nunca se registran y cabecera de traza hacia el servidor. | Si el cambio toca registros o llamadas. |",
     "Las pantallas consumen la API del proyecto: sin reglas de negocio en el navegador. Lo que la API no dé se pide a quien programa "
     "el servidor.", "Siempre que la pantalla pide o envía datos."),
]
LATER += [(name, anchor, f"{anchor}\n| `api.md` | {what} | {when} |") for name, anchor, what, when in API_ROWS]
STRUCTURE = ("6. **Define la estructura:** componentes con una responsabilidad, dependencias en una dirección y sin ciclos, contratos, datos, "
             "errores, concurrencia y seguridad. Deja escrito lo que no decides.")
CONTRACTS = "APIs, formatos, protocolos y pines entre componentes y con el exterior: lo que no puede cambiar en silencio."
SPECULATIVE = ("- **Sin arquitectura especulativa.** Nada de capas, abstracciones, extensibilidad ni distribución para un futuro que el "
               "análisis no pide (`criterios-ingenieria`, criterios 1, 2 y 5).")
SECURITY_ASKED = ("- **Seguridad: siempre se pregunta.** En toda aplicación empresarial el análisis lleva el nivel de seguridad (L1, L2 o L3) "
                  "y la sección «Seguridad». Ninguna respuesta se da por supuesta: la confirma el usuario. Firmware: «no aplica (firmware)».")
LATER += [
    ("agents/arquitecto.md", STRUCTURE,
     STRUCTURE + " Todo lo que se construye queda detrás de una API (`.claude/rules/api.md`): en «Interfaces y contratos» dices su estilo "
     "(REST con OpenAPI salvo motivo), dónde está el contrato, cómo se autentica y qué operaciones se ofrecen por el MCP interno (las "
     "lecturas, por defecto; lo que escribe o borra, con decisión escrita)."),
    ("formatos/arquitectura.md", CONTRACTS,
     CONTRACTS + "\n\nTodo lo que se construye se ofrece por una API (`.claude/rules/api.md`). De cada una: estilo (REST con OpenAPI "
     "salvo motivo), contrato (`doc/api/…`), autenticación y **MCP interno:** qué operaciones se ofrecen (las lecturas, por defecto; lo "
     "que escribe o borra, con decisión escrita) o «ninguna», con su motivo."),
    ("formatos/arquitectura.md", SPECULATIVE,
     SPECULATIVE + " La API de lo que se construye no es especulativa: es una práctica declarada el 2026-12-07 (`.claude/rules/api.md`), "
     "y se hace la más simple que sirve. Sí lo es lo que la rodea sin que nadie lo pida: una pasarela, varias versiones a la vez o lo "
     "mismo en dos estilos."),
    ("formatos/analisis.md", SECURITY_ASKED,
     SECURITY_ASKED + "\n- **Quién más lo usa.** Todo lo que se construye se ofrece también por una API (`.claude/rules/api.md`): eso no "
     "se pregunta, se hace. Sí se pregunta, si nadie lo ha dicho, qué otros sistemas o agentes de IA lo van a usar: son actores, y de "
     "ello depende qué se ofrece por el MCP interno."),
]

for name, old, new in LATER:
    path = T / ".claude" / name
    text = path.read_text(encoding="utf-8")
    if old in text and (not new or new not in text):  # si el «después» contiene al «antes», no se aplica dos veces
        write(path, text.replace(old, new))
        print("corregido:", name, "·", old.strip()[:60])

for path in [*sorted(FORMATS.glob("*.md")), RULES / "observabilidad.md"]:
    text = path.read_text(encoding="utf-8")
    new = refs(OLD_NOTE.sub(lambda _: NOTE, text, count=1))
    if new != text:
        write(path, new)
        print("actualizado:", path.name)

print("Quedan por revisar a mano:")
for path in [*sorted(FORMATS.glob("*.md")), *sorted(RULES.glob("*.md")), *sorted(AGENTS.glob("*.md"))]:
    for number, row in enumerate(path.read_text(encoding="utf-8").split("\n"), 1):
        if re.search(r"\.instructions\.md|\.agent\.md|\.github/", row):
            print(f"  {path.name}:{number}: {row.strip()[:200]}")
