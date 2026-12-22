#!/usr/bin/env python3
"""Instala el equipo de agentes en un proyecto.

    python instalar.py <proyecto> --java --oracle # lo común y las tecnologías que se indiquen
    python instalar.py <proyecto> --todo          # lo común y todas las tecnologías
    python instalar.py <proyecto>                 # solo lo común (o actualizar lo que ya hay)
    python instalar.py <proyecto> --simular       # solo dice qué haría
    python instalar.py <proyecto> --limpiar-viejo # quita antes el paquete anterior

Tecnologías: --python --java --oracle --frontend --arduino --power-automate --salesforce --c --perl --php.
Cada una copia su programador, sus reglas y, si las tiene, sus skills (Oracle APEX y las de terceros de skills/externas/).
Se suman a las que el proyecto ya tenga: para añadir una basta con repetir la orden con ella.

    … --orden-python "py -3"   orden o ruta de Python para los hooks (si no, se detecta sola)
    … --forzar                 sustituye archivos distintos que ya existan (guarda copia .antes)
    … --skills-todas           instala todas las skills de terceros (Salesforce trae 275; por defecto, las 23 del núcleo)
    … --sin-venv  --sin-grafo  --sin-gitignore

No sobrescribe archivos tuyos. Anota lo instalado en .agentes/instalado.json para que
desinstalar.py quite exactamente eso.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import venv
from pathlib import Path

import pythonorden

PACKAGE = Path(__file__).resolve().parent
TEMPLATE = PACKAGE / "plantilla"
VERSION = (PACKAGE / "VERSION").read_text(encoding="utf-8").strip()  # la versión del paquete se cambia solo en ese archivo
MANIFEST = ".agentes/instalado.json"
START = "# >>> equipo de agentes (lo gestiona instalar.py)"
END = "# <<< equipo de agentes"

for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


def digest(content: Path | bytes) -> str:
    """Huella del contenido, igual con finales de línea de Windows o de Linux."""
    data = content if isinstance(content, bytes) else content.read_bytes()
    return hashlib.sha1(data.replace(b"\r\n", b"\n")).hexdigest()[:16]


def read_manifest(project: Path) -> dict:
    try:
        return json.loads((project / MANIFEST).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


TECHNOLOGIES = ("python", "java", "oracle", "frontend", "arduino", "power-automate", "salesforce", "c", "perl", "php")
# Reglas de otra tecnología que los textos de esta citan: van con ella, sin su programador.
ALSO_RULES = {"salesforce": ("frontend",)}
TECH_FILE = re.compile(r"\.claude/(agents/programador-|rules/)(.+)\.md")


def technology_of(name: str) -> tuple[str, bool] | None:
    """(tecnología, es una regla) de un archivo de la plantilla; None si es común a todas."""
    match = TECH_FILE.fullmatch(name)
    if match:
        for technology in TECHNOLOGIES:
            if match.group(2) == technology or match.group(2).startswith(technology + "-"):
                return technology, match.group(1) == "rules/"
    return None


def wanted(name: str, technologies) -> bool:
    found = technology_of(name)
    if not found or found[0] in technologies:
        return True
    return found[1] and any(found[0] in ALSO_RULES.get(t, ()) for t in technologies)


def present(project: Path, previous: dict) -> list[str]:
    """Tecnologías que el proyecto ya tiene: su programador lo instalamos nosotros o es idéntico al del paquete."""
    found = []
    for technology in TECHNOLOGIES:
        name = f".claude/agents/programador-{technology}.md"
        if name in previous or ((project / name).is_file() and digest(project / name) == digest(TEMPLATE / name)):
            found.append(technology)
    return found


# Skills de terceros (skills/externas/, las trae actualizar_skills.py) que lleva cada tecnología
EXTERNAL_SKILLS = {"frontend": ("angular", "react"), "perl": ("perl",), "php": ("php", "mysql"), "salesforce": ("salesforce",)}


def external_skills(technologies, all_skills=False) -> list[tuple[Path, str]]:
    """(archivo, ruta en el proyecto) de las skills externas. De cada grupo, las del núcleo si FUENTES.json lo define; todas con all_skills."""
    base = PACKAGE / "skills" / "externas"
    try:
        sources = json.loads((base / "FUENTES.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    pairs, seen = [], set()
    for technology in technologies:
        for group in EXTERNAL_SKILLS.get(technology, ()):
            if group in seen or not (base / group).is_dir():
                continue
            seen.add(group)
            core = None if all_skills else sources.get(group, {}).get("nucleo")
            for skill in sorted(d for d in (base / group).iterdir() if d.is_dir()):
                if core is not None and skill.name not in core:
                    continue
                target = f".claude/skills/{skill.name}/"
                pairs += [(f, target + f.relative_to(skill).as_posix()) for f in sorted(skill.rglob("*")) if f.is_file()]
                if (base / group / "LICENSE").is_file():
                    pairs.append((base / group / "LICENSE", target + "LICENSE"))  # la licencia viaja con cada copia
    return pairs


def package_files(technologies=TECHNOLOGIES, all_skills=False) -> list[tuple[Path, str]]:
    """Lo común y lo de las tecnologías indicadas: (archivo del paquete, ruta en el proyecto)."""
    pairs = [(f, f.relative_to(TEMPLATE).as_posix()) for f in sorted(TEMPLATE.rglob("*"))
             if f.is_file() and "__pycache__" not in f.parts and ".agentes" not in f.parts]
    pairs = [(f, name) for f, name in pairs if wanted(name, technologies)]
    # La guía de estilo y los temas: los leen tools/check_estilo.py y la regla interfaz-cencora.md
    pairs += [(f, ".agentes/estilo/" + f.name) for f in sorted((PACKAGE / "estilo").glob("*")) if f.is_file()]
    if "oracle" in technologies:
        base = PACKAGE / "skills" / "oracle-apex" / "apex"
        pairs += [(f, ".claude/skills/apex/" + f.relative_to(base).as_posix()) for f in sorted(base.rglob("*")) if f.is_file()]
    pairs += external_skills(technologies, all_skills)
    return pairs


def copy_files(project: Path, pairs, previous: dict, force: bool, dry: bool, python: str):
    """Copia lo que falta o lo que instalamos antes y no has tocado. Devuelve (instalados, copiados, omitidos)."""
    installed, copied, skipped = {}, [], []
    for source, name in pairs:
        target = project / name
        data = pythonorden.render(name, source.read_bytes(), python)
        new = digest(data)
        if target.exists():
            current = digest(target)
            if current == new:  # idéntico al del paquete: es nuestro aunque se copiara a mano
                installed[name] = new
                continue
            ours = previous.get(name) == current
            if not ours and not force:
                skipped.append(name)
                if name in previous:
                    installed[name] = previous[name]
                continue
            if not ours and not dry:
                shutil.copy2(target, target.with_name(target.name + ".antes"))
        if not dry:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        installed[name] = new
        copied.append(name)
    return installed, copied, skipped


def retire_files(project: Path, previous: dict, installed: dict, dry: bool) -> list[str]:
    """Borra lo que instalamos antes, ya no está en el paquete y no has tocado."""
    gone = [name for name, mark in previous.items()
            if name not in installed and (project / name).is_file() and digest(project / name) == mark]
    if not dry:
        for name in gone:
            (project / name).unlink()
    return gone


def ignore_entries(installed: dict, own_claude: bool) -> list[str]:
    """Lo que no debe subir a git. doc/ no está: la documentación del proyecto sí se sube."""
    # .agentes/version.json es del proyecto (dónde figuran versión y fecha): ese sí se sube
    entries = [".agentes/*", "!.agentes/version.json", ".venv/", "graphify-out/", "__pycache__/", "*.antes", ".agentes-copia-*/"]
    if own_claude:
        entries.append(".claude/")
    entries += ["/" + name for name in sorted(installed)
                if not name.startswith(".agentes/") and not (own_claude and name.startswith(".claude/"))]
    return entries


def update_gitignore(project: Path, entries: list[str] | None, dry: bool) -> bool:
    """Escribe nuestro bloque en .gitignore; con entries=None lo quita. Devuelve si cambia."""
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
    if entries is not None:
        text += ("\n\n" if text else "") + "\n".join([START, *entries, END])
    text = text + "\n" if text else ""
    if text == old.replace("\r\n", "\n"):
        return False
    if not dry:
        if text:
            path.write_text(text, encoding="utf-8")
        else:
            path.unlink(missing_ok=True)
    return True


def tracked(project: Path, names) -> list[str]:
    """Archivos que git ya sigue: .gitignore no basta para que dejen de subirse."""
    # Se pide la lista entera y se filtra aquí: con las skills de Oracle son más de mil nombres
    # y Windows no admite una orden tan larga.
    result = subprocess.run(["git", "-c", "core.quotepath=false", "ls-files"],
                            cwd=project, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode != 0:
        return []
    ours, folders = set(names), (".agentes/", "graphify-out/", ".venv/")
    return [name for name in result.stdout.split("\n")[:-1]
            if (name in ours or name.startswith(folders)) and name != ".agentes/version.json"]


def venv_python(project: Path) -> Path:
    return project / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def ensure_venv(project: Path, dry: bool) -> str:
    """Devuelve 'creado', 'ya existía' o un aviso."""
    if venv_python(project).exists():
        return "ya existía"
    if (project / "venv").is_dir():
        return "hay una carpeta venv/ propia: no se crea otra"
    if not dry:
        venv.create(project / ".venv", with_pip=True)
    return "creado"


def ensure_graphify(project: Path, use_venv: bool, dry: bool) -> tuple[str | None, str]:
    """Busca graphify; si no está, lo instala en .venv. Devuelve (orden, mensaje)."""
    local = project / ".venv" / ("Scripts/graphify.exe" if os.name == "nt" else "bin/graphify")
    found = str(local) if local.exists() else shutil.which("graphify")
    if found:
        return found, f"ya instalado ({found})"
    if not use_venv or not venv_python(project).exists():
        return None, "no está instalado: pip install graphifyy"
    if dry:
        return None, "se instalaría en .venv"
    result = subprocess.run([str(venv_python(project)), "-m", "pip", "install", "-q", "graphifyy"],
                            capture_output=True, text=True, errors="replace")
    if result.returncode != 0:
        return None, "no se pudo instalar: " + result.stderr.strip()[-300:]
    return str(local), "instalado en .venv"


def vscode_hooks(project: Path, dry: bool) -> str | None:
    """Activa los hooks en VS Code sin tocar el resto de ajustes."""
    path = project / ".vscode" / "settings.json"
    try:
        current = json.loads(path.read_text(encoding="utf-8-sig")) if path.exists() else {}
    except ValueError:
        return 'añade a mano en .vscode/settings.json: "chat.useHooks": true'
    if "chat.useHooks" not in current and not dry:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({**current, "chat.useHooks": True}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return None


def main() -> int:
    # --help enseña las instrucciones enteras, no solo la primera línea
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("proyecto", type=Path)
    for flag in ("simular", "todo", *TECHNOLOGIES, "forzar", "limpiar-viejo", "skills-todas", "sin-venv", "sin-grafo", "sin-gitignore"):
        parser.add_argument("--" + flag, action="store_true")
    parser.add_argument("--orden-python", help='orden o ruta de Python para los hooks: "py -3" o C:\\Python312\\python.exe')
    args = parser.parse_args()
    project = args.proyecto.resolve()
    if not project.is_dir():
        parser.error(f"{project} no es una carpeta")
    if project == PACKAGE or PACKAGE in project.parents:
        parser.error("indica la carpeta de tu proyecto, no la del paquete")

    import desinstalar

    print(f"Equipo de agentes {VERSION}")
    if desinstalar.has_old(project):
        if not args.limpiar_viejo:
            print("Este proyecto tiene el paquete anterior, que seguiría frenando.\n"
                  "Repite con --limpiar-viejo (se guarda copia), o ejecuta: python desinstalar.py <proyecto> --solo-viejo")
            return 1
        desinstalar.remove(project, old=True, new=False, purge=False, dry=args.simular)

    dry = args.simular
    previous = read_manifest(project)
    python = pythonorden.detect(args.orden_python, previous.get("python"))
    print(f"Python para los hooks: {python}")
    own_claude = previous.get("claude_propio", not (project / ".claude").exists())
    # Las tecnologías pedidas se suman a las que el proyecto ya tiene: actualizar no quita ninguna.
    already = present(project, previous.get("archivos", {}))
    technologies = [t for t in TECHNOLOGIES if args.todo or getattr(args, t.replace("-", "_")) or t in already]
    print("Tecnologías: " + (", ".join(technologies) if technologies else
                             "ninguna, solo lo común. Para añadirlas: " + " ".join("--" + t for t in TECHNOLOGIES) + ", o --todo"))
    installed, copied, skipped = copy_files(project, package_files(technologies, args.skills_todas), previous.get("archivos", {}), args.forzar, dry, python)
    print(("SIMULACIÓN · " if dry else "") + f"{len(copied)} archivo(s) instalados o actualizados en {project}")
    for name in retire_files(project, previous.get("archivos", {}), installed, dry):
        print(f"  - retirado (ya no es parte del paquete): {name}")
    for name in skipped:
        print(f"  · sin tocar (ya existe y es distinto): {name}")
    if ".claude/settings.json" in skipped:
        print("  ATENCIÓN: sin nuestro .claude/settings.json NO hay protección ni control. Únelo a mano o usa --forzar.")

    warning = vscode_hooks(project, dry)
    if warning:
        print("  · " + warning)

    venv_state = "omitido"
    if not args.sin_venv:
        venv_state = ensure_venv(project, dry)
        print(f".venv: {venv_state}")

    if not args.sin_grafo:
        command, message = ensure_graphify(project, not args.sin_venv, dry)
        print(f"graphify: {message}")
        if command and not dry:
            result = subprocess.run([command, "update", "."], cwd=project, capture_output=True, text=True,
                                    encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
            print("  grafo generado en graphify-out/" if result.returncode == 0
                  else "  sin grafo todavía (se genera con: graphify update .)")

    if not dry:
        manifest = project / MANIFEST
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text(json.dumps({
            "version": VERSION, "archivos": installed, "claude_propio": own_claude, "python": python,
            "venv_creado": previous.get("venv_creado", False) or venv_state == "creado",
        }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if not args.sin_gitignore:
        entries = ignore_entries(installed, own_claude)
        if update_gitignore(project, entries, dry):
            print(".gitignore: " + ("se añadiría:\n    " + "\n    ".join(entries) if dry else "actualizado"))
        already = tracked(project, installed)
        if already:
            print(f"\n{len(already)} archivo(s) ya están en git y se seguirán subiendo. Para sacarlos sin borrarlos:\n"
                  "  git rm --cached " + " ".join(f'"{n}"' for n in already[:20]) + (" …" if len(already) > 20 else ""))

    if not dry and ".claude/settings.json" not in skipped:
        failed = pythonorden.check_hooks(project)
        if failed:
            print("\nATENCIÓN: el hook de seguridad NO rechaza en " + " ni en ".join(failed)
                  + ". Sin eso no hay protección: repite con --orden-python <ruta completa de python.exe>.")
            return 1
        print("Hook de seguridad comprobado: rechaza.")
    if not dry and any(t in EXTERNAL_SKILLS for t in technologies):
        print("\nSkills de terceros instaladas en .claude/skills/ (VS Code con GitHub Copilot también las lee desde ahí). "
              "Para actualizarlas, en el paquete: python actualizar_skills.py --comprobar. Detalle en skills/externas/ACTUALIZAR.md.")
    print("\nAbre una sesión nueva en el proyecto. /orquestador para un desarrollo (o /express para que no pare en las preguntas), /poc para una prueba rápida.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
