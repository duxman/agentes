#!/usr/bin/env python3
"""Instala el equipo de agentes y su arnés en un repositorio, desde el paquete descomprimido.

    python tools/instalar_agentes.py <repositorio> --vscode            # VS Code (harness Local y Copilot)
    python tools/instalar_agentes.py <repositorio> --claude            # Claude Code
    python tools/instalar_agentes.py <repositorio> --vscode --claude   # ambos
    python tools/instalar_agentes.py <repositorio> --claude --oracle   # con las skills de Oracle APEX 26.1
    … --simular                                                        # solo dice qué haría
    … --python "py -3"                                                 # orden de Python de este equipo (Windows)

Nunca sobrescribe un archivo distinto que ya exista: lo informa y lo deja (usa --forzar para
sustituirlo; la copia anterior se guarda con extensión .antes). Se instalan siempre los dos modos: en la sesión se
elige con /orquestador (equipo completo) o /poc (prueba de concepto), en Claude Code y en VS Code con Copilot.
En .vscode/settings.json solo añade
las claves que falten. La política (.agentes/politica.json) y los autorizados se respetan siempre si ya
existen, porque son decisiones del usuario.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

PAQUETE = Path(__file__).resolve().parents[1]
COMUN = [("tools/guardia.py", "tools/guardia.py"), ("tools/test_guardia.py", "tools/test_guardia.py"),
         ("tools/check_tareas.py", "tools/check_tareas.py"), ("tools/estado.py", "tools/estado.py"),
         ("tools/arnes_pruebas.py", "tools/arnes_pruebas.py"), ("tools/check_diseno.py", "tools/check_diseno.py"),
         ("tools/check_manual.py", "tools/check_manual.py"), ("tools/descubrir_herramientas.py", "tools/descubrir_herramientas.py"),
         ("tools/verificar_vscode.py", "tools/verificar_vscode.py"),
         ("tools/valores_hostiles.py", "tools/valores_hostiles.py"), ("tools/check_plan_pruebas.py", "tools/check_plan_pruebas.py"), ("tools/check_arquitectura.py", "tools/check_arquitectura.py"), ("tools/check_analisis.py", "tools/check_analisis.py"), ("tools/check_seguridad_codigo.py", "tools/check_seguridad_codigo.py"), ("tools/historial.py", "tools/historial.py"), ("tools/check_acta.py", "tools/check_acta.py"), ("tools/check_documentacion_codigo.py", "tools/check_documentacion_codigo.py"), ("tools/check_documento.py", "tools/check_documento.py"), ("tools/check_comite.py", "tools/check_comite.py"), ("tools/check_flujo.py", "tools/check_flujo.py"), ("tools/check_umbral_comite.py", "tools/check_umbral_comite.py"), ("tools/check_estilo.py", "tools/check_estilo.py"), ("tools/apex_validar.py", "tools/apex_validar.py"), ("tools/apex_empaquetar.py", "tools/apex_empaquetar.py"), ("tools/check_frontend.py", "tools/check_frontend.py"), ("estilo", ".agentes/estilo"),
         ("tools/contratos.py", "tools/contratos.py"), ("tools/tdd.py", "tools/tdd.py"), ("tools/autorizar_tareas.py", "tools/autorizar_tareas.py"), ("tools/ahora.py", "tools/ahora.py"), ("tools/version.py", "tools/version.py"), ("tools/gestor_tareas.py", "tools/gestor_tareas.py"), ("tools/decision_auto.py", "tools/decision_auto.py"), ("tools/reabrir_circuito.py", "tools/reabrir_circuito.py"), ("tools/check_cabecera.py", "tools/check_cabecera.py"), ("tools/medir_hooks.py", "tools/medir_hooks.py"), ("tools/medir_tokens.py", "tools/medir_tokens.py"), ("tools/check_poc.py", "tools/check_poc.py"),
         ("tools/modo.py", "tools/modo.py"), ("tools/express.py", "tools/express.py"),
         ("copilot/instructions", ".github/instructions"), ("copilot/agents", ".github/agents"),
         ("copilot/prompts", ".github/prompts"),
         ("raiz/.agentes/.gitignore", ".agentes/.gitignore")]
DEL_USUARIO = [("raiz/.agentes/politica.json", ".agentes/politica.json"),
               ("raiz/.agentes/autorizados.json", ".agentes/autorizados.json")]
VSCODE = [("copilot/hooks", ".github/hooks")]
CLAUDE = [("claude-code/.claude/agents", ".claude/agents"), ("claude-code/.claude/commands", ".claude/commands"),
          ("claude-code/.claude/settings.json", ".claude/settings.json"), ("claude-code/CLAUDE.md", "CLAUDE.md")]
# Archivos de la 2.5.x que ya no existen: el modo se elige con la barra, no al instalar.
RETIRADOS = (".claude/agents/orquestador.md", ".claude/agents/programador-ligero.md",
             ".github/agents/programador-ligero.agent.md", ".github/instructions/modo-ligero.instructions.md")
# Oracle APEX 26.1 (APEXlang): skills oficiales de Oracle (github.com/oracle/skills, licencia UPL), solo con --oracle.
# Van a .claude/skills/, que leen Claude Code y GitHub Copilot (VS Code); el router elige la versión por .apex/apexlang.json.
ORACLE = [("skills/oracle-apex/apex", ".claude/skills/apex")]
# Skills de terceros (alirezarezvani/claude-skills, MIT): solo la carpeta del skill, sin hooks ni agentes. Con --claude.
TERCEROS = [("skills/terceros/agent-run-forensics", ".claude/skills/agent-run-forensics"),
            ("skills/terceros/agent-regression-evals", ".claude/skills/agent-regression-evals")]


class Instalador:
    def __init__(self, destino: Path, simular: bool, forzar: bool) -> None:
        self.destino, self.simular, self.forzar = destino, simular, forzar
        self.hechos: list[str] = []
        self.omitidos: list[str] = []

    def copiar_archivo(self, origen: Path, rel: str, del_usuario: bool = False) -> None:
        dst = self.destino / rel
        if dst.exists():
            if dst.read_bytes() == origen.read_bytes():
                return
            if del_usuario or not self.forzar:
                self.omitidos.append(f"{rel} (ya existe y es distinto{'; es una decisión tuya' if del_usuario else ''})")
                return
            if not self.simular:
                shutil.copy2(dst, dst.with_name(dst.name + ".antes"))
        if not self.simular:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(origen, dst)
        self.hechos.append(rel)

    def copiar(self, origen_rel: str, destino_rel: str, del_usuario: bool = False) -> None:
        origen = PAQUETE / origen_rel
        if not origen.exists():
            raise SystemExit(f"El paquete no tiene {origen_rel}: ejecuta el instalador desde el paquete descomprimido")
        if origen.is_dir():
            for f in sorted(origen.rglob("*")):
                if f.is_file():
                    self.copiar_archivo(f, f"{destino_rel}/{f.relative_to(origen).as_posix()}", del_usuario)
        else:
            self.copiar_archivo(origen, destino_rel, del_usuario)

    def fusionar_ajustes_vscode(self) -> None:
        nuevos = json.loads((PAQUETE / "raiz/.vscode/settings.json").read_text(encoding="utf-8"))
        dst = self.destino / ".vscode/settings.json"
        actuales = {}
        if dst.exists():
            try:
                actuales = json.loads(dst.read_text(encoding="utf-8"))
            except ValueError:
                self.omitidos.append(".vscode/settings.json (tiene comentarios o no es JSON estricto: añade a mano "
                                     + ", ".join(f"{k}={json.dumps(v)}" for k, v in nuevos.items()) + ")")
                return
        faltan = {k: v for k, v in nuevos.items() if k not in actuales}
        distintos = [k for k, v in nuevos.items() if k in actuales and actuales[k] != v]
        for k in distintos:
            self.omitidos.append(f".vscode/settings.json: «{k}» ya vale {json.dumps(actuales[k])}; el arnés espera {json.dumps(nuevos[k])}")
        if faltan:
            if not self.simular:
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_text(json.dumps({**actuales, **faltan}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            self.hechos.append(".vscode/settings.json (+" + ", ".join(faltan) + ")")


def ajustar_python(ins: "Instalador", destino: Path, orden: str) -> None:
    """Pone la orden de Python del equipo en los comandos de los hooks (Windows usa py -3 o python)."""
    cambios = [
        (sorted((destino / ".claude").glob("agents/*.md")) + [destino / ".claude/settings.json"],
         'python3 \\"', f'{orden} \\"'),
        (sorted((destino / ".claude").glob("commands/*.md")), "python3 tools/", f"{orden} tools/"),
        (sorted((destino / ".github/agents").glob("*.agent.md")) + [destino / ".github/hooks/guardia.json"],
         "python tools\\\\guardia.py", f"{orden} tools\\\\guardia.py"),
        ([destino / "CLAUDE.md"], "`python3` (en Windows, la que funcione: `py -3` o `python`)", f"`{orden}`"),
    ]
    for archivos, viejo, nuevo in cambios:
        for f in archivos:
            if not f.is_file():
                continue
            texto = f.read_text(encoding="utf-8")
            if viejo in texto:
                if not ins.simular:
                    f.write_text(texto.replace(viejo, nuevo), encoding="utf-8")
                ins.hechos.append(f"{f.relative_to(destino).as_posix()} (Python: {orden})")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("repositorio", type=Path)
    ap.add_argument("--vscode", action="store_true")
    ap.add_argument("--claude", action="store_true")
    ap.add_argument("--simular", action="store_true")
    ap.add_argument("--forzar", action="store_true", help="sustituye archivos distintos (guarda .antes)")
    ap.add_argument("--oracle", action="store_true", help="instala las skills oficiales de Oracle APEX 26.1 (APEXlang) en .claude/skills/apex")
    ap.add_argument("--ligero", action="store_true", help=argparse.SUPPRESS)  # 2.5.x: ya no hace falta
    ap.add_argument("--python", help='orden de Python para los hooks en este equipo, por ejemplo "py -3" o "python"')
    a = ap.parse_args()
    if not (a.vscode or a.claude):
        ap.error("indica --vscode, --claude o ambos")
    destino = a.repositorio.resolve()
    if not destino.is_dir():
        ap.error(f"{destino} no es una carpeta")
    if (destino / "raiz").is_dir() and (destino / "copilot").is_dir():
        ap.error("el destino parece el propio paquete; indica la carpeta de tu repositorio")
    ins = Instalador(destino, a.simular, a.forzar)
    for o, d in COMUN:
        ins.copiar(o, d)
    for o, d in DEL_USUARIO:
        ins.copiar(o, d, del_usuario=True)
    if a.vscode:
        for o, d in VSCODE:
            ins.copiar(o, d)
        ins.fusionar_ajustes_vscode()
    if a.claude:
        for o, d in CLAUDE:
            ins.copiar(o, d)
    if a.claude:
        for o, d in TERCEROS:
            ins.copiar(o, d)
    if a.oracle:  # también para /poc: una PoC de APEX necesita el inventario de APEXlang
        for o, d in ORACLE:
            ins.copiar(o, d)
    if a.python:
        ajustar_python(ins, destino, a.python.strip())
    print(("SIMULACIÓN · " if a.simular else "") + f"{len(ins.hechos)} archivo(s) instalados o actualizados en {destino}")
    for h in ins.hechos:
        print("  + " + h)
    for o in ins.omitidos:
        print("  · sin tocar: " + o)
    viejos = [o for o in ins.omitidos if o.startswith(("tools/", ".claude/agents/", ".github/agents/", ".github/instructions/",
                                                       ".github/hooks/", ".claude/settings.json", "CLAUDE.md"))]
    if viejos:
        print(f"\nATENCIÓN: {len(viejos)} archivo(s) del equipo ya existían con otro contenido y se han dejado como estaban."
              "\n  Si vienen de una versión anterior, el repositorio queda con el arnés MEZCLADO (guardián antiguo con"
              "\n  política nueva). Para actualizarlos repite la orden con --forzar (guarda la copia anterior en .antes).")
    retirados = [r for r in RETIRADOS if (destino / r).is_file()]
    if retirados and a.forzar:
        for r in retirados:  # con --forzar se apartan con .antes, como cualquier archivo sustituido
            if not a.simular:
                (destino / r).replace((destino / r).with_name((destino / r).name + ".antes"))
            print(f"  - retirado (queda como .antes): {r}")
    elif retirados:
        print("\nQuedan archivos de una versión anterior que ya no se usan (el modo se elige con la barra)."
              "\n  Repite con --forzar para apartarlos (quedan como .antes):")
        for r in retirados:
            print("  - " + r)
    if a.ligero:
        print("\n--ligero ya no hace falta: los dos modos están instalados. En la sesión escribe /poc.")
    print("\nEn la sesión, elige modo con /orquestador (equipo completo) o /poc (prueba de concepto). Sin modo, solo se lee.")
    if a.vscode and not a.claude and not (destino / ".claude" / "agents").is_dir():
        print("\nNo se ha instalado Claude Code (.claude/agents y .claude/commands): /orquestador y /poc no existirán allí."
              "\n  Añade --claude si vas a usar Claude Code o su extensión de VS Code.")
    if a.claude and not a.vscode and not (destino / ".github" / "hooks").is_dir():
        print("\nNo se han instalado los hooks de VS Code/Copilot (.github/hooks). Añade --vscode si vas a usar ese harness.")
    print("\nSiguiente: python tools/test_guardia.py y, para VS Code, python tools/verificar_vscode.py (en el repositorio).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
