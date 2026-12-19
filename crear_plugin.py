#!/usr/bin/env python3
"""Genera el equipo de agentes como plugin de Claude Code (con su marketplace local).

    python crear_plugin.py --todo                  # todas las tecnologías (por defecto, solo lo común)
    python crear_plugin.py --java --oracle         # solo esas
    python crear_plugin.py --todo --salida C:\\agentes-plugin
    … --orden-python "py -3"                       # orden de Python de los hooks (por defecto, python)

Crea <salida>/agentes-marketplace/ (por defecto, dist/). Se instala en Claude Code con:
    /plugin marketplace add <salida>/agentes-marketplace
    /plugin install agentes@duxman-agentes
y en cada proyecto:  python <plugin>/soporte/activar.py <proyecto>   (o /agentes:activar)

Es lo mismo que instalar_global.py, repartido como plugin: agentes y skills dentro del plugin, y los hooks con la
misma puerta (no hacen nada donde no se haya activado el equipo). Ver README-PLUGIN.md dentro de lo generado.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import instalar
import instalar_global as g

PACKAGE = instalar.PACKAGE
TOKEN = "@@AGENTES@@"  # plugin_preparar.py lo cambia por la ruta real en la primera sesión
MARKETPLACE = "duxman-agentes"
README = """# Equipo de agentes como plugin ({version})

Instalar (una vez por equipo):

    /plugin marketplace add <carpeta de este marketplace>
    /plugin install agentes@{marketplace}

Si tu empresa no permite plugins, usa `python instalar_global.py` del paquete: deja lo mismo en `~/.claude`.

La primera sesión después de instalar (y de cada actualización) prepara los textos con la ruta del plugin y lo dice:
cierra y abre la sesión, o `/reload-plugins`.

Activar en cada proyecto (los hooks no hacen nada en los demás):

    python <ruta del plugin>/soporte/activar.py <proyecto> [--python "py -3"]

Quitarlo de un proyecto: el mismo programa con `--quitar`. Quitar el plugin: `/plugin uninstall agentes@{marketplace}`.

Diferencias con la instalación normal:
- Los comandos y los agentes llevan el nombre del plugin: `/agentes:orquestador`, `/agentes:poc` y agentes `agentes:analista`…
- Sin probar en una sesión real de Claude Code (ver CONTINUAR.md).
"""
ACTIVATE_SKILL = """---
name: activar
description: Activa el equipo de agentes en el proyecto actual (escribe AGENTS.md, CLAUDE.md y los permisos). Se invoca con /agentes:activar.
disable-model-invocation: true
---

Activa el equipo de agentes en este proyecto. Ejecuta, desde la carpeta del proyecto:

`python {token}/soporte/activar.py .`

Cuenta qué ha escrito y qué ha dejado sin tocar. Si dice que algo ya existe y es distinto, no lo fuerces: dilo.
Después avisa de que hay que abrir una sesión nueva en el proyecto.
"""


def layout(name: str, source: Path) -> str | None:
    """Dónde va un archivo de la plantilla dentro del plugin."""
    if name == ".claude/settings.json":
        return None
    target = g.destination(name, source)
    if target.startswith(".claude/agents/"):
        return "agents/" + target.removeprefix(".claude/agents/")
    if target.startswith(".claude/skills/"):
        return "skills/" + target.removeprefix(".claude/skills/")
    return "soporte/" + target.removeprefix(g.SUPPORT + "/")


def build(out: Path, technologies, python: str) -> int:
    plugin = out / "agentes"
    files = {}
    for source, name in instalar.package_files(technologies):
        target = "soporte/estilo/" + name.removeprefix(".agentes/estilo/") if name.startswith(".agentes/estilo/") else layout(name, source)
        if target is None:
            continue
        files[target] = g.render(name, source, f"{TOKEN}/soporte", f"{TOKEN}/agents", python)
    files["soporte/hooks/puerta.py"] = (PACKAGE / "puerta.py").read_bytes()
    files["soporte/hooks/preparar.py"] = (PACKAGE / "plugin_preparar.py").read_bytes()
    files["soporte/activar.py"] = (PACKAGE / "plugin_activar.py").read_bytes()
    files["soporte/VERSION"] = (instalar.VERSION + "\n").encode()
    files["soporte/proyecto/permisos.json"] = (json.dumps({"permissions": json.loads(
        (instalar.TEMPLATE / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]}, indent=2, ensure_ascii=False) + "\n").encode()
    files["skills/activar/SKILL.md"] = ACTIVATE_SKILL.format(token=TOKEN).encode("utf-8")

    hooks = g.hook_groups(python, "@@H@@")
    text = json.dumps(hooks).replace("@@H@@/" + g.HOOK_MARK, "${CLAUDE_PLUGIN_ROOT}/soporte/hooks/puerta.py")
    hooks = json.loads(text)
    hooks["SessionStart"] = [{"hooks": [{"type": "command", "timeout": 30,
                                         "command": f'{python} "${{CLAUDE_PLUGIN_ROOT}}/soporte/hooks/preparar.py"'}]}]
    files["hooks/hooks.json"] = (json.dumps({"description": "Hooks del equipo de agentes: no hacen nada donde no se haya activado",
                                             "hooks": hooks}, indent=2, ensure_ascii=False) + "\n").encode()
    files[".claude-plugin/plugin.json"] = (json.dumps({
        "name": "agentes", "version": instalar.VERSION,
        "description": "Equipo de agentes de programación (orquestador, analista, arquitecto, programadores, probador…)",
        "keywords": ["agentes", "orquestador", "tdd"]}, indent=2, ensure_ascii=False) + "\n").encode()
    for name, data in files.items():
        target = plugin / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    (out / ".claude-plugin").mkdir(parents=True, exist_ok=True)
    (out / ".claude-plugin" / "marketplace.json").write_text(json.dumps({
        "name": MARKETPLACE, "owner": {"name": "duxman"},
        "plugins": [{"name": "agentes", "source": "./agentes", "description": "Equipo de agentes de programación"}]},
        indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (out / "README-PLUGIN.md").write_text(README.format(version=instalar.VERSION, marketplace=MARKETPLACE), encoding="utf-8")
    return len(files)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for flag in ("todo", *instalar.TECHNOLOGIES):
        parser.add_argument("--" + flag, action="store_true")
    parser.add_argument("--salida", type=Path, default=PACKAGE / "dist")
    parser.add_argument("--orden-python", default="python")
    args = parser.parse_args()
    technologies = [t for t in instalar.TECHNOLOGIES if args.todo or getattr(args, t.replace("-", "_"))]
    out = args.salida.resolve() / "agentes-marketplace"
    if out.exists():
        if not (out / ".claude-plugin" / "marketplace.json").is_file():
            parser.error(f"{out} existe y no es un marketplace nuestro: no lo borro")
        shutil.rmtree(out)
    count = build(out, technologies, args.orden_python)
    print(f"Plugin {instalar.VERSION} generado en {out} ({count} archivos; tecnologías: {', '.join(technologies) or 'solo lo común'}).\n"
          f"Instalar:  /plugin marketplace add {out}   y   /plugin install agentes@{MARKETPLACE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
