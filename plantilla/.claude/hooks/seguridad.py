"""Hook de seguridad: deja pasar o rechaza con el motivo. Nunca pregunta.

Sirve para Claude Code y para Copilot en VS Code. No depende del nombre de la
herramienta: mira la orden, las rutas y el texto que se va a escribir.
Sale con 2 para rechazar. Ante un fallo propio deja pasar, para no bloquear el trabajo.
Es una red contra descuidos, no una barrera contra quien quiera saltársela.
"""

import json
import os
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

COMMAND_KEYS = ("command", "cmd", "script")
PATH_KEYS = ("file_path", "filePath", "notebook_path", "path", "filepath")
TEXT_KEYS = ("content", "new_string", "newString", "new_str", "new_source", "file_text", "code", "newCode")
LIST_KEYS = ("edits", "replacements", "files")
WRITE_TOOL = re.compile(r"edit|write|create|replace|patch|insert|delete|rename|move", re.I)

SECRET_PATH = re.compile(
    r"(^|/)(\.env(\.(?!example$|sample$|template$)[\w.-]+)?|[^/]*\.(pem|key|p12|pfx|jks|keystore)|id_(rsa|ed25519)[^/]*)$"
    r"|(^|/)secrets/",
    re.I,
)
PROTECTED_PATH = re.compile(r"(^|/)(\.claude/(hooks(/|$)|settings(\.local)?\.json$)|\.github/hooks(/|$))", re.I)

# Órdenes que leen o copian el contenido de un archivo.
READER = r"\b(cat|type|gc|Get-Content|head|tail|less|more|cp|copy|Copy-Item|mv|Move-Item|source|grep|rg|sed|awk|findstr|Select-String|base64)\b"
SECRET_IN_COMMAND = re.compile(
    READER + r"[^|;&\n]*?(?<![\w-])"
    r"(\.env(?!\.(example|sample|template))(\.\w+)?(?![\w./\\-])|[\w.-]*\.(pem|p12|pfx|jks|keystore)\b|id_(rsa|ed25519)\b|secrets[/\\])",
    re.I,
)
PROTECTED = r"(\.claude[/\\](hooks|settings(\.local)?\.json)|\.github[/\\]hooks)"
TOUCH_PROTECTED = re.compile(
    r"(>{1,2}\s*[\"']?[^|;&\n]*?" + PROTECTED + r")"
    r"|\b(rm|del|erase|rmdir|mv|move|cp|copy|Remove-Item|Move-Item|Copy-Item|Set-Content|Add-Content|Out-File|tee|truncate|sed\s+-i)\b"
    r"[^|;&\n]*?" + PROTECTED,
    re.I,
)

SECRET_TOKENS = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r"|\bAKIA[0-9A-Z]{16}\b"
    r"|\bgh[pousr]_[A-Za-z0-9]{36}\b"
    r"|\bgithub_pat_[A-Za-z0-9_]{60,}"
    r"|\bsk-ant-[A-Za-z0-9_-]{20,}"
    r"|\bsk-[A-Za-z0-9]{32,}"
    r"|\bxox[abprs]-[A-Za-z0-9-]{10,}"
    r"|\bAIza[0-9A-Za-z_-]{35}"
)
ASSIGNED_SECRET = re.compile(
    r"\b[\w.-]*(password|passwd|pwd|secret|api[_-]?key|token|contrase[ñn]a)[\"']?\s*(=|:=|:)\s*[\"']([^\"'\s]{8,})[\"']",
    re.I,
)
PLACEHOLDER = re.compile(
    r"change[-_]?me|example|ejemplo|dummy|fake|test|prueba|xxx|\*\*\*|\$\{|\{\{|\{|<|^https?:|^/|password|passwd|contrase|secret|token|api[_-]?key",
    re.I,
)


class Blocked(Exception):
    """Acción rechazada; el mensaje dice por qué y qué hacer."""


def norm(path):
    """Ruta con barras normales, para comparar igual en Windows y Linux."""
    return str(path).strip().strip("\"'").replace("\\", "/")


def check_path(path, writing):
    path = norm(path)
    if SECRET_PATH.search(path):
        raise Blocked(f"'{path}' guarda secretos. No se lee ni se escribe; pide al usuario el dato que necesites.")
    if writing and PROTECTED_PATH.search(path):
        raise Blocked(f"'{path}' es parte de la protección. Solo lo cambia el usuario.")


def check_content(text):
    if SECRET_TOKENS.search(text):
        raise Blocked("El texto contiene una clave o token real. Léelo de una variable de entorno.")
    for match in ASSIGNED_SECRET.finditer(text):
        if not PLACEHOLDER.search(match.group(3)):
            raise Blocked(
                f"Parece una contraseña o token escrito en el código ({match.group(1)}). "
                "Léelo de una variable de entorno, o usa un valor de ejemplo como 'changeme'."
            )


def resolve(target, root):
    """Ruta absoluta de un destino, entendiendo ~ y las rutas /c/... de Git Bash."""
    target = norm(target)
    if os.name == "nt":
        target = re.sub(r"^/([a-zA-Z])(/|$)", r"\1:/", target)
    path = Path(os.path.expanduser(target))
    return Path(os.path.abspath(path if path.is_absolute() else root / path))


def check_delete_target(target, root):
    clean = norm(target)
    if re.search(r"\$|%\w+%", clean):
        raise Blocked(f"Borrado recursivo de '{clean}': usa una ruta escrita, sin variables.")
    # Un comodín se juzga por la carpeta que lo contiene.
    wildcard = "*" in clean or "?" in clean
    if wildcard:
        clean = re.split(r"[*?]", clean)[0].rsplit("/", 1)[0] if "/" in clean else "."
    path = resolve(clean or "/", root)
    temps = [Path(os.path.abspath(tempfile.gettempdir())), Path(os.path.abspath("/tmp"))]
    if any(temp in path.parents for temp in temps):
        return
    inside = root in path.parents or (wildcard and path == root and not norm(target).startswith("*"))
    if not inside or ".git" in path.parts:
        raise Blocked(f"Borrado recursivo de '{norm(target)}': solo se permite dentro del proyecto o en temporales.")


