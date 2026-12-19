#!/usr/bin/env python3
"""Trae o actualiza las skills de terceros que lleva el paquete (skills/externas/).

Uso:
  python actualizar_skills.py --comprobar          dice si hay versión nueva; no cambia nada
  python actualizar_skills.py                      actualiza todos los grupos
  python actualizar_skills.py --solo salesforce    actualiza un grupo (angular, react, perl, php, mysql, salesforce)

Solo copia archivos: nunca ejecuta nada de lo descargado. Los orígenes están en skills/externas/FUENTES.json.
Después de actualizar: lee `git diff` (son instrucciones de terceros que tus agentes seguirán), pasa las pruebas
(`python -m unittest discover -s pruebas`) y solo entonces haz commit. Necesita git y acceso a github.com.
"""

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE / "skills" / "externas"
IGNORE = shutil.ignore_patterns(".git", "node_modules", "__pycache__", "*.zip")


def git(*args, cwd=None):
    result = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if result.returncode:
        raise SystemExit(f"git {' '.join(args)}: {result.stderr.strip()}")
    return result.stdout.strip()


def recorded_commit(group: str) -> str:
    origin = BASE / group / "ORIGEN.md"
    if origin.is_file():
        for line in origin.read_text(encoding="utf-8").splitlines():
            if line.startswith("| Commit |"):
                return line.split("|")[2].strip().strip("`")
    return ""


def update(group: str, source: dict, only_check: bool) -> bool:
    repo = source["repo"]
    remote = git("ls-remote", f"https://github.com/{repo}.git", "HEAD").split()[0]
    mine = recorded_commit(group)
    state = "al día" if remote == mine else ("NUEVA versión" if mine else "sin copiar")
    print(f"{group:11} {repo:36} {mine[:9] or '-':9} → {remote[:9]}  {state}")
    if only_check or remote == mine:
        return remote != mine
    with tempfile.TemporaryDirectory() as temp:
        clone = Path(temp) / "origen"
        git("clone", "-q", "--depth", "1", f"https://github.com/{repo}.git", str(clone))
        commit = git("rev-parse", "HEAD", cwd=clone)
        root = clone / source["ruta"] if source["ruta"] else clone
        names = sorted(d.name for d in root.iterdir() if (d / "SKILL.md").is_file()) if source["skills"] == "*" else source["skills"]
        missing = [n for n in names if not (root / n / "SKILL.md").is_file()]
        if missing:
            raise SystemExit(f"{group}: ya no existen en el origen: {', '.join(missing)}. Revisa FUENTES.json.")
        target = BASE / group
        old = {d.name for d in target.iterdir() if d.is_dir()} if target.is_dir() else set()
        staging = Path(temp) / "nuevo"
        staging.mkdir()
        for name in names:
            shutil.copytree(root / name, staging / name, ignore=IGNORE)
        if source.get("licencia_archivo"):
            shutil.copy2(clone / source["licencia_archivo"], staging / "LICENSE")
        (staging / "ORIGEN.md").write_text(
            f"# Origen de las skills de `{group}`\n\nCopia sin cambios. No se edita a mano: se actualiza con `python actualizar_skills.py --solo {group}`.\n\n"
            f"| Dato | Valor |\n|---|---|\n| Repositorio | https://github.com/{repo} |\n| Commit | `{commit}` |\n| Copiado | {date.today().isoformat()} |\n"
            f"| Licencia | {source['licencia']} |\n| ¿Oficial? | {source['oficial']} |\n| Skills | {len(names)} |\n", encoding="utf-8")
        if target.exists():
            shutil.rmtree(target)
        shutil.move(str(staging), str(target))
        print(f"   copiadas {len(names)}; nuevas: {len(set(names) - old)}; quitadas en el origen: {sorted(old - set(names)) or '-'}")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--comprobar", action="store_true", help="solo dice si hay versión nueva")
    parser.add_argument("--solo", help="un grupo")
    args = parser.parse_args()
    sources = {k: v for k, v in json.loads((BASE / "FUENTES.json").read_text(encoding="utf-8")).items() if not k.startswith("_")}
    if args.solo and args.solo not in sources:
        return print("Grupos:", ", ".join(sources)) or 2
    changed = False
    for group, source in sources.items():
        if args.solo in (None, group):
            changed |= update(group, source, args.comprobar)
    if changed and not args.comprobar:
        print("\nLee `git diff` antes de aceptarlo, pasa las pruebas y haz commit.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
