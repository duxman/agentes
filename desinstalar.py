#!/usr/bin/env python3
"""Quita del proyecto el equipo de agentes, el nuevo y el anterior.

    python desinstalar.py <proyecto>                # quita los dos
    python desinstalar.py <proyecto> --simular      # solo dice qué haría
    python desinstalar.py <proyecto> --solo-viejo   # o --solo-nuevo
    python desinstalar.py <proyecto> --purgar       # además borra graphify-out/ y el .venv que creamos

Nada se pierde: lo retirado se mueve a .agentes-copia-<fecha>/ dentro del proyecto, que git ignora.
No toca doc/: la documentación es tuya.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import sys
from pathlib import Path

import instalar

LEGACY = json.loads((instalar.PACKAGE / "legado.json").read_text(encoding="utf-8"))
# Carpetas donde solo escribía el paquete viejo: ahí basta con que coincida el nombre.
OWN_FOLDERS = (".github/agents/", ".github/instructions/", ".github/hooks/", ".claude/agents/", ".claude/commands/")
PROJECT_OWN = ".agentes/version.json"  # lo escribe el proyecto (dónde figuran versión y fecha): no es nuestro, no se retira
VSCODE_OLD = {"chat.editor.localAgent.enabled": True, "chat.defaultToCopilotHarness": False,
              "chat.editor.preferCopilotHarness": False, "chat.subagents.allowInvocationsFromSubagents": True}


def has_old(project: Path) -> bool:
    return (project / ".agentes" / "politica.json").exists() or (project / "tools" / "guardia.py").exists()


def old_files(project: Path, installed: dict) -> tuple[list[str], list[str]]:
    """(seguros de quitar, con nombre del paquete viejo pero contenido que no reconocemos)."""
    remove, doubtful = [], []
    for name, hashes in LEGACY.items():
        path = project / name
        if not path.is_file():
            continue
        content = instalar.digest(path)
        if installed.get(name) == content:  # es del paquete nuevo y no se pide quitarlo
            continue
        if content in hashes or (name.startswith(OWN_FOLDERS) and has_old(project)):
            remove.append(name)
        elif name == ".claude/settings.json" and any(s in path.read_text(encoding="utf-8", errors="replace")
                                                     for s in ("guardia.py", "express.py")):
            remove.append(name)
        elif name == "CLAUDE.md" and "proceso-comun.instructions.md" in path.read_text(encoding="utf-8", errors="replace"):
            remove.append(name)
        elif name != "CLAUDE.md" and name != ".claude/settings.json" and name not in installed:
            doubtful.append(name)
    state = project / ".agentes"
    if state.is_dir():
        remove += [f.relative_to(project).as_posix() for f in state.rglob("*")
                   if f.is_file() and f.relative_to(project).as_posix() not in (instalar.MANIFEST, PROJECT_OWN, *remove, *installed)
                   and "registro" not in f.parts]
        if has_old(project):  # el registro viejo se va con el paquete viejo
            remove += [f.relative_to(project).as_posix() for f in (state / "registro").rglob("*") if f.is_file()]
    return sorted(set(remove)), sorted(doubtful)


def new_files(project: Path) -> list[str]:
    manifest = instalar.read_manifest(project)
    if manifest:
        names = [n for n in manifest.get("archivos", {}) if (project / n).is_file()]
    else:  # instalado a mano: solo lo que es idéntico a la plantilla
        names = [name for source, name in instalar.package_files()
                 if (project / name).is_file() and instalar.digest(project / name) == instalar.digest(source)]
    state = project / ".agentes"
    if manifest and state.is_dir():
        names += [f.relative_to(project).as_posix() for f in state.rglob("*")
                  if f.is_file() and f.relative_to(project).as_posix() != PROJECT_OWN]
    return names


def prune(project: Path, names) -> None:
    """Borra las carpetas que se quedan vacías."""
    for name in names:
        for folder in (project / name).parents:
            if folder == project or not folder.is_dir():
                continue
            cache = folder / "__pycache__"
            if cache.is_dir():
                shutil.rmtree(cache)
            if not any(folder.iterdir()):
                folder.rmdir()


def clean_vscode(project: Path, dry: bool) -> None:
    path = project / ".vscode" / "settings.json"
    if not path.is_file():
        return
    try:
        current = json.loads(path.read_text(encoding="utf-8-sig"))
    except ValueError:
        print("  · revisa a mano .vscode/settings.json (no es JSON estricto)")
        return
    drop = [k for k, v in VSCODE_OLD.items() if current.get(k, object()) == v]
    if drop:
        print("  - .vscode/settings.json: " + ", ".join(drop))
        if not dry:
            for key in drop:
                del current[key]
            path.write_text(json.dumps(current, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def remove(project: Path, old: bool, new: bool, purge: bool, dry: bool) -> None:
    manifest = instalar.read_manifest(project)
    installed = manifest.get("archivos", {})
    names, doubtful = [], []
    was_old = has_old(project)
    if old:
        names, doubtful = old_files(project, {} if new else installed)
    if new:
        names = sorted(set(names) | set(new_files(project)))

    doubtful = [name for name in doubtful if name not in names]

    backup = project / f".agentes-copia-{dt.datetime.now():%Y%m%d-%H%M%S-%f}"
    print(("SIMULACIÓN · " if dry else "") + f"{len(names)} archivo(s) a retirar de {project}")
    for name in names:
        print("  - " + name)
    if not dry and names:
        for name in names:
            target = backup / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(project / name), str(target))
        (backup / ".gitignore").write_text("*\n", encoding="utf-8")
        prune(project, names)
        print(f"Copia en {backup.name}/")
    if old and was_old:
        clean_vscode(project, dry)
    if new:
        instalar.update_gitignore(project, None, dry)
        if purge:
            targets = ["graphify-out"] + ([".venv"] if manifest.get("venv_creado") else [])
            for folder in targets:
                if (project / folder).is_dir():
                    print(f"  - {folder}/ (borrado, sin copia: se puede volver a generar)")
                    if not dry:
                        shutil.rmtree(project / folder)
    if doubtful:
        print("\nSin tocar: se llaman como archivos del paquete viejo, pero su contenido no es ninguno conocido:")
        for name in doubtful:
            print("  ? " + name)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("proyecto", type=Path)
    for flag in ("simular", "solo-viejo", "solo-nuevo", "purgar"):
        parser.add_argument("--" + flag, action="store_true")
    args = parser.parse_args()
    project = args.proyecto.resolve()
    if not project.is_dir():
        parser.error(f"{project} no es una carpeta")
    if project == instalar.PACKAGE or instalar.PACKAGE in project.parents:
        parser.error("indica la carpeta de tu proyecto, no la del paquete")
    if args.solo_viejo and args.solo_nuevo:
        parser.error("elige --solo-viejo o --solo-nuevo, no los dos")
    remove(project, old=not args.solo_nuevo, new=not args.solo_viejo, purge=args.purgar, dry=args.simular)
    return 0


if __name__ == "__main__":
    sys.exit(main())
