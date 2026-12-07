"""Averigua qué orden de Python sirve en este equipo y la deja escrita en los hooks.

Los hooks se ejecutan en Git Bash (Claude Code) o en PowerShell (Copilot), así que la
orden tiene que valer en los dos. Si el hook no arranca, no hay protección: por eso
después de instalar se comprueba que de verdad rechaza.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

DEFAULT = "python"
MARK = "Orden de Python en este equipo: `{}`."
PROBE = "import sys;sys.exit(0 if sys.version_info>=(3,9) else 1)"


def clean_env() -> dict:
    """El entorno sin el venv activado: los hooks no lo tendrán."""
    env = dict(os.environ)
    active = env.pop("VIRTUAL_ENV", None)
    if active:
        env["PATH"] = os.pathsep.join(p for p in env.get("PATH", "").split(os.pathsep) if not p.startswith(active))
    return env


def works(command: list[str]) -> bool:
    env = clean_env()
    program = shutil.which(command[0], path=env.get("PATH"))
    if not program:
        return False
    try:
        return subprocess.run([program, *command[1:], "-c", PROBE], env=env, capture_output=True, timeout=30).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def short_path(path: str) -> str:
    """Nombre corto de Windows (sin espacios), si el disco los tiene."""
    if os.name != "nt":
        return path
    import ctypes

    buffer = ctypes.create_unicode_buffer(600)
    return buffer.value if ctypes.windll.kernel32.GetShortPathNameW(path, buffer, 600) else path


def written(value: str) -> str:
    """Cómo escribir la orden: «py -3» tal cual; una ruta, con barras normales y sin espacios si se puede."""
    if not Path(value).is_file():
        return value
    path = Path(value).as_posix()
    if " " in path:
        path = Path(short_path(value)).as_posix()
    return f'"{path}"' if " " in path else path


def detect(requested: str | None = None, previous: str | None = None) -> str:
    """La orden pedida, la de la instalación anterior, o la primera que funcione."""
    if requested:
        requested = requested.strip().strip('"')
        command = [requested] if Path(requested).is_file() else requested.split()
        if not works(command):
            raise SystemExit(f"«{requested}» no ejecuta Python 3.9 o posterior.")
        return written(requested)
    if previous:
        value = previous.strip('"')
        if works([value] if Path(value).is_file() else value.split()):
            return previous
    for candidate in ("python", "py -3", "python3"):
        if works(candidate.split()):
            return candidate
    return written(getattr(sys, "_base_executable", None) or sys.executable)


def render(name: str, data: bytes, python: str) -> bytes:
    """El contenido de un archivo de la plantilla con la orden de Python de este equipo."""
    if python == DEFAULT or name not in ("AGENTS.md", ".claude/settings.json"):
        return data  # el resto se copia tal cual, sea texto o no
    text = data.decode("utf-8")
    if name == "AGENTS.md":
        return text.replace(MARK.format(DEFAULT), MARK.format(python.strip('"'))).encode("utf-8")
    settings = json.loads(text)
    for groups in settings.get("hooks", {}).values():
        for group in groups:
            for hook in group["hooks"]:
                rest = hook["command"].removeprefix(DEFAULT + " ")
                hook["command"] = f"{python} {rest}"
                if python.startswith('"'):  # PowerShell necesita & delante de una ruta entre comillas
                    hook["windows"] = hook["powershell"] = f"& {python} {rest}"
    return (json.dumps(settings, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def check_hooks(project: Path) -> list[str]:
    """Ejecuta el hook instalado como lo harán las herramientas. Devuelve dónde no rechaza."""
    try:
        settings = json.loads((project / ".claude" / "settings.json").read_text(encoding="utf-8"))
        hook = settings["hooks"]["PreToolUse"][0]["hooks"][0]
    except (OSError, ValueError, KeyError, IndexError):
        return ["no se puede leer el hook de .claude/settings.json"]
    shells = []
    if os.name == "nt":
        git = shutil.which("git")
        bash = Path(git).resolve().parents[1] / "bin" / "bash.exe" if git else None
        if bash and bash.is_file():
            shells.append(("Git Bash (Claude Code)", [str(bash), "-c", hook["command"]]))
        shells.append(("PowerShell (Copilot)", ["powershell", "-NoProfile", "-Command",
                                                hook.get("windows", hook["command"]) + "; exit $LASTEXITCODE"]))
    else:
        shells.append(("sh", ["sh", "-c", hook["command"]]))
    event = json.dumps({"tool_name": "Bash", "tool_input": {"command": "git reset --hard"}}).encode()
    env = {**clean_env(), "CLAUDE_PROJECT_DIR": str(project), "PYTHONDONTWRITEBYTECODE": "1",
           "AGENTES_REGISTRO": str(project / ".agentes" / "comprobacion")}
    failed = []
    for label, command in shells:
        try:
            code = subprocess.run(command, input=event, cwd=project, env=env, capture_output=True, timeout=60).returncode
        except (OSError, subprocess.TimeoutExpired):
            code = None
        if code != 2:
            failed.append(label)
    shutil.rmtree(project / ".agentes" / "comprobacion", ignore_errors=True)
    return failed
