#!/usr/bin/env python3
"""Regenera las referencias de las skills de chat de Claude desde sus fuentes únicas.

Fuentes (no se editan las copias, se editan estas):
  - instrucciones: .github/instructions/ (o copilot/instructions/ en el zip de intercambio)
  - agentes:       .github/agents/       (o copilot/agents/)
  - comunes chat:  claude/comun/

Uso:
    python tools/sync_claude_skill.py            # regenera referencias y empaqueta cada .skill
    python tools/sync_claude_skill.py --check    # solo comprueba; sale con 1 si hay desfase
"""
from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

# (tipo de fuente, archivo de origen, referencia generada)
COMUNES = [
    ("instr", "proceso-comun.instructions.md", "proceso-comun.md"),
    ("instr", "orquestacion.instructions.md", "orquestacion.md"),
    ("instr", "contrato.instructions.md", "contrato.md"),
    ("instr", "criterios-ingenieria.instructions.md", "criterios-ingenieria.md"),
    ("instr", "tareas.instructions.md", "tareas.md"),
    ("instr", "arduino.instructions.md", "arduino-rules.md"),
    ("instr", "diseno-legacy.instructions.md", "diseno-legacy.md"),
    ("instr", "pruebas-funcionales.instructions.md", "pruebas-funcionales.md"),
    ("instr", "documentacion-usuario.instructions.md", "documentacion-usuario.md"),
    ("instr", "analisis.instructions.md", "analisis.md"),
    ("instr", "seguridad-minimos.instructions.md", "seguridad-minimos.md"),
    ("instr", "documentacion-codigo.instructions.md", "documentacion-codigo.md"),
    ("instr", "documentacion-proyecto.instructions.md", "documentacion-proyecto.md"),
    ("agent", "analista-funcional.agent.md", "rol-analista-funcional.md"),
    ("instr", "arquitectura.instructions.md", "arquitectura.md"),
    ("agent", "ingeniero-diseno.agent.md", "rol-ingeniero-diseno.md"),
    ("agent", "faseador.agent.md", "rol-faseador.md"),
    ("agent", "documentador.agent.md", "rol-documentador.md"),
    ("agent", "probador-funcional.agent.md", "rol-probador-funcional.md"),
    ("agent", "ingeniero-inverso.agent.md", "rol-ingeniero-inverso.md"),
    ("agent", "cuestionador-tecnico.agent.md", "rol-cuestionador.md"),
    ("comun", "flujo-chat.md", "flujo-chat.md"),
    ("comun", "graphify-memory.md", "graphify-memory.md"),
]
SKILLS = {
    "claude/programador-arduino": COMUNES,
    "claude/duxman-led-firmware": COMUNES,  # además conserva references/project-context.md, escrito a mano
}
# Nombres de las fuentes -> nombre que tienen dentro de la skill
ENLACES = {
    ".github/instructions/": "",
    ".github/agents/": "",
    "proceso-comun.instructions.md": "proceso-comun.md",
    "orquestacion.instructions.md": "orquestacion.md",
    "contrato.instructions.md": "contrato.md",
    "seguridad-minimos.instructions.md": "seguridad-minimos.md",
    "documentacion-codigo.instructions.md": "documentacion-codigo.md",
    "documentacion-proyecto.instructions.md": "documentacion-proyecto.md",
    "criterios-ingenieria.instructions.md": "criterios-ingenieria.md",
    "tareas.instructions.md": "tareas.md",
    "arduino.instructions.md": "arduino-rules.md",
    "graphify.instructions.md": "graphify-memory.md",
    "faseador.agent.md": "rol-faseador.md",
    "ingeniero-diseno.agent.md": "rol-ingeniero-diseno.md",
    "analista-funcional.agent.md": "rol-analista-funcional.md",
    "analisis.instructions.md": "analisis.md",
    "arquitectura.instructions.md": "arquitectura.md",
    "documentador.agent.md": "rol-documentador.md",
    "documentacion-usuario.instructions.md": "documentacion-usuario.md",
    "probador-funcional.agent.md": "rol-probador-funcional.md",
    "pruebas-funcionales.instructions.md": "pruebas-funcionales.md",
    "ingeniero-inverso.agent.md": "rol-ingeniero-inverso.md",
    "diseno-legacy.instructions.md": "diseno-legacy.md",
    "cuestionador-tecnico.agent.md": "rol-cuestionador.md",
}
CABECERA = (
    "<!-- GENERADO por tools/sync_claude_skill.py desde {src}. "
    "No editar aquí: edita el origen y vuelve a ejecutar el script. -->\n\n"
)


def quitar_frontmatter(texto: str) -> str:
    """Quita el frontmatter YAML de Copilot: en una referencia de skill no aplica."""
    if texto.startswith("---"):
        fin = texto.find("\n---", 3)
        if fin != -1:
            return texto[fin + 4 :].lstrip("\n")
    return texto


def renderizar(src: Path, etiqueta: str, reescribir_enlaces: bool = True) -> str:
    cuerpo = quitar_frontmatter(src.read_text(encoding="utf-8"))
    if reescribir_enlaces:  # las fuentes de claude/comun ya están escritas para la skill
        for viejo, nuevo in ENLACES.items():
            cuerpo = cuerpo.replace(viejo, nuevo)
    return CABECERA.format(src=etiqueta) + cuerpo


def empaquetar(skill_dir: Path) -> Path:
    out = skill_dir.with_suffix(".skill")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(skill_dir.rglob("*")):
            if path.is_file():
                zf.write(path, path.relative_to(skill_dir.parent).as_posix())
    return out


def primera_carpeta(*candidatas: str) -> Path | None:
    return next((Path(c) for c in candidatas if Path(c).is_dir()), None)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()

    raices = {
        "instr": primera_carpeta(".github/instructions", "copilot/instructions"),
        "agent": primera_carpeta(".github/agents", "copilot/agents"),
        "comun": primera_carpeta("claude/comun"),
    }
    for tipo, raiz in raices.items():
        if raiz is None:
            print(f"No encuentro la carpeta de fuentes de tipo «{tipo}». Ejecuta desde la raíz.", file=sys.stderr)
            return 2

    desfase = []
    for skill, fuentes in SKILLS.items():
        skill_dir = Path(skill)
        if not (skill_dir / "SKILL.md").is_file():
            print(f"No encuentro {skill_dir}/SKILL.md", file=sys.stderr)
            return 2
        (skill_dir / "references").mkdir(exist_ok=True)
        for tipo, origen, destino in fuentes:
            src = raices[tipo] / origen
            if not src.is_file():
                print(f"Falta el origen {src}", file=sys.stderr)
                return 2
            dst = skill_dir / "references" / destino
            esperado = renderizar(src, src.as_posix(), reescribir_enlaces=(tipo != "comun"))
            actual = dst.read_text(encoding="utf-8") if dst.is_file() else None
            if actual == esperado:
                continue
            desfase.append(dst)
            if not args.check:
                dst.write_text(esperado, encoding="utf-8")
                print(f"actualizado  {dst}")
        if not args.check:
            print(f"empaquetado  {empaquetar(skill_dir)}")

    if args.check:
        for d in desfase:
            print(f"DESFASADO    {d}")
        print("al día" if not desfase else f"{len(desfase)} referencia(s) desfasada(s)")
        return 1 if desfase else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