def check_command(command, root):
    if SECRET_IN_COMMAND.search(command):
        raise Blocked("La orden lee o copia un archivo de secretos.")
    if TOUCH_PROTECTED.search(command):
        raise Blocked("La orden modifica la protección (.claude/hooks o settings). Solo lo cambia el usuario.")
    check_content(command)
    for segment in re.split(r"&&|\|\||[;|\n]", command):
        words = re.findall(r"\"[^\"]*\"|'[^']*'|\S+", segment)
        if not words:
            continue
        if re.search(r"\bgit\b(\s+-C\s+\S+)?\s+reset\b.*\s--hard\b", segment):
            raise Blocked("'git reset --hard' descarta trabajo. Usa 'git stash' o 'git restore <archivo>'.")
        if re.search(r"\bgit\b(\s+-C\s+\S+)?\s+push\b", segment) and any(
            w == "--force" or re.fullmatch(r"-[a-zA-Z]*f[a-zA-Z]*", w) or w.startswith("+") for w in words
        ):
            raise Blocked("Push forzado. Haz un push normal, o usa --force-with-lease si es tu rama.")
        name = words[0].lower()
        args = words[1:]
        flags = [a.lower() for a in args if a.startswith("-") or re.fullmatch(r"/[a-zA-Z]", a)]
        recursive = (
            (name == "rm" and any(re.fullmatch(r"-[a-z]*r[a-z]*|--recursive|-rec\w*", f) for f in flags))
            or (name in ("remove-item", "ri", "del", "erase") and any(f.startswith("-rec") or f == "/s" for f in flags))
            or (name in ("rmdir", "rd") and any(f.startswith("-rec") or f == "/s" for f in flags))
        )
        if recursive:
            targets = [a for a in args if not a.startswith("-") and not re.fullmatch(r"/[a-zA-Z]", a)]
            for target in targets:
                for item in target.split(","):
                    if item:
                        check_delete_target(item, root)


def check_frozen_tests(event, paths, root):
    """Un programador no edita las pruebas con un rojo de tools/tdd.py aún sin su verde."""
    if not str(event.get("agent_type") or "").startswith("programador"):
        return
    frozen = set()
    for record in root.glob("doc/pruebas/unitarias/*/*.json"):
        try:
            data = json.loads(record.read_text(encoding="utf-8"))
            if "verde" not in data:
                frozen.update(resolve(p["ruta"], root) for p in data["rojo"]["pruebas"])
        except (OSError, ValueError, KeyError, TypeError):
            continue
    for path in paths:
        if resolve(path, root) in frozen:
            raise Blocked(f"'{norm(path)}' es una prueba del probador pendiente de verde. Cambia el código, no la prueba; "
                          "si la prueba está mal, dilo en tu entrega.")


def check(event, root):
    """Lanza Blocked si la llamada a la herramienta no debe ejecutarse."""
    tool = str(event.get("tool_name") or event.get("toolName") or "")
    data = event.get("tool_input", event.get("toolArgs", {}))
    if isinstance(data, str):
        data = json.loads(data)
    if not isinstance(data, dict):
        return

    items = [data]
    for key in LIST_KEYS:
        value = data.get(key)
        if isinstance(value, list):
            items += [v if isinstance(v, dict) else {"path": v} for v in value]

    texts = [str(i[k]) for i in items for k in TEXT_KEYS if isinstance(i.get(k), str)]
    paths = [str(i[k]) for i in items for k in PATH_KEYS if isinstance(i.get(k), str)]
    writing = bool(texts) or bool(WRITE_TOOL.search(tool))

    # Formato de parche: las rutas y las líneas nuevas van dentro de un solo texto.
    for key in ("patch", "input"):
        patch = data.get(key)
        if isinstance(patch, str) and "*** " in patch:
            writing = True
            paths += re.findall(r"^\*\*\* (?:Add|Update|Delete) File: (.+)$", patch, re.M)
            texts.append("\n".join(line[1:] for line in patch.splitlines() if line.startswith("+")))

    for path in paths:
        check_path(path, writing)
    if writing:
        check_frozen_tests(event, paths, root)
    for text in texts:
        check_content(text)
    for key in COMMAND_KEYS:
        if isinstance(data.get(key), str):
            check_command(data[key], root)


def note(reason, event):
    """Anota el rechazo para el historial. Si no se puede, el rechazo sigue en pie."""
    try:
        import registro

        registro.append("guardia.jsonl", {"decision": "bloquear", "rol": event.get("agent_type") or "orquestador", "motivo": registro.clean(reason)})
    except Exception:
        pass


def main():
    event = {}
    try:
        event = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        root = Path(os.path.abspath(os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or os.getcwd()))
        check(event, root)
    except Blocked as reason:
        note(str(reason), event)
        # La segunda línea evita lo visto en la primera prueba real: tras un rechazo, el agente se puso a retomar trabajo pendiente.
        sys.stderr.buffer.write((f"Rechazado por seguridad: {reason}\n"
                                 "Dilo en tu respuesta. Si era lo único que te pedían, termina ahí: no empieces otro trabajo por esto.\n").encode("utf-8"))
        sys.exit(2)
    except Exception as error:  # un fallo del hook no debe parar el trabajo
        sys.stderr.write(f"seguridad.py fallo y no ha revisado la accion: {error!r}\n")
    sys.exit(0)


if __name__ == "__main__":
    main()
