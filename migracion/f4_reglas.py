"""Fase 4: reglas originales de Java, Oracle, Arduino, frontend y Power Automate, sin lo que frenaba.

Cada entrada de EDITS es (texto original, texto nuevo). Lo que no aparece aquí se copia tal cual.
"""
from comun import *

ROLES = re.compile(r"Ingeniero de diseño|Faseador|Probador funcional|Cuestionador técnico|Analista funcional|Experto en bases de datos")
TODAY = ("Decisión del usuario: se quitan el guardián y las autorizaciones previas. Las órdenes se ejecutan sin preguntar y solo se consulta "
         "lo caro de deshacer (borrar datos o funcionalidad, cambiar una base con datos, subir firmware, desplegar, producción). "
         "Sustituye a las prácticas anteriores de «comandos solo con autorización» y «no se ejecutan sin un sí».")

# Cambios que valen para cualquier regla
GENERAL = [
    (r", comandos (solo )?con autorización", ""),
    (r"\(el arnés lo impide\)", "(el hook lo rechaza mientras están en rojo)"),
    (r"El arnés bloquea", "El hook de seguridad rechaza"),
]

EDITS = {
    "java": [
        ("No se cambia el `release` de Java ni la versión de Spring Boot de un proyecto que ya los fija sin autorización.",
         "No se cambia el `release` de Java ni la versión de Spring Boot de un proyecto que ya los fija sin decirlo."),
        ("Lo demás se pregunta o se extrae cuando el usuario indique el documento.",
         "Lo demás se decide con criterio y se dice, o se extrae cuando el usuario indique el documento."),
        ("en un archivo `.github/instructions/java-<tema>.instructions.md` con `applyTo` de archivos Java.",
         "en un archivo `.claude/rules/java-<tema>.md` con `paths` de archivos Java."),
    ],
    "java-basico": [],
    "java-junit": [
        ("Añadir Awaitility es una dependencia y requiere autorización.", "Añadir Awaitility es una dependencia: se dice en la entrega."),
    ],
    "java-logging": [
        ("- Si se usa Lombok y está autorizado en el proyecto:", "- Si el proyecto ya usa Lombok:"),
    ],
    "java-patrones": [],
    "java-pruebas": [
        ("- Selenium y JMeter se proponen y no se añaden ni se ejecutan sin autorización. Una de carga puede tumbar un entorno.",
         "- Selenium y JMeter se ejecutan solo en local o en un entorno de pruebas, nunca contra producción: una de carga puede tumbar un entorno."),
        ("- Lanzar cualquier prueba es un comando. Se propone el comando exacto y se espera un sí. El silencio no autoriza.",
         "- Las pruebas se ejecutan. El cierre dice el comando exacto y su resultado."),
        ("- Una prueba de carga, si se autoriza a crearla, lleva junto al plan", "- Una prueba de carga lleva junto al plan"),
    ],
    "java-pruebas-externas": [
        ("Estas pruebas se proponen. No se añaden ni se ejecutan sin autorización. Nunca contra producción salvo un sí explícito que nombre el entorno.",
         "Estas pruebas se escriben cuando el cambio las pide y se ejecutan en local o en un entorno de pruebas. Nunca contra producción salvo un sí explícito que nombre el entorno."),
        ("- el comando de consola, pendiente de autorización.", "- el comando de consola."),
        ("Si se autoriza a crear el plan:", "Al crear el plan:"),
    ],
    "java-spring-data": [],
    "java-spring": [
        ("Si el proyecto ya fija otra versión, no cambiarla sin autorización.", "Si el proyecto ya fija otra versión, no cambiarla sin decirlo."),
        ("Resilience4j, con autorización y en la versión que diga su fuente oficial.", "Resilience4j, dicho en la entrega y en la versión que diga su fuente oficial."),
    ],
    "java-version": [
        ("- Si el proyecto ya fija otra versión, no cambiarla sin autorización:", "- Si el proyecto ya fija otra versión, no cambiarla sin decirlo:"),
        ("No se sube ni se baja sin autorización.", "No se sube ni se baja sin decirlo."),
        ("y se espera autorización: añadir una dependencia cambia el build.", "y se dice en la entrega: añadir una dependencia cambia el build."),
    ],
    "oracle": [
        ("Las órdenes de SQLcl que cambian estado no se autorizan solas", "Las órdenes de SQLcl que cambian tablas con datos o despliegan se consultan antes"),
    ],
    "oracle-apex": [
        ("se propone y **siempre pregunta**, y solo contra **desarrollo**.", "se consulta antes, y va solo contra **desarrollo**."),
    ],
    "oracle-ords": [],
    "oracle-plsql": [],
    "oracle-proyecto": [
        ("- Se usan las órdenes del proyecto. **Ninguna** de las que cambian estado (`project deploy|release|stage`, `lb update|rollback`, `apex import`, ejecución de scripts, `utplsql run`) se autoriza sola: se propone, se pregunta, y solo contra conexiones de **desarrollo**. Producción la despliega el usuario.",
         "- Se usan las órdenes del proyecto, solo contra conexiones de **desarrollo**. Compilar código reaplicable (`CREATE OR REPLACE` de paquetes y vistas) y ejecutar las pruebas (`utplsql run`) se hace sin preguntar. Las que cambian tablas con datos o despliegan (`project deploy|release|stage`, `lb update|rollback`, `apex import`, scripts que alteran o borran datos) se consultan antes. Producción la despliega el usuario."),
        ("Las órdenes que propone el agente apuntan a desarrollo", "Las órdenes del agente apuntan a desarrollo"),
        ("**Solo lectura**: el arnés bloquea escribirla", "**Solo lectura**: no se escribe a mano"),
        ("(el arnés lo bloquea)", "(el hook de seguridad lo rechaza)"),
        ("el arnés no sustituye a los privilegios", "el hook de seguridad no sustituye a los privilegios"),
    ],
    "oracle-pruebas": [
        (" La orden no se autoriza sola: se pregunta.", ""),
    ],
    "arduino": [
        ("se usan solo si el proyecto ya las usa o si el usuario las autoriza.", "se usan si el proyecto ya las usa; una nueva se dice en la entrega."),
        ("Crear ese entorno cambia `platformio.ini`: se propone y requiere autorización.", "Crear ese entorno cambia `platformio.ini`: se dice en la entrega."),
    ],
    "frontend": [
        ("No se cambia su configuración ni se introduce otra sin autorización.", "No se cambia su configuración ni se introduce otra sin decirlo."),
        ("y no se cambian sin autorización.", "y no se cambian sin decirlo."),
        ("- `npm install`, `npm ci` y cualquier cambio de dependencias **preguntan siempre** (cadena de suministro): se propone, con la versión oficial y la razón.",
         "- `npm ci` (instalar lo que fija el archivo de bloqueo) se ejecuta. Añadir o subir una dependencia se justifica antes por escrito, con la versión oficial y la razón (cadena de suministro), y se dice en la entrega."),
    ],
    "frontend-seguridad": [],
    "power-automate": [],
}


