#!/usr/bin/env python3
"""Instala el equipo de agentes UNA VEZ en tu usuario y lo activa en los proyectos que quieras.

    python instalar_global.py --todo                     # instala en tu usuario (lo común y todas las tecnologías)
    python instalar_global.py --java --oracle            # lo común y solo esas tecnologías
    python instalar_global.py --activar C:\\desarrollo\\mi-proyecto   # activa el equipo en un proyecto
    python instalar_global.py --desactivar C:\\desarrollo\\mi-proyecto
    python instalar_global.py --simular                  # solo dice qué haría

Se puede hacer todo en una orden:  python instalar_global.py --todo --activar <proyecto> --activar <otro>

Qué queda y dónde (HOME es tu carpeta de usuario):
  HOME/.claude/agents/ y HOME/.claude/skills/   agentes y /orquestador, /poc, /tdd, … (sirven en todos los proyectos)
  HOME/.claude/agentes/                         tools, reglas, formatos, ejemplos, estilo y hooks (nada de esto se carga solo)
  HOME/.claude/settings.json                    SOLO los hooks, con la puerta: no hacen nada donde no hayas activado el equipo
Un proyecto activado lleva solo AGENTS.md, CLAUDE.md, .claude/settings.json (permisos, sin hooks) y .agentes/instalado.json.

    … --orden-python "py -3"   orden o ruta de Python para los hooks (si no, se detecta sola)
    … --forzar                 sustituye archivos distintos que ya existan (guarda copia .antes)
    … --migrar                 al activar, quita antes la instalación local del proyecto (instalar.py)
    … --limpiar-viejo          al activar, quita antes el paquete anterior a la 3.0
    … --sin-venv --sin-grafo --sin-gitignore   como en instalar.py
    … --home <carpeta>         otra carpeta de usuario (para pruebas)

Quitarlo todo: python desinstalar_global.py
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import desinstalar
import instalar
import pythonorden

PACKAGE = instalar.PACKAGE
TEMPLATE = instalar.TEMPLATE
VERSION = instalar.VERSION
SUPPORT = ".claude/agentes"                      # dentro de HOME
MANIFEST = SUPPORT + "/instalado-global.json"    # dentro de HOME
HOOK_MARK = SUPPORT + "/hooks/puerta.py"         # lo que reconoce nuestras entradas en settings.json
USER_HOOKS = ("seguridad", "registro", "verificar")
BACKUP_SETTINGS = "settings.json.antes-agentes"

for stream in (sys.stdout, sys.stderr):
    try:
        stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

# La raíz del proyecto de las herramientas que la sacaban de dónde están: aquí están fuera del proyecto.
ROOT_EXPR = ('next((q for q in (lambda p: (p, *p.parents))(Path(__import__("os").environ.get("CLAUDE_PROJECT_DIR") '
             'or Path.cwd()).resolve()) if (q / ".agentes" / "instalado.json").is_file()), Path.cwd())')
PATCHES = {
    "tools/check_estilo.py": [
        ("RAIZ = Path(__file__).resolve().parents[1]", "RAIZ = " + ROOT_EXPR),
        ('for c in (RAIZ / ".agentes" / "estilo", RAIZ / "estilo"):',
         'for c in (Path(__file__).resolve().parents[1] / "estilo", RAIZ / ".agentes" / "estilo", RAIZ / "estilo"):'),
    ],
    "tools/historial.py": [("RAIZ = Path(__file__).resolve().parent.parent", "RAIZ = " + ROOT_EXPR)],
    "tools/check_umbral_comite.py": [("RAIZ = Path(__file__).resolve().parent.parent", "RAIZ = " + ROOT_EXPR)],
    ".claude/hooks/verificar.py": [('script = ROOT / "tools" / tool', 'script = Path(__file__).resolve().parents[1] / "tools" / tool')],
}


def plain(path: Path) -> str:
    """Ruta con barras normales y, si se puede, sin espacios: va escrita dentro de textos y órdenes."""
    text = path.as_posix()
    if " " in text and os.name == "nt":
        text = Path(pythonorden.short_path(str(path))).as_posix()
    return text


def destination(name: str, source: Path) -> str:
    """Dónde va en HOME un archivo de la plantilla (o de las skills de tecnología)."""
    if not source.is_relative_to(TEMPLATE):  # skills de Oracle y Salesforce: se leen por ruta, no se cargan solas
        return f"{SUPPORT}/skills/{name.removeprefix('.claude/skills/')}"
    if name in ("AGENTS.md", "CLAUDE.md"):
        return f"{SUPPORT}/proyecto/{name}"
    if name.startswith((".claude/agents/", ".claude/skills/")):
        return name
    for kind in ("rules", "formatos", "ejemplos", "hooks"):
        if name.startswith(f".claude/{kind}/"):
            return f"{SUPPORT}/{kind}/{name.split('/', 2)[2]}"
    if name.startswith("tools/"):
        return f"{SUPPORT}/{name}"
    raise SystemExit(f"No sé dónde poner «{name}» en la instalación global: actualiza instalar_global.py.")


def rewrite(text: str, support: str, agents: str) -> str:
    """Las rutas del proyecto (.claude/formatos/…, tools/…) pasan a ser rutas absolutas del equipo.
    support: carpeta de tools, reglas, formatos…; agents: carpeta de los agentes."""
    text = re.sub(r"(?<![\w/.-])\.claude/(rules|formatos|ejemplos|hooks)/", lambda m: f"{support}/{m.group(1)}/", text)
    text = re.sub(r"(?<![\w/.-])\.claude/skills/(apex|sf-[\w-]+)/", lambda m: f"{support}/skills/{m.group(1)}/", text)
    skills = agents.rsplit("/", 1)[0] + "/skills"  # las skills viven junto a los agentes
    text = re.sub(r"(?<![\w/.-])\.claude/skills/(orquestador|poc|tdd|express|pruebas-carga|mcp-gateway-corporativo|vulnerabilidades)/",
                  lambda m: f"{skills}/{m.group(1)}/", text)
    text = re.sub(r"(?<![\w/.-])\.claude/agents/", f"{agents}/", text)
    text = re.sub(r"(?<![\w/.-])\.agentes/estilo(?![\w-])", f"{support}/estilo", text)
    return re.sub(r"(?<![\w/.-])tools/", f"{support}/tools/", text)


def render(name: str, source: Path, support: str, agents: str, python: str) -> bytes:
    data = source.read_bytes()
    if not source.is_relative_to(TEMPLATE) and not source.is_relative_to(PACKAGE / "estilo"):
        return data
    data = pythonorden.render(name, data, python) if name == "AGENTS.md" else data
    for old, new in PATCHES.get(name, []):
        text = data.decode("utf-8")
        if old not in text:
            raise SystemExit(f"{name} ya no contiene «{old[:60]}…»: actualiza PATCHES en instalar_global.py.")
        data = text.replace(old, new).encode("utf-8")
    if name.endswith(".md") and source.is_relative_to(TEMPLATE):
        data = rewrite(data.decode("utf-8"), support, agents).encode("utf-8")
    return data


def global_files(technologies, home: str, python: str) -> dict[str, bytes]:
    """{ruta relativa a HOME: contenido} de lo que se instala en el usuario."""
    files = {}
    for source, name in instalar.package_files(technologies):
        if name == ".claude/settings.json":
            continue  # los hooks van al settings del usuario y los permisos, al de cada proyecto
        if name.startswith(".agentes/estilo/"):
            target = f"{SUPPORT}/estilo/{name.removeprefix('.agentes/estilo/')}"
        else:
            target = destination(name, source)
        files[target] = render(name, source, f"{home}/{SUPPORT}", f"{home}/.claude/agents", python)
    files[f"{SUPPORT}/hooks/puerta.py"] = (PACKAGE / "puerta.py").read_bytes()
    return files


def read_manifest(home: Path) -> dict:
    try:
        return json.loads((home / MANIFEST).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def copy_global(home: Path, files: dict[str, bytes], previous: dict, force: bool, dry: bool):
    installed, copied, skipped = {}, [], []
    for name, data in sorted(files.items()):
        target, new = home / name, instalar.digest(data)
        if target.exists():
            current = instalar.digest(target)
            if current == new:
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


def hook_groups(python: str, home: str) -> dict:
    """Los hooks de la plantilla, pasando por la puerta, listos para el settings.json del usuario."""
    template = json.loads((TEMPLATE / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
    gate = f"{home}/{HOOK_MARK}"
    out = {}
    for event, groups in template.items():
        out[event] = []
        for group in groups:
            hooks = []
            for hook in group["hooks"]:
                name = re.search(r"hooks'?,\s*'(\w+)\.py'", hook["command"]).group(1)
                command = f'{python} "{gate}" {name}'
                entry = {"type": "command", "command": command, "timeout": hook.get("timeout", 15)}
                if python.startswith('"'):  # PowerShell necesita & delante de una ruta entre comillas
                    entry["windows"] = entry["powershell"] = f'& {python} "{gate}" {name}'
                hooks.append(entry)
            out[event].append({**{k: v for k, v in group.items() if k != "hooks"}, "hooks": hooks})
    return out


def ours(group: dict) -> bool:
    return any(HOOK_MARK in hook.get("command", "") for hook in group.get("hooks", []))


def merge_settings(home: Path, groups: dict | None, dry: bool) -> str | None:
    """Pone (o, con groups=None, quita) SOLO nuestros hooks en HOME/.claude/settings.json. Devuelve un aviso si no puede."""
    path = home / ".claude" / "settings.json"
    existed = path.exists()
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig")) if existed else {}
    except ValueError:
        return f"{path} no es JSON estricto: no lo toco. Añade a mano los hooks (ver instalar_global.py)."
    hooks = data.setdefault("hooks", {})
    for event in list(hooks):
        hooks[event] = [g for g in hooks[event] if not ours(g)]
    for event, new in (groups or {}).items():
        hooks.setdefault(event, []).extend(new)
    for event in [e for e, g in hooks.items() if not g]:
        del hooks[event]
    if not hooks:
        del data["hooks"]
    if dry:
        return None
    if existed and groups is not None and not (path.with_name(BACKUP_SETTINGS)).exists():
        shutil.copy2(path, path.with_name(BACKUP_SETTINGS))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return None


def check_gate(home: Path, project: Path, python: str) -> list[str]:
    """Ejecuta el hook de seguridad como lo hará Claude Code. Devuelve lo que falla."""
    try:
        settings = json.loads((home / ".claude" / "settings.json").read_text(encoding="utf-8"))
        group = next(g for g in settings["hooks"]["PreToolUse"] if ours(g))
        command = group["hooks"][0]["command"]
    except (OSError, ValueError, KeyError, StopIteration):
        return ["no encuentro el hook en settings.json"]
    event = json.dumps({"tool_name": "Bash", "tool_input": {"command": "git reset --hard"}}).encode()
    env = {**pythonorden.clean_env(), "PYTHONDONTWRITEBYTECODE": "1", "AGENTES_REGISTRO": str(project / ".agentes" / "comprobacion")}
    failed = []
    outside = project.parent / "fuera-del-equipo"
    outside.mkdir(exist_ok=True)
    for label, folder, expected in (("rechaza en el proyecto activado", project, 2), ("deja pasar fuera del equipo", outside, 0)):
        shell = ["sh", "-c", command]
        if os.name == "nt":
            git = shutil.which("git")
            bash = Path(git).resolve().parents[1] / "bin" / "bash.exe" if git else None
            shell = [str(bash), "-c", command] if bash and bash.is_file() else ["powershell", "-NoProfile", "-Command", command]
        try:
            code = subprocess.run(shell, input=event, cwd=folder, env={**env, "CLAUDE_PROJECT_DIR": str(folder)},
                                  capture_output=True, timeout=60).returncode
        except (OSError, subprocess.TimeoutExpired):
            code = None
        if code != expected:
            failed.append(label)
    shutil.rmtree(project / ".agentes" / "comprobacion", ignore_errors=True)
    outside.rmdir()
    return failed


def activate(home: Path, project: Path, args, python: str, manifest: dict) -> int:
    dry = args.simular
    if not project.is_dir():
        print(f"{project} no es una carpeta")
        return 1
    if project == PACKAGE or PACKAGE in project.parents:
        print("indica la carpeta de tu proyecto, no la del paquete")
        return 1
    print(f"\nActivando el equipo en {project}")
    if desinstalar.has_old(project):
        if not args.limpiar_viejo:
            print("  Este proyecto tiene el paquete anterior (guardia.py…). Repite con --limpiar-viejo (se guarda copia).")
            return 1
        desinstalar.remove(project, old=True, new=False, purge=False, dry=dry)
    previous = instalar.read_manifest(project)
    if previous and previous.get("modo") != "global":
        if not args.migrar:
            print("  Este proyecto ya tiene el equipo instalado EN LOCAL (instalar.py): con los hooks globales correrían dos guardianes.\n"
                  "  Repite con --migrar (se guarda copia) o quítalo antes: python desinstalar.py <proyecto> --solo-nuevo")
            return 1
        desinstalar.remove(project, old=False, new=True, purge=False, dry=dry)
        previous = {}
    own_claude = previous.get("claude_propio", not (project / ".claude").exists())
    support = f"{home.as_posix()}/{SUPPORT}"
    base = home / SUPPORT / "proyecto"
    files = {
        "AGENTS.md": (base / "AGENTS.md").read_bytes() if (base / "AGENTS.md").is_file() else b"",
        "CLAUDE.md": (base / "CLAUDE.md").read_bytes() if (base / "CLAUDE.md").is_file() else b"",
        ".claude/settings.json": (json.dumps({"permissions": json.loads(
            (TEMPLATE / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]}, indent=2, ensure_ascii=False) + "\n").encode(),
    }
    if not files["AGENTS.md"] or not files["CLAUDE.md"]:
        print(f"  Falta la instalación global en {support}. Ejecuta primero: python instalar_global.py --todo")
        return 1
    installed, copied, skipped = {}, [], []
    for name, data in files.items():
        target, new = project / name, instalar.digest(data)
        if target.exists():
            current = instalar.digest(target)
            if current == new:
                installed[name] = new
                continue
            mine = previous.get("archivos", {}).get(name) == current
            if not mine and not args.forzar:
                skipped.append(name)
                continue
            if not mine and not dry:
                shutil.copy2(target, target.with_name(target.name + ".antes"))
        if not dry:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        installed[name] = new
        copied.append(name)
    print(("  SIMULACIÓN · " if dry else "  ") + f"{len(copied)} archivo(s): {', '.join(copied) or 'ninguno'}")
    for name in skipped:
        print(f"  · sin tocar (ya existe y es distinto): {name}")
    if "AGENTS.md" in skipped or "CLAUDE.md" in skipped:
        print("  ATENCIÓN: sin nuestro AGENTS.md y CLAUDE.md los agentes no saben cómo trabajar. Únelos a mano o usa --forzar.")
    if ".claude/settings.json" in skipped:
        print("  ATENCIÓN: sin nuestros permisos preguntará por cada orden. Añade a mano el bloque «permissions» de plantilla/.claude/settings.json o usa --forzar.")
    venv_state = "omitido"
    if not args.sin_venv:
        venv_state = instalar.ensure_venv(project, dry)
        print(f"  .venv: {venv_state}")
    if not args.sin_grafo:
        command, message = instalar.ensure_graphify(project, not args.sin_venv, dry)
        print(f"  graphify: {message}")
        if command and not dry:
            subprocess.run([command, "update", "."], cwd=project, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    if not dry:
        marker = project / instalar.MANIFEST
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(json.dumps({
            "version": VERSION, "modo": "global", "archivos": installed, "claude_propio": own_claude, "python": python,
            "venv_creado": previous.get("venv_creado", False) or venv_state == "creado",
        }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        manifest.setdefault("proyectos", [])
        if str(project) not in manifest["proyectos"]:
            manifest["proyectos"].append(str(project))
    if not args.sin_gitignore:
        entries = instalar.ignore_entries(installed, own_claude)
        if instalar.update_gitignore(project, entries, dry):
            print("  .gitignore: " + ("se actualizaría" if dry else "actualizado"))
    if not dry:
        failed = check_gate(home, project, python)
        if failed:
            print("  ATENCIÓN: el hook global NO cumple: " + "; ".join(failed) + ". Repite con --orden-python <ruta completa de python.exe>.")
            return 1
        print("  Hook comprobado: rechaza aquí y no hace nada fuera del equipo.")
    return 0


def deactivate(home: Path, project: Path, dry: bool, manifest: dict) -> None:
    print(f"\nDesactivando el equipo en {project}")
    desinstalar.remove(project, old=False, new=True, purge=False, dry=dry)
    if not dry and str(project) in manifest.get("proyectos", []):
        manifest["proyectos"].remove(str(project))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for flag in ("simular", "todo", *instalar.TECHNOLOGIES, "forzar", "migrar", "limpiar-viejo", "sin-venv", "sin-grafo", "sin-gitignore"):
        parser.add_argument("--" + flag, action="store_true")
    parser.add_argument("--activar", action="append", default=[], type=Path)
    parser.add_argument("--desactivar", action="append", default=[], type=Path)
    parser.add_argument("--orden-python")
    parser.add_argument("--home", type=Path, default=Path.home())
    args = parser.parse_args()
    home, dry = args.home.resolve(), args.simular
    manifest = read_manifest(home)
    only_projects = bool(args.activar or args.desactivar) and not (args.todo or any(
        getattr(args, t.replace("-", "_")) for t in instalar.TECHNOLOGIES))
    print(f"Equipo de agentes {VERSION} · instalación global en {home}")
    code = 0

    if not only_projects or not manifest:
        python = pythonorden.detect(args.orden_python, manifest.get("python"))
        print(f"Python para los hooks: {python}")
        technologies = [t for t in instalar.TECHNOLOGIES
                        if args.todo or getattr(args, t.replace("-", "_")) or t in manifest.get("tecnologias", [])]
        print("Tecnologías: " + (", ".join(technologies) if technologies else
                                 "ninguna, solo lo común. Para añadirlas: " + " ".join("--" + t for t in instalar.TECHNOLOGIES) + ", o --todo"))
        files = global_files(technologies, plain(home), python)
        installed, copied, skipped = copy_global(home, files, manifest.get("archivos", {}), args.forzar, dry)
        print(("SIMULACIÓN · " if dry else "") + f"{len(copied)} archivo(s) instalados o actualizados en {home / '.claude'}")
        for name in instalar.retire_files(home, manifest.get("archivos", {}), installed, dry):
            print(f"  - retirado (ya no es parte del paquete): {name}")
        for name in skipped:
            print(f"  · sin tocar (ya existe y es distinto): {name}")
        created = manifest.get("settings_creado", not (home / ".claude" / "settings.json").exists())
        warning = merge_settings(home, hook_groups(python, plain(home)), dry)
        if warning:
            print("  · " + warning)
        manifest.update({"version": VERSION, "archivos": installed, "python": python, "tecnologias": technologies,
                         "settings_creado": created})
        if not dry:
            (home / MANIFEST).parent.mkdir(parents=True, exist_ok=True)
            (home / MANIFEST).write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    python = manifest.get("python") or pythonorden.detect(args.orden_python, None)

    for project in args.activar:
        code = activate(home, project.resolve(), args, python, manifest) or code
        if not dry:
            (home / MANIFEST).write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for project in args.desactivar:
        deactivate(home, project.resolve(), dry, manifest)
        if not dry:
            (home / MANIFEST).write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if not args.activar and not args.desactivar:
        print("\nAhora, en cada proyecto donde lo quieras:  python instalar_global.py --activar <proyecto>\n"
              "Abre una sesión nueva en él. /orquestador para un desarrollo (o /express para que no pare en las preguntas), /poc para una prueba rápida.")
    return code


if __name__ == "__main__":
    sys.exit(main())
