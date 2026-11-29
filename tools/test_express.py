#!/usr/bin/env python3
"""Prueba de extremo a extremo del modo express (tools/express.py) con el instalador y el guardián reales.

    python tools/test_express.py

Instala el paquete en un repositorio temporal y recorre /express: planificación (el guardián manda, se exige el
flujo completo y se genera la selección), /express hacer, push bloqueado, autorizar lo que el guardián pregunta
salvo lo prohibido en settings.json, cierres de tarea con TDD comprobado, cierre de fase, Stop hasta terminar,
informe y vuelta a la normalidad; y que otra sesión no hereda express. Sale con 1 si algo falla.
Solo biblioteca estándar.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PKG = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
for _flujo in (sys.stdout, sys.stderr):
    try:
        _flujo.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError, OSError):
        pass
repo = Path(tempfile.mkdtemp(prefix="express-"))
run = lambda *a, **k: subprocess.run(a, capture_output=True, text=True, encoding="utf-8", errors="replace", **k)
run("git", "init", "-q", cwd=repo)
r = run(sys.executable, str(PKG / "tools/instalar_agentes.py"), str(repo), "--claude", "--vscode")
assert r.returncode == 0, r.stdout + r.stderr
(repo / ".gitignore").write_text(".agentes/express/\n.agentes/registro/\n")
run("git", "add", "-A", cwd=repo); run("git", "-c", "user.email=a@b", "-c", "user.name=t", "commit", "-qm", "base", cwd=repo)
env = {**os.environ, "CLAUDE_PROJECT_DIR": str(repo)}
X = repo / "tools/express.py"
S = "sesion-1"
T = repo / "transcripcion.jsonl"
T.write_text("")
fallos = []
n_ok = 0


def hook(ev, carga):
    carga = {"session_id": S, "cwd": str(repo), "transcript_path": str(T), **carga}
    p = subprocess.run([sys.executable, str(X), ev], input=json.dumps(carga).encode(), cwd=repo, env=env,
                       capture_output=True)
    out = p.stdout.decode("utf-8", "replace")
    try:
        j = json.loads(out) if out.strip() else {}
    except ValueError:
        j = {"_texto": out}
    return p.returncode, j, p.stderr.decode("utf-8", "replace")


def decision(res):
    c, j, err = res
    if c == 2:
        return "BLOQUEO"
    return (j.get("hookSpecificOutput") or {}).get("permissionDecision") or ("nada" if not j else "?")


def pre(tool, ti, agente=None):
    carga = {"tool_name": tool, "tool_input": ti, "hook_event_name": "PreToolUse"}
    if agente:
        carga["agent_type"] = agente
    return hook("pre", carga)


def agente(nombre):
    return hook("post", {"tool_name": "Agent", "hook_event_name": "PostToolUse",
                         "tool_input": {"subagent_type": nombre, "description": "x", "prompt": "ENCARGO"},
                         "tool_response": {"content": [{"type": "text", "text": "ENTREGA"}]}})


def dijo(texto):
    with T.open("a", encoding="utf-8") as f:
        f.write(json.dumps({"type": "assistant", "timestamp": "2099-01-01T00:00:00Z",
                            "message": {"content": [{"type": "text", "text": texto}]}}) + "\n")


def comprobar(nombre, cond, detalle=""):
    print(("PASA   " if cond else "FALLA  ") + nombre + (f"  · {detalle}" if detalle and not cond else ""))
    global n_ok
    if not cond:
        fallos.append(nombre)
    else:
        n_ok += 1


def ctx(res):
    return ((res[1].get("hookSpecificOutput") or {}).get("additionalContext") or "")


# --- sin express: transparente
run(sys.executable, str(repo / "tools/modo.py"), "orquestador", cwd=repo)
directo = subprocess.run([sys.executable, str(repo / "tools/guardia.py"), "sesion"], cwd=repo, env=env, capture_output=True,
                         input=json.dumps({"session_id": S, "tool_name": "Bash", "tool_input": {"command": "pip install x"}}).encode())
r = pre("Bash", {"command": "pip install x"})
comprobar("Sin express, pre devuelve lo mismo que el guardián", (r[0], r[1]) == (directo.returncode, json.loads(directo.stdout or b"{}")),
          f"{r} vs {directo.returncode} {directo.stdout[:200]}")
comprobar("Sin express, el Stop no se toca", hook("stop", {})[1] == {})

# --- planificación
r = hook("prompt", {"prompt": "/express validador de pulsaciones"})
comprobar("/express abre la planificación", "PLANIFICACIÓN" in ctx(r))
r = hook("prompt", {"prompt": "Orden express: hacer T-03"})
comprobar("«hacer» sin selección todavía: no ejecuta", "aún no existe" in ctx(r), ctx(r)[:120])
r = pre("Bash", {"command": "pip install x"})
comprobar("En planificación el guardián manda (sigue preguntando)", decision(r) == directo_dec if (directo_dec := decision((directo.returncode, json.loads(directo.stdout or b'{}'), ''))) else False)
for a in ("analista-funcional", "cuestionador-tecnico", "ingeniero-diseno", "faseador"):
    agente(a)
(repo / "doc/tareas").mkdir(parents=True, exist_ok=True)
shutil.copy(PKG / "ejemplos/2026-11-12-boton-modos.md", repo / "doc/tareas/2026-11-28-pulsador.md")
r = hook("stop", {})
comprobar("Stop de planificación sin comité ni Probador: insiste", r[1].get("decision") == "block" and "comité" in r[1].get("reason", ""), str(r[1])[:200])
for a in ("comite-voz", "comite-voz", "comite-presidente", "probador-funcional"):
    agente(a)
r = hook("stop", {})
sel = (repo / "doc/tareas/seleccion-express.md")
comprobar("Stop de planificación completa: genera la selección", r[1].get("decision") != "block" and sel.exists(), str(r[1])[:200])
lineas = [l for l in sel.read_text(encoding="utf-8").splitlines() if l.startswith("- [")]
comprobar("La selección lista las tareas no hechas, con fase", len(lineas) == 6 and not any(" T-01 " in l[:12] for l in lineas) and "## F2" in sel.read_text(),
          "\n".join(lineas))

# --- ejecución
r = hook("prompt", {"prompt": "/express hacer T-03 T-99"})
comprobar("/express hacer T-03 arranca y avisa del ID desconocido", "T-03" in ctx(r) and "T-99" in ctx(r) and "EJECUCIÓN" in ctx(r), ctx(r)[:200])
comprobar("La casilla de T-03 queda marcada", "- [x] T-03" in sel.read_text(encoding="utf-8"))
comprobar("git push se bloquea", decision(pre("Bash", {"command": "git add . && git -C . push origin main"})) == "deny")
comprobar("Lo que el guardián pregunta se autoriza", decision(pre("Bash", {"command": "pip install x"})) == "allow")
r = pre("Bash", {"command": "curl https://example.com"})
comprobar("Lo prohibido por settings.json (curl) no se autoriza", decision(r) in ("deny", "BLOQUEO"), str(r)[:200])
r = pre("Write", {"file_path": str(repo / ".agentes/politica.json"), "content": "{}"})
comprobar("Lo que el guardián bloquea sigue bloqueado", decision(r) in ("deny", "BLOQUEO"), str(r)[:200])
comprobar("AskUserQuestion se rechaza", decision(pre("AskUserQuestion", {"questions": [{"question": "¿pytest?"}]})) == "deny")
cierre = {"command": "python3 tools/gestor_tareas.py estado doc/tareas/2026-11-28-pulsador.md --tarea T-03 --estado hecha --rol orquestador"}
r = pre("Bash", cierre)
comprobar("Cerrar T-03 sin Probador ni programador: rechazado", decision(r) == "deny" and "no ha intervenido" in json.dumps(r[1], ensure_ascii=False), str(r[1])[:200])
agente("programador-arduino"); agente("probador-funcional")
r = pre("Bash", cierre)
comprobar("Cerrar T-03 con el programador antes que el Probador: rechazado (TDD)", decision(r) == "deny" and "TDD" in json.dumps(r[1], ensure_ascii=False))
agente("probador-funcional"); agente("programador-arduino")
r = pre("Bash", cierre)
comprobar("Cerrar T-03 con Probador → programador: lo deja pasar al guardián", decision(r) != "deny" or "express" not in json.dumps(r[1]), str(r)[:200])
r = pre("Bash", {"command": cierre["command"].replace("T-03", "T-04")})
comprobar("Cerrar una tarea no elegida (T-04): rechazado", decision(r) == "deny" and "no es una tarea elegida" in json.dumps(r[1], ensure_ascii=False))
dijo("Listo. EXPRESS-TERMINADO")
r = hook("stop", {})
comprobar("EXPRESS-TERMINADO con T-03 sin terminar en el documento: no deja parar", r[1].get("decision") == "block" and "T-03" in r[1].get("reason", ""), str(r[1])[:200])
doc = repo / "doc/tareas/2026-11-28-pulsador.md"
doc.write_text(doc.read_text(encoding="utf-8").replace("| T-01 | pendiente |", "| T-01 | bloqueada: falta la placa |"), encoding="utf-8")
doc.write_text(re.sub(r"(\| T-03 \|.*\|) pendiente \|", r"\1 bloqueada: falta la placa |", doc.read_text(encoding="utf-8")), encoding="utf-8")
r = hook("stop", {})
comprobar("Con T-03 terminada (bloqueada) falta el cierre de F1: no deja parar", r[1].get("decision") == "block" and "F1" in r[1].get("reason", ""), str(r[1])[:200])
fase = {"command": "python3 tools/express.py fase-cerrada F1"}
r = pre("Bash", fase)
comprobar("Cerrar F1 sin Cuestionador, Probador ni Documentador: rechazado", decision(r) == "deny", str(r[1])[:200])
agente("cuestionador-tecnico"); agente("probador-funcional"); agente("documentador")
comprobar("Cerrar F1 con los tres: aceptado", decision(pre("Bash", fase)) == "allow")
dijo("[DECISION-EXPRESS] uso NVS por defecto\n[BLOQUEO-EXPRESS] T-03 sin placa\nTodo. EXPRESS-TERMINADO")
r = hook("stop", {})
informe = re.search(r"doc/revision/informe-express-[\d-]+\.md", r[1].get("reason", ""))
comprobar("Terminado: genera el informe y pide presentarlo", r[1].get("decision") == "block" and informe, str(r[1])[:200])
dijo("Aquí tienes el informe. EXPRESS-INFORMADO")
r = hook("stop", {})
comprobar("Tras presentarlo, deja parar y cierra express", r[1].get("decision") != "block" and "systemMessage" in r[1], str(r[1]))
texto = (repo / informe.group(0)).read_text(encoding="utf-8") if informe else ""
for trozo in ("| T-03 | F1 | sí | bloqueada", "Probador funcional → programador", "Cierre de F1 (express):", "uso NVS por defecto",
              "Pregunta evitada: «¿pytest?»", "Cierres rechazados por el arnés:", "Intentos de push bloqueados: 1", "curl"):
    comprobar(f"El informe recoge «{trozo}»", trozo in texto)
comprobar("Express cerrado: pre vuelve a ser el guardián", decision(pre("Bash", {"command": "pip install x"})) == directo_dec)

# --- otra sesión no hereda express
hook("prompt", {"prompt": "/express otra cosa"})
S = "sesion-2"
comprobar("Otra sesión no hereda express (Stop libre)", hook("stop", {})[1] == {})
shutil.rmtree(repo, ignore_errors=True)

# --- reutilizar lo que ya generó /orquestador (o /poc): no se repite
repo = Path(tempfile.mkdtemp(prefix="express-"))
run("git", "init", "-q", cwd=repo)
run(sys.executable, str(PKG / "tools/instalar_agentes.py"), str(repo), "--claude")
env = {**os.environ, "CLAUDE_PROJECT_DIR": str(repo)}
X, T, S = repo / "tools/express.py", repo / "transcripcion.jsonl", "sesion-3"
T.write_text("")
run(sys.executable, str(repo / "tools/modo.py"), "orquestador", cwd=repo)
d = repo / "doc"
for ruta, texto in {"analisis/pulsador.md": "# Análisis\n\n**Estado:** aprobado\n",
                    "arquitectura/pulsador.md": "# Arquitectura\n\n**Estado:** aprobado\n",
                    "comite/pulsador/voz-negativista.md": "voz\n", "comite/pulsador/acta-comite.md": "acta\n",
                    "pruebas/pulsador/plan.md": "plan\n"}.items():
    (d / ruta).parent.mkdir(parents=True, exist_ok=True)
    (d / ruta).write_text(texto, encoding="utf-8")
(d / "tareas").mkdir(parents=True, exist_ok=True)
shutil.copy(PKG / "ejemplos/2026-11-12-boton-modos.md", d / "tareas/2026-11-20-pulsador.md")
r = hook("prompt", {"prompt": "/express amplía el pulsador"})
comprobar("La planificación dice qué reutilizar y que no lo repita", "REUTILIZA" in ctx(r) and "Faseador: ya hecho" in ctx(r)
          and "Solo falta" not in ctx(r), ctx(r)[:300])
hook("prompt", {"prompt": "/express fin"})
r = hook("prompt", {"prompt": "/express hacer T-03"})
comprobar("/express hacer sobre lo que dejó /orquestador: ejecuta sin replanificar", "EJECUCIÓN" in ctx(r) and "T-03" in ctx(r),
          ctx(r)[:200])
comprobar("… y genera la selección desde el documento existente", (d / "tareas/seleccion-express.md").exists())
reg = d / "pruebas/unitarias/2026-11-20-pulsador/T-03.json"
reg.parent.mkdir(parents=True, exist_ok=True)
reg.write_text(json.dumps({"tarea": "T-03", "rojo": {"fecha": "2026-11-20", "codigo": 1}}), encoding="utf-8")
agente("programador-arduino")
r = pre("Bash", {"command": "python3 tools/gestor_tareas.py estado doc/tareas/2026-11-20-pulsador.md --tarea T-03 --estado hecha --rol orquestador"})
comprobar("Una tarea con el rojo ya registrado por tdd.py no exige repetir al Probador", "Modo express:" not in json.dumps(r[1], ensure_ascii=False),
          str(r[1])[:200])
hook("prompt", {"prompt": "/express fin"})
(d / "poc").mkdir(exist_ok=True)
(d / "poc/visor.md").write_text("# PoC\n", encoding="utf-8")
r = hook("prompt", {"prompt": "/express pasa la PoC a producción"})
comprobar("Con una PoC, la planificación parte de ella y conserva su código", "doc/poc/visor.md" in ctx(r) and "se conserva" in ctx(r))
print(f"\n{n_ok} de {n_ok + len(fallos)} comprobaciones de express correctas")
shutil.rmtree(repo, ignore_errors=True)
sys.exit(1 if fallos else 0)
