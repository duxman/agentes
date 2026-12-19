#!/usr/bin/env python3
"""Activa (o quita) el equipo de agentes del plugin en un proyecto.

    python activar.py <proyecto>                 # escribe AGENTS.md, CLAUDE.md, .claude/settings.json y .agentes/instalado.json
    python activar.py <proyecto> --quitar        # quita exactamente eso (lo que hayas cambiado tú se deja)
    … --python "py -3"     orden de Python que llevará AGENTS.md (por defecto, python)
    … --forzar             sustituye archivos distintos que ya existan (guarda copia .antes)

Los hooks no van al proyecto: los trae el plugin y no hacen nada donde no exista .agentes/instalado.json.
Solo biblioteca estándar. Compatible con desinstalar.py del paquete (mismo instalado.json).
"""
import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST = ".agentes/instalado.json"
START = "# >>> equipo de agentes (lo gestiona instalar.py)"
END = "# <<< equipo de agentes"
MARK = "Orden de Python en este equipo: `{}`."


def digest(data: bytes) -> str:
    return hashlib.sha1(data.replace(b"\r\n", b"\n")).hexdigest()[:16]


def gitignore(project: Path, entries):
    path = project / ".gitignore"
    old = path.read_text(encoding="utf-8-sig") if path.exists() else ""
    kept, inside = [], False
    for line in old.splitlines():
        if line == START:
            inside = True
        elif line == END:
            inside = False
        elif not inside:
            kept.append(line)
    text = "\n".join(kept).rstrip("\n")
    if entries:
        text += ("\n\n" if text else "") + "\n".join([START, *entries, END])
    text = text + "\n" if text else ""
    if text:
        path.write_text(text, encoding="utf-8")
    else:
        path.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("proyecto", type=Path)
    parser.add_argument("--quitar", action="store_true")
    parser.add_argument("--forzar", action="store_true")
    parser.add_argument("--python", default="python")
    args = parser.parse_args()
    project = args.proyecto.resolve()
    if not project.is_dir():
        parser.error(f"{project} no es una carpeta")
    try:
        manifest = json.loads((project / MANIFEST).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        manifest = {}

    if args.quitar:
        for name, mark in manifest.get("archivos", {}).items():
            path = project / name
            if path.is_file() and digest(path.read_bytes()) == mark:
                path.unlink()
                print("  - " + name)
            elif path.is_file():
                print("  · sin tocar (lo has cambiado tú): " + name)
        (project / MANIFEST).unlink(missing_ok=True)
        gitignore(project, None)
        for folder in (project / ".agentes", project / ".claude"):
            if folder.is_dir() and not any(folder.iterdir()):
                folder.rmdir()
        return 0

    base = HERE / "proyecto"
    agents = (base / "AGENTS.md").read_text(encoding="utf-8").replace(MARK.format("python"), MARK.format(args.python))
    files = {
        "AGENTS.md": agents.encode("utf-8"),
        "CLAUDE.md": (base / "CLAUDE.md").read_bytes(),
        ".claude/settings.json": (base / "permisos.json").read_bytes(),
    }
    own_claude = manifest.get("claude_propio", not (project / ".claude").exists())
    installed = {}
    for name, data in files.items():
        target, new = project / name, digest(data)
        if target.exists() and digest(target.read_bytes()) != new:
            mine = manifest.get("archivos", {}).get(name) == digest(target.read_bytes())
            if not mine and not args.forzar:
                print(f"  · sin tocar (ya existe y es distinto): {name}")
                continue
            if not mine:
                shutil.copy2(target, target.with_name(target.name + ".antes"))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        installed[name] = new
        print("  + " + name)
    (project / MANIFEST).parent.mkdir(parents=True, exist_ok=True)
    (project / MANIFEST).write_text(json.dumps({
        "version": (HERE / "VERSION").read_text(encoding="utf-8").strip() if (HERE / "VERSION").is_file() else "",
        "modo": "plugin", "archivos": installed, "claude_propio": own_claude, "python": args.python, "venv_creado": False,
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    entries = [".agentes/*", "!.agentes/version.json", "*.antes", ".agentes-copia-*/"]
    entries += (["/.claude/"] if own_claude else []) + ["/" + n for n in sorted(installed) if not (own_claude and n.startswith(".claude/"))]
    gitignore(project, entries)
    print("Equipo activado. Abre una sesión nueva en el proyecto: /agentes:orquestador o /agentes:poc.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
