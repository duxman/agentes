"""Puerta de los hooks de la instalación global.

Los hooks del equipo (seguridad, registro, verificar) se registran una vez en el usuario y se
ejecutarían en TODOS los proyectos. Esta puerta los deja pasar solo donde se ha activado el equipo
(donde existe .agentes/instalado.json, en la carpeta del proyecto o en una de arriba). En cualquier
otro proyecto sale con 0 sin hacer nada, y no lee la entrada: el hook de verdad la lee después.

    python puerta.py seguridad|registro|verificar
"""
import os
import runpy
import sys
from pathlib import Path

HOOKS = ("seguridad", "registro", "verificar")


def activated() -> bool:
    start = Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()).resolve()
    return any((folder / ".agentes" / "instalado.json").is_file() for folder in (start, *start.parents))


def main() -> None:
    name = sys.argv[1] if len(sys.argv) > 1 else ""
    if name not in HOOKS or not activated():
        sys.exit(0)
    script = Path(__file__).resolve().with_name(name + ".py")
    if not script.is_file():
        sys.exit(0)
    sys.argv = [str(script), *sys.argv[2:]]
    runpy.run_path(str(script), run_name="__main__")


if __name__ == "__main__":
    main()
