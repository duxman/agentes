"""Ayudas para recuperar textos del paquete original (etiqueta antes-de-ligero) cambiando solo líneas concretas."""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
T = ROOT / "plantilla"
RULES = T / ".claude/rules"
FORMATS = T / ".claude/formatos"
AGENTS = T / ".claude/agents"

NOTE = ("> Texto original. Nombres de antes: «Analista funcional» es `analista`; «Ingeniero de diseño» y «Faseador», `arquitecto`; "
        "«Probador funcional», `probador`; «Cuestionador técnico», `cuestionador`; «Experto en bases de datos», `experto-bd`. "
        "Los canales directos ya no existen: lo que haga falta va en la entrega.")


def git(path):
    out = subprocess.run(["git", "show", f"antes-de-ligero:{path}"], cwd=ROOT, capture_output=True, check=True).stdout
    return out.decode("utf-8").replace("\r\n", "\n")


def split(raw):
    """(frontmatter, cuerpo)."""
    match = re.match(r"\A---\n(.*?)\n---\n", raw, flags=re.S)
    return match.group(1), raw[match.end():].strip("\n")


def instruction(name):
    return split(git(f"copilot/instructions/{name}.instructions.md"))


def agent(name):
    return split(git(f"copilot/agents/{name}.agent.md"))[1]


def paths_of(front):
    """Los patrones de applyTo, para el frontmatter «paths» de una regla."""
    value = re.search(r"applyTo:\s*['\"]([^'\"]+)['\"]", front).group(1)
    patterns = []
    for part in re.split(r",(?![^{]*\})", value):  # las comas de dentro de {a,b} no separan patrones
        part = part.strip()
        group = re.search(r"\{([^}]*)\}", part)
        # «*.{java,xml}» se escribe como un patrón por extensión: así no depende de que el lector entienda las llaves
        patterns += [part[:group.start()] + option + part[group.end():] for option in group.group(1).split(",")] if group else [part]
    return patterns


def repl(text, old, new):
    assert old in text, f"no está: {old[:90]}"
    return text.replace(old, new)


def line(text, start, new):
    """Sustituye (o quita, con None) la única línea que empieza por start."""
    rows = text.split("\n")
    hits = [i for i, row in enumerate(rows) if row.startswith(start)]
    assert len(hits) == 1, (start, len(hits))
    if new is None:
        del rows[hits[0]]
    else:
        rows[hits[0]] = new
    return "\n".join(rows)


def section(text, start, end, new):
    """Sustituye desde el título start hasta el título end (sin incluirlo). end=None: hasta el final."""
    a = text.index(start)
    b = text.index(end, a) if end else len(text)
    return text[:a] + new + text[b:]


def refs(text):
    """Nombres de archivo y órdenes de hoy. No toca el método."""
    text = re.sub(r"\(`?\.github/instructions/`?\)", "(`.claude/formatos/` y `.claude/rules/`)", text)
    text = re.sub(r"(?:\.github/instructions/)?\b([\w-]+)(\*?)\.instructions\.md", r"\1\2.md", text)
    text = text.replace("py -3 ", "python ")
    return text


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip("\n") + "\n", encoding="utf-8", newline="\n")


def rule(name, body, front=None, paths=None):
    """Escribe una regla. Con front, sus paths salen del applyTo original; sin paths, se carga siempre."""
    patterns = paths if paths is not None else (paths_of(front) if front else [])
    head = "---\npaths:\n" + "".join(f'  - "{p}"\n' for p in patterns) + "---\n\n" if patterns else ""
    write(RULES / f"{name}.md", head + body)


def save_agent(name, head, body, report):
    tail = f"\n\n## Entrega\n\nLa de `AGENTS.md` (Hecho, Comprobado, Supuse, Pendiente). {report}".rstrip()
    write(AGENTS / f"{name}.md", f"---\nname: {name}\n{head}\n---\n\n{body}{tail}")


def cut_delivery(text):
    return text.split("\n## Entrega\n")[0].rstrip()


def tidy(text, rows=True):
    """Quita de un agente lo que ya no existe y actualiza rutas y nombres. No toca el método."""
    text = "\n".join(l for l in text.split("\n") if not re.match(r"\| `(\.github/instructions/)?(contrato|orquestacion)\.instructions\.md`", l))
    if rows:  # tablas de dos columnas; en las de tres (programadores) la fila original se conserva
        text = line_if(text, "| `proceso-comun.instructions.md`", "| `proceso-comun.md` | Escala del cambio, alcance, no inventar, todo queda escrito, memoria de decisiones y cierre. Siempre. |")
        text = line_if(text, "| `graphify.instructions.md`", "| `graphify.md` | El grafo del proyecto: consultarlo antes y actualizarlo después. |")
    text = refs(text)
    for old, new in [("Cuestionador técnico", "cuestionador"), ("Ingeniero de diseño", "arquitecto"), ("Analista funcional", "analista"),
                     ("Probador funcional", "probador"), ("Faseador", "arquitecto"), ("Experto en bases de datos", "experto-bd"),
                     ("Ingeniero inverso", "ingeniero-inverso"), ("Diseñador de interfaz", "disenador-interfaz"),
                     ("Propón ejecutar", "Ejecuta"), ("propón ejecutar", "ejecuta"), ("**Propón `tools/", "**Ejecuta `tools/"),
                     ("Propón `tools/", "Ejecuta `tools/"), ("Puedes proponer `tools/", "Puedes ejecutar `tools/"),
                     ("el Cuestionador", "el cuestionador"), ("al Cuestionador", "al cuestionador"), ("del Cuestionador", "del cuestionador"),
                     ("el Probador", "el probador"), ("al Probador", "al probador"), ("del Probador", "del probador"),
                     ("el Orquestador", "el orquestador"), ("al Orquestador", "al orquestador"), ("del Orquestador", "del orquestador"),
                     ("`necesito_del_usuario`", "tu entrega («Pendiente»)")]:
        text = text.replace(old, new)
    return text


def line_if(text, start, new):
    return line(text, start, new) if any(row.startswith(start) for row in text.split("\n")) else text


BLOCKERS = re.compile(r"autoriz|arn[eé]s|guardi|canal |canal`|por el canal|`consulta-|contrato JSON|necesito_del_usuario|espera[rs]? (un sí|autor)|"
                      r"se propone[n]? (y|con)|pendientes? de autoriz|politica\.json|autorizados\.json|\.instructions\.md|\.agent\.md|py -3", re.I)


def blockers(path):
    """Líneas que aún huelen a freno o a algo que ya no existe, para revisarlas a mano."""
    for number, row in enumerate(path.read_text(encoding="utf-8").split("\n"), 1):
        if BLOCKERS.search(row):
            print(f"  {path.name}:{number}: {row.strip()[:230]}")
