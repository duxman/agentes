"""SessionStart del plugin: escribe en los textos del plugin la ruta real donde Claude Code lo ha instalado.

Los agentes dicen dónde están las reglas, los formatos y las herramientas con una marca (@@AGENTES@@).
Claude Code no la sustituye en los agentes, así que la cambia este programa, una vez por versión instalada.
Solo toca los .md del propio plugin. Es seguro repetirlo: no hace nada si ya está preparado.
"""
import os
import sys
from pathlib import Path

TOKEN = "@@AGENTES@@"
STAMP = ".preparado"
ROOT = Path(os.environ.get("CLAUDE_PLUGIN_ROOT") or Path(__file__).resolve().parents[2]).resolve()


def plain(path: Path) -> str:
    text = path.as_posix()
    if " " in text and os.name == "nt":
        import ctypes

        buffer = ctypes.create_unicode_buffer(600)
        if ctypes.windll.kernel32.GetShortPathNameW(str(path), buffer, 600):
            text = Path(buffer.value).as_posix()
    return text


def main() -> None:
    new = plain(ROOT)
    stamp = ROOT / STAMP
    old = stamp.read_text(encoding="utf-8").strip() if stamp.is_file() else TOKEN
    if old == new:
        return
    changed = 0
    for path in ROOT.rglob("*.md"):
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if old in text:
            path.write_text(text.replace(old, new), encoding="utf-8")
            changed += 1
    stamp.write_text(new + "\n", encoding="utf-8")
    print(f"Equipo de agentes: preparados {changed} textos con la ruta de este equipo ({new}). "
          "Cierra y abre la sesión (o /reload-plugins) para que los agentes la lean.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:  # un fallo aquí no debe impedir trabajar
        sys.stderr.write(f"preparar.py no ha podido preparar el plugin: {error!r}\n")