def registry(text):
    """Añade la decisión de hoy al registro de prácticas declaradas, si la regla tiene uno."""
    rows = text.split("\n")
    table = [i for i, row in enumerate(rows) if re.match(r"\| 20\d\d-\d\d-\d\d \|", row)]
    bullets = [i for i, row in enumerate(rows) if re.match(r"- \*\*20\d\d-\d\d-\d\d", row)]
    if table:
        cells = rows[table[-1]].count("|") - 1
        new = f"| 2026-12-06 | {TODAY} |" + (" `proceso-comun` §3, §4 y §6 |" if cells >= 3 else "")
        rows.insert(table[-1] + 1, new)
    elif bullets:
        rows.insert(bullets[-1] + 1, f"- **2026-12-06 — Sin guardián ni autorizaciones previas:** {TODAY}")
    return "\n".join(rows)


def build(name, pairs):
    front, text = instruction(name)
    for old, new in pairs:
        text = repl(text, old, new)
    for pattern, new in GENERAL:
        text = re.sub(pattern, new, text)
    text = "\n".join(row for row in text.split("\n") if not re.match(r"\| `(contrato|orquestacion)\.instructions\.md`", row))
    if name in ("java", "oracle", "arduino", "frontend", "power-automate"):
        text = registry(text)
    if ROLES.search(text):
        title, rest = text.split("\n", 1)
        assert title.startswith("# "), (name, title)
        text = title + "\n\n" + NOTE + "\n" + rest
    text = refs(text).replace("[graphify.md](graphify.md)", "`.claude/formatos/graphify.md`")
    rule(name, text, front)


for name, pairs in EDITS.items():
    build(name, pairs)

# Python ya estaba recuperado: vuelve a citar el proceso común y recibe la decisión de hoy
p = RULES / "python.md"
text = p.read_text(encoding="utf-8")
old = "El proceso de trabajo está en `AGENTS.md`. Aquí solo va lo propio de Python. Cada regla está escrita en un único sitio."
if old in text:
    text = text.replace(old, "El proceso de trabajo (escala del cambio, alcance, aviso antes de eliminar, fases atómicas, prácticas declaradas, firma y bloque de cierre) "
                             "está en [proceso-comun.md](proceso-comun.md), y el grafo en `.claude/formatos/graphify.md`. Aquí solo va lo propio de Python. "
                             "Cada regla está escrita en un único sitio.")
if "| 2026-12-06 |" not in text:
    text = registry(text)
write(p, text)

# Enlaces de una regla a un texto que vive en formatos/
formats = {f.stem for f in FORMATS.glob("*.md")}
for path in RULES.glob("*.md"):
    text = path.read_text(encoding="utf-8")
    new = re.sub(r"\]\(([\w-]+)\.md\)", lambda m: f"](../formatos/{m.group(1)}.md)" if m.group(1) in formats else m.group(0), text)
    if new != text:
        write(path, new)

print("Líneas a revisar a mano:")
for name in [*EDITS, "python"]:
    blockers(RULES / f"{name}.md")
