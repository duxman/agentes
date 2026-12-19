#!/usr/bin/env python3
"""Quita del usuario la instalación global del equipo de agentes (la de instalar_global.py).

    python desinstalar_global.py                 # quita lo del usuario y avisa de los proyectos activados
    python desinstalar_global.py --proyectos     # además desactiva el equipo en cada proyecto activado
    python desinstalar_global.py --simular       # solo dice qué haría
    python desinstalar_global.py --home <carpeta>  # otra carpeta de usuario (para pruebas)

Nada se pierde: lo retirado se mueve a HOME/.claude/agentes-copia-<fecha>/.
Solo se quita lo que instalamos y no has tocado; un archivo que has cambiado se deja donde está.
De HOME/.claude/settings.json se quitan solo nuestros hooks; el resto de tus ajustes no se toca.
Para quitar el equipo de UN proyecto sin tocar el usuario:  python instalar_global.py --desactivar <proyecto>
Para el equipo instalado en local con instalar.py:          python desinstalar.py <proyecto>
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import sys
from pathlib import Path

import desinstalar
import instalar
import instalar_global as g

for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


def prune(base: Path) -> None:
    """Borra las carpetas vacías (y las cachés de Python) que deja la instalación, de dentro a fuera."""
    if not base.is_dir():
        return
    for folder in sorted((p for p in base.rglob("*") if p.is_dir()), key=lambda p: len(p.parts), reverse=True):
        if folder.name == "__pycache__":
            shutil.rmtree(folder, ignore_errors=True)
        elif not any(folder.iterdir()):
            folder.rmdir()
    if base.is_dir() and not any(base.iterdir()):
        base.rmdir()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--simular", action="store_true")
    parser.add_argument("--proyectos", action="store_true")
    parser.add_argument("--home", type=Path, default=Path.home())
    args = parser.parse_args()
    home, dry = args.home.resolve(), args.simular
    manifest = g.read_manifest(home)
    if not manifest:
        print(f"No hay instalación global en {home} (no existe {g.MANIFEST}).")
        return 0

    sim = "SIMULACIÓN · " if dry else ""
    backup = home / ".claude" / f"agentes-copia-{dt.datetime.now():%Y%m%d-%H%M%S-%f}"
    gone, touched = [], []
    for name, mark in manifest.get("archivos", {}).items():
        path = home / name
        if not path.is_file():
            continue
        (gone if instalar.digest(path) == mark else touched).append(name)
    print(f"{sim}{len(gone)} archivo(s) a retirar de {home / '.claude'}")
    if not dry:
        for name in [*gone, g.MANIFEST]:
            source = home / name
            if source.is_file():
                target = backup / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(source), str(target))
        if backup.is_dir():
            (backup / ".gitignore").write_text("*\n", encoding="utf-8")
            print(f"Copia en {backup.relative_to(home).as_posix()}/")
        prune(home / g.SUPPORT)
        for kind in ("agents", "skills"):
            prune(home / ".claude" / kind)
    for name in touched:
        print(f"  · sin tocar (lo has cambiado tú): {name}")

    path = home / ".claude" / "settings.json"
    if path.is_file():
        warning = g.merge_settings(home, None, dry)
        if warning:
            print("  · " + warning)
        else:
            print(f"{sim}hooks del equipo quitados de {path.name}")
            if not dry and manifest.get("settings_creado"):
                try:
                    if json.loads(path.read_text(encoding="utf-8")) == {}:
                        path.unlink()
                        print("  - settings.json (lo habíamos creado nosotros y ha quedado vacío)")
                except (OSError, ValueError):
                    pass
            antes = path.with_name(g.BACKUP_SETTINGS)
            if antes.is_file() and not dry:
                print(f"  · queda {antes.name}: tu settings.json de antes de instalar. Bórralo cuando quieras.")

    projects = [Path(p) for p in manifest.get("proyectos", []) if Path(p).is_dir()]
    if projects:
        if args.proyectos:
            for project in projects:
                print(f"\nDesactivando el equipo en {project}")
                desinstalar.remove(project, old=False, new=True, purge=False, dry=dry)
        else:
            print("\nSiguen activados estos proyectos, con AGENTS.md y permisos que ya no tienen equipo detrás:")
            for project in projects:
                print(f"  python desinstalar.py \"{project}\" --solo-nuevo")
            print("O repite esta orden con --proyectos.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
