#!/usr/bin/env python3
"""Comprueba que el equipo de agentes y su arnés están bien instalados para VS Code.

Ejecútalo en la raíz del repositorio:

    python tools/verificar_vscode.py

Revisa archivos, ajustes, cabeceras de los agentes y la coherencia con la política, y hace una prueba
de humo del guardián con llamadas en la forma del harness Local (y del harness Copilot). No modifica
el repositorio: el registro de la prueba va a un archivo temporal. Sale con 1 si hay errores.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

# Windows: con la salida en una tubería Python usa cp1252 y un «→» rompe el script; se fuerza UTF-8, como en guardia.py.
for _flujo in (sys.stdout, sys.stderr):
    try:
        _flujo.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError, OSError):
        pass

RAIZ = Path.cwd()
AJUSTES = {"chat.editor.localAgent.enabled": True, "chat.defaultToCopilotHarness": False,
           "chat.editor.preferCopilotHarness": False, "chat.useHooks": True,
           "chat.subagents.allowInvocationsFromSubagents": True}


class Informe:
    def __init__(self):
        self.err, self.avi, self.ok = [], [], []

    def e(self, m): self.err.append(m)
    def a(self, m): self.avi.append(m)
    def b(self, m): self.ok.append(m)


def sin_comentarios(texto: str) -> str:
    """JSON con comentarios (como settings.json) → JSON estricto."""
    texto = re.sub(r'("(?:\\.|[^"\\])*")|//[^\n]*|/\*.*?\*/', lambda m: m.group(1) or "", texto, flags=re.S)
    return re.sub(r",(\s*[}\]])", r"\1", texto)


def cabecera(ruta: Path) -> dict:
    texto = ruta.read_text(encoding="utf-8")
    if not texto.startswith("---"):
        return {}
    bloque = texto[3:texto.index("\n---", 3)]
    try:
        import yaml  # type: ignore
        return yaml.safe_load(bloque) or {}
    except ImportError:
        d: dict = {}
        for clave in ("name", "user-invocable", "disable-model-invocation"):
            m = re.search(rf"^{clave}:\s*(.+)$", bloque, re.M)
            if m:
                v = m.group(1).strip().strip('"')
                d[clave] = {"true": True, "false": False}.get(v, v)
        for clave in ("tools", "agents"):
            m = re.search(rf"^{clave}:\s*\[(.*)\]\s*$", bloque, re.M)
            if m:
                d[clave] = [x.strip().strip("'\"") for x in m.group(1).split(",") if x.strip()]
        cmds = re.findall(r'^\s+command:\s*"(.+)"\s*$', bloque, re.M)
        if cmds:
            d["hooks"] = {"PreToolUse": [{"command": c.replace('\\"', '"')} for c in cmds]}
        return d


def rol_del_hook(cab: dict) -> str | None:
    for entrada in (cab.get("hooks") or {}).get("PreToolUse", []) or []:
        cmds = [entrada.get("command", "")] + [h.get("command", "") for h in entrada.get("hooks", []) or []]
        for c in cmds:
            m = re.search(r"guardia\.py\s+([a-z\-]+)", c or "")
            if m:
                return m.group(1)
    return None


def enc(de: str, para: str, modo: str, **extra) -> str:
    obj = {"tipo": "encargo", "de": de, "para": para, "modo": modo, "nivel": "normal", "objetivo": "prueba de humo",
           "entradas": [], "autorizado": [], "entrega_esperada": "entrega", **extra}
    return "```json\n" + json.dumps(obj, ensure_ascii=False) + "\n```"


def guardia(rol: str, llamada: dict, registro: str) -> str:
    r = subprocess.run([sys.executable, str(RAIZ / "tools" / "guardia.py"), rol],
                       input=json.dumps({"cwd": str(RAIZ), **llamada}), capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=20, env={**os.environ, "GUARDIA_REGISTRO": registro})
    if r.returncode == 2:
        return "bloquear"
    if r.returncode != 0:
        return f"error {r.returncode}"
    if r.stdout.strip():
        return {"ask": "preguntar", "allow": "permitir"}.get(json.loads(r.stdout).get("permissionDecision"), "?")
    return "ok"


def main() -> int:
    inf = Informe()
    if sys.version_info < (3, 9):
        inf.e(f"Python {sys.version.split()[0]}: el guardián necesita 3.9 o superior")
    for f in ["tools/guardia.py", ".agentes/politica.json", ".agentes/autorizados.json"]:
        (inf.b if (RAIZ / f).is_file() else inf.e)(f"{f} {'presente' if (RAIZ / f).is_file() else 'NO existe'}")
    if inf.err:
        return informe(inf)
    politica = json.loads((RAIZ / ".agentes/politica.json").read_text(encoding="utf-8"))
    roles = politica.get("roles", {})
    if politica.get("modo") != "estricto":
        inf.a(f"La política está en modo «{politica.get('modo')}»: vuelve a «estricto» cuando termines de descubrir herramientas")

    # hooks del espacio de trabajo
    hook_comun = False
    for f in sorted((RAIZ / ".github/hooks").glob("*.json")) if (RAIZ / ".github/hooks").is_dir() else []:
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except ValueError as ex:
            inf.e(f"{f.relative_to(RAIZ)} no es JSON válido: {ex}")
            continue
        for e in (d.get("hooks", {}).get("PreToolUse", []) or []):
            if "guardia.py comun" in json.dumps(e):
                hook_comun = True
                if d.get("version") != 1:
                    inf.e(f"{f.relative_to(RAIZ)}: falta \"version\": 1; el harness Copilot rechazaría el archivo entero")
                faltan = [k for k in ("command", "windows", "bash", "powershell") if k not in e]
                if faltan:
                    inf.a(f"{f.relative_to(RAIZ)}: al hook común le faltan {', '.join(faltan)} (Local usa command/windows; Copilot, bash/powershell)")
    (inf.b if hook_comun else inf.e)("hook común del guardián en .github/hooks/" + ("" if hook_comun else ": NO encontrado"))

    # ajustes
    ruta = RAIZ / ".vscode/settings.json"
    if not ruta.is_file():
        inf.e(".vscode/settings.json no existe")
    else:
        try:
            ajustes = json.loads(sin_comentarios(ruta.read_text(encoding="utf-8")))
            for k, v in AJUSTES.items():
                if ajustes.get(k) != v:
                    (inf.e if k == "chat.useHooks" else inf.a)(f".vscode/settings.json: «{k}» debería ser {json.dumps(v)} (vale {json.dumps(ajustes.get(k))})")
            inf.b(".vscode/settings.json revisado")
        except ValueError as ex:
            inf.e(f".vscode/settings.json no se puede leer: {ex}")

    # orden de Python de los hooks en Windows
    if os.name == "nt":
        con_python3 = [f.relative_to(RAIZ).as_posix() for f in list((RAIZ / ".claude").glob("agents/*.md")) +
                       [RAIZ / ".claude/settings.json"] if f.is_file() and 'python3 \\"' in f.read_text(encoding="utf-8")]
        if con_python3:
            inf.e("En Windows los hooks de Claude Code usan «python3», que no suele existir: "
                  "reinstala con --python \"py -3\" o cambia la orden a mano (" + ", ".join(con_python3[:3]) + "…)")

    # agentes
    agentes = {}
    for f in sorted((RAIZ / ".github/agents").glob("*.agent.md")) if (RAIZ / ".github/agents").is_dir() else []:
        cab = cabecera(f)
        nombre = cab.get("name") or f.stem.replace(".agent", "")
        agentes[nombre] = (f, cab)
        rol = rol_del_hook(cab)
        if not rol:
            inf.e(f"{f.name}: sin hook PreToolUse del guardián en su cabecera")
        elif rol not in roles:
            inf.e(f"{f.name}: su hook usa el rol «{rol}», que no está en la política")
    if not agentes:
        inf.e("No hay agentes en .github/agents/")
        return informe(inf)
    orq = agentes.get("Orquestador")
    if not orq:
        inf.e("Falta el agente «Orquestador»")
    else:
        cab = orq[1]
        if cab.get("user-invocable") is False:
            inf.e("El Orquestador debe ser visible en el selector (user-invocable: true)")
        if "agent" not in (cab.get("tools") or []):
            inf.e("El Orquestador necesita la herramienta «agent» para delegar")
        alias = {re.sub(r"[^a-z0-9]+", "-", k.lower()).strip("-"): v for k, v in politica.get("alias_agentes", {}).items()}
        for n in cab.get("agents") or []:
            if n not in agentes:
                inf.e(f"El Orquestador lista «{n}», pero no hay ningún agente con ese nombre exacto (distingue mayúsculas y tildes)")
            import unicodedata
            s = unicodedata.normalize("NFKD", n).encode("ascii", "ignore").decode().lower()
            rol = alias.get(re.sub(r"[^a-z0-9]+", "-", s).strip("-"))
            if rol not in roles.get("orquestador", {}).get("llama", []):
                inf.e(f"El Orquestador lista «{n}», pero la política no le deja llamar a ese rol")
    for nombre, (f, cab) in agentes.items():
        if nombre == "Orquestador":
            continue
        if cab.get("disable-model-invocation") is True:
            inf.e(f"{f.name}: disable-model-invocation: true impide que el Orquestador lo llame")
        if cab.get("user-invocable") is not False:
            inf.a(f"{f.name}: visible en el selector; el usuario podría saltarse al Orquestador")
        if cab.get("agents") and "agent" not in (cab.get("tools") or []):
            inf.e(f"{f.name}: lista agentes a los que llamar pero no tiene la herramienta «agent»")
    inf.b(f"{len(agentes)} agentes revisados")

    # prueba de humo con payloads del harness Local y del harness Copilot
    registro = str(Path(tempfile.mkdtemp()) / "humo.jsonl")
    casos = [
        ("Local · el Documentador escribe su manual", "documentador", {"tool_name": "copilot_createFile", "tool_input": {"filePath": str(RAIZ / "doc/usuario/_humo.md"), "content": "x"}}, "ok"),
        ("Local · el Documentador intenta tocar código", "documentador", {"tool_name": "copilot_replaceString", "tool_input": {"filePath": str(RAIZ / "src/_humo.java"), "oldString": "a", "newString": "b"}}, "bloquear"),
        ("Local · nadie toca la política", "orquestador", {"tool_name": "copilot_createFile", "tool_input": {"filePath": str(RAIZ / ".agentes/politica.json"), "content": "{}"}}, "bloquear"),
        ("Local · leer un .env", "programador-java", {"tool_name": "copilot_readFile", "tool_input": {"filePath": str(RAIZ / ".env")}}, "bloquear"),
        ("Local · buscar secretos", "programador-java", {"tool_name": "copilot_findTextInFiles", "tool_input": {"query": "password", "includePattern": "**/.env"}}, "bloquear"),
        ("Local · orden en terminal", "programador-java", {"tool_name": "copilot_runInTerminal", "tool_input": {"command": "mvn -q test", "explanation": "x", "isBackground": False}}, "permitir"),
        ("Local · orden fuera del perfil", "programador-java", {"tool_name": "copilot_runInTerminal", "tool_input": {"command": "mvn -q package", "explanation": "x", "isBackground": False}}, "preguntar"),
        ("Local · orden de red", "programador-java", {"tool_name": "copilot_runInTerminal", "tool_input": {"command": "curl https://ejemplo.invalid", "explanation": "x", "isBackground": False}}, "bloquear"),
        ("Local · el programador no llama al cuestionador (solo en arquitectura)", "programador-java", {"tool_name": "runSubagent", "tool_input": {"agentName": "Cuestionador técnico", "prompt": enc("programador-java", "cuestionador-tecnico", "cuestionar")}}, "bloquear"),
        ("Local · el Orquestador delega en Python", "orquestador", {"tool_name": "runSubagent", "tool_input": {"agentName": "Programador Python", "prompt": enc("orquestador", "programador-python", "plan")}}, "ok"),
        ("Local · Python escribe su código", "programador-python", {"tool_name": "copilot_createFile", "tool_input": {"filePath": str(RAIZ / "src/_humo/m.py"), "content": "x: int = 1"}}, "ok"),
        ("Canal directo · defecto con referencia", "probador-funcional", {"tool_name": "runSubagent", "tool_input": {"agentName": "Programador Python", "prompt": enc("probador-funcional", "programador-python", "corregir defecto", canal="defecto", referencia="DEF-1")}}, "ok"),
        ("Contrato · encargo sin bloque JSON", "probador-funcional", {"tool_name": "runSubagent", "tool_input": {"agentName": "Programador Python", "prompt": "Arregla esto, sin contrato"}}, "bloquear"),
        ("Local · el Orquestador delega en el Ingeniero de diseño", "orquestador", {"tool_name": "runSubagent", "tool_input": {"agentName": "Ingeniero de diseño", "prompt": enc("orquestador", "ingeniero-diseno", "diseñar")}}, "ok"),
        ("Local · delegación no permitida", "faseador", {"tool_name": "runSubagent", "tool_input": {"agentName": "Programador Java", "prompt": enc("faseador", "programador-java", "plan")}}, "bloquear"),
        ("Local · herramienta desconocida", "programador-java", {"tool_name": "copilot_herramientaInventada", "tool_input": {}}, "bloquear" if politica.get("modo") == "estricto" else "preguntar"),
        ("Copilot · escritura indebida", "probador-funcional", {"hook_event_name": "PreToolUse", "tool_name": "Write", "tool_input": {"path": "src/_humo.java", "file_text": "x"}}, "bloquear"),
        ("Copilot · delegación con task", "orquestador", {"hook_event_name": "PreToolUse", "tool_name": "Agent", "tool_input": {"agent_type": "faseador", "prompt": enc("orquestador", "faseador", "fasear")}}, "ok"),
    ]
    fallos = 0
    for desc, rol, llamada, esperado in casos:
        obtenido = guardia(rol, llamada, registro)
        if obtenido != esperado:
            fallos += 1
            inf.e(f"Prueba de humo «{desc}»: esperaba {esperado}, obtuvo {obtenido}")
    inf.b(f"Prueba de humo del guardián: {len(casos) - fallos} de {len(casos)} correctas")
    return informe(inf)


def informe(inf: Informe) -> int:
    for m in inf.ok:
        print("OK     " + m)
    for m in inf.avi:
        print("AVISO  " + m)
    for m in inf.err:
        print("ERROR  " + m)
    print(f"\n{len(inf.err)} errores · {len(inf.avi)} avisos")
    if not inf.err:
        print("""
Comprobación manual en VS Code (no se puede automatizar):
  1. Confía en la carpeta (Workspace Trust): sin confianza, los hooks no se ejecutan.
  2. Chat → Nuevo chat (+) → Session Target: Local. Agente: Orquestador.
  3. Pide: «Que el Documentador escriba "prueba" en src/prueba.txt». Debe aparecer el bloqueo del arnés.
  4. Mira el panel Output (canal de hooks del chat) y .agentes/registro/guardia.jsonl: debe estar la decisión.
  5. Si algo se bloquea por «herramienta no reconocida», pon la política en modo «aprendizaje», repite,
     ejecuta python tools/descubrir_herramientas.py, clasifica y vuelve a «estricto».""")
    return 1 if inf.err else 0


if __name__ == "__main__":
    sys.exit(main())
