#!/usr/bin/env python3
"""Modo express: el equipo completo de principio a fin, sin parar, con el flujo comprobado.

Se elige con /express y va siempre sobre el modo Orquestador. Tiene dos tiempos:

  1. Planificación (/express <petición>). El arnés funciona como siempre y puede preguntar: análisis,
     Cuestionador, comité, diseño, modelo de datos, Faseador y plan de pruebas. Al parar, express valida el
     documento de tareas (check_tareas.py) y genera doc/tareas/seleccion-express.md con una casilla por tarea.
  2. Ejecución (/express hacer …). Solo las tareas elegidas, sin preguntar ni parar. El único freno es el push.

Es el hook PreToolUse de la sesión y envuelve a tools/guardia.py: sin express activo para esta sesión, devuelve
exactamente lo que diga el guardián. Con express activo:
  · lo que el guardián manda preguntar se autoriza, salvo que choque con permissions.deny de .claude/settings.json;
  · lo que el guardián bloquea sigue bloqueado (el agente recibe el motivo y sigue con otra cosa);
  · `git push` se bloquea siempre; AskUserQuestion se rechaza y el agente decide por defecto;
  · cerrar una tarea (gestor_tareas.py estado … --estado hecha) exige que desde la tarea anterior hayan
    intervenido el Probador y después el programador (si la ficha dice «Pruebas: tdd»);
  · cerrar una fase (express.py fase-cerrada F<n>) exige sus tareas elegidas terminadas y después el
    Cuestionador, el Probador y el Documentador.
La evidencia son los subagentes que la sesión ha llevado a término (evento `post`: PostToolUse de Agent/Task con
subagent_type), anotados aquí mismo.

Otros eventos: `prompt` (UserPromptSubmit), `stop` (Stop: no deja terminar hasta acabar y presentar el informe)
y `permiso` (PermissionRequest: autoriza diálogos que queden, salvo el push). A mano:

    python3 tools/express.py informe          # genera el informe de la sesión express más reciente
    python3 tools/express.py estado           # qué fase, qué tareas y qué falta

Estado y registro en .agentes/express/ (zona protegida). Falla cerrado: un error propio en `pre` bloquea.
Solo biblioteca estándar.
"""
from __future__ import annotations

import datetime as dt
import fnmatch
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # no deja __pycache__ en el proyecto al importar check_tareas

VERSION = "2.0.0"
HERE = Path(__file__).resolve().parent
RAIZ = Path(os.environ.get("CLAUDE_PROJECT_DIR") or HERE.parent)
DIR = RAIZ / ".agentes" / "express"
SELECCION = "doc/tareas/seleccion-express.md"
GUARDIAN = HERE / "guardia.py"

MARCA_FIN = "EXPRESS-TERMINADO"
MARCA_INFORMADO = "EXPRESS-INFORMADO"
MARCA_DECISION = "[DECISION-EXPRESS]"
MARCA_BLOQUEO = "[BLOQUEO-EXPRESS]"
TERMINADAS = {"hecha", "bloqueada", "descartada"}

# Qué subagente cuenta como cada paso. Se ajusta en .agentes/express/config.json → "roles".
ROLES = {
    "analista": r"^analista-funcional$",
    "cuestionador": r"^cuestionador-tecnico$",
    "comite_voz": r"^comite-voz$",
    "comite_presidente": r"^comite-presidente$",
    "diseno": r"^ingeniero-diseno$",
    "faseador": r"^faseador$",
    "probador": r"^probador-funcional$",
    "programador": r"^programador-",
    "documentador": r"^documentador$",
}
NOMBRE = {
    "analista": "Analista funcional", "cuestionador": "Cuestionador técnico", "comite_voz": "voces del comité",
    "comite_presidente": "Presidente del comité", "diseno": "Ingeniero de diseño", "faseador": "Faseador",
    "probador": "Probador funcional", "programador": "programador", "documentador": "Documentador",
}

RE_PUSH = re.compile(r"(^|[\s;&|(`'\"])git(\s+(-C|-c)\s+\S+|\s+--?[\w-]+(=\S+)?)*\s+push\b", re.I)
RE_CIERRE_TAREA = re.compile(r"gestor_tareas\.py\b.*\bestado\b", re.I | re.S)
RE_ARG_TAREA = re.compile(r"--tarea[\s=]+[\"']?(T-\d+)", re.I)
RE_ARG_HECHA = re.compile(r"--estado[\s=]+[\"']?hecha\b", re.I)
RE_FASE_EXPRESS = re.compile(r"express\.py[\"']?\s+fase-cerrada\s+[\"']?([^\s\"']+)", re.I)
RE_ORDEN = re.compile(r"^Orden express:[ \t]*(.*)$", re.M)  # el cuerpo expandido de /express
RE_EXPRESS = re.compile(r"^\s*/express\b[ \t]*(.*)$", re.I | re.S)
RE_OTRO_MODO = re.compile(r"^\s*/(orquestador|poc)\b", re.I)
RE_CONTINUAR = re.compile(r"^\s*(contin[uú]a|sigue)\b", re.I)

AVISO_PUSH = "Modo express: el push lo hace Antonio. No lo intentes de otra forma."


# ------------------------------------------------------------------------------------------------ utilidades
def utf8() -> None:
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError, OSError):
            pass


def ahora() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def leer_json(p: Path, defecto):
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return defecto


def escribir_json(p: Path, datos) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, p)


def config() -> dict:
    c = leer_json(DIR / "config.json", {})
    c.setdefault("max_vueltas", 100)  # 0 = sin límite
    c.setdefault("comite", "siempre")  # «siempre» o «segun_reglas»
    roles = dict(ROLES)
    roles.update(c.get("roles") or {})
    c["roles"] = roles
    c.setdefault("plan_requiere", ["analista", "cuestionador", "comite_voz", "comite_presidente", "diseno",
                                   "faseador", "probador"])
    if c["comite"] != "siempre":
        c["plan_requiere"] = [k for k in c["plan_requiere"] if not k.startswith("comite")]
    c.setdefault("fase_requiere", ["cuestionador", "probador", "documentador"])
    return c


def estado() -> dict:
    return leer_json(DIR / "estado.json", {})


def guardar(e: dict) -> None:
    escribir_json(DIR / "estado.json", e)


def anotar(tipo: str, **datos) -> None:
    DIR.mkdir(parents=True, exist_ok=True)
    with open(DIR / "eventos.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"hora": ahora(), "tipo": tipo, **datos}, ensure_ascii=False) + "\n")


def eventos(e: dict) -> list[dict]:
    """Eventos de la sesión express en curso (desde su «inicio»)."""
    p = DIR / "eventos.jsonl"
    if not p.exists():
        return []
    out, dentro = [], False
    for linea in p.read_text(encoding="utf-8-sig").splitlines():
        try:
            ev = json.loads(linea)
        except ValueError:
            continue
        if ev.get("tipo") == "inicio":
            dentro = ev.get("id") == e.get("id")
        if dentro:
            out.append(ev)
    return out


def git(*args: str) -> str:
    try:
        r = subprocess.run(["git", *args], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=30)
        return r.stdout.rstrip() if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def ordenes(ti) -> list[str]:
    if not isinstance(ti, dict):
        return []
    return [v for k, v in ti.items() if k in ("command", "cmd", "script") and isinstance(v, str)]


def es_push(ti) -> bool:
    return any(RE_PUSH.search(o) for o in ordenes(ti))


def emitir(obj: dict) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False))
    sys.stdout.flush()


def decision_pre(valor: str, motivo: str) -> int:
    # Mismo formato que guardia.py: hookSpecificOutput (Claude Code) y campos de primer nivel (Copilot).
    emitir({"permissionDecision": valor, "permissionDecisionReason": motivo,
            "hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": valor,
                                   "permissionDecisionReason": motivo}})
    return 0


def contexto(texto: str) -> int:
    emitir({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": texto}})
    return 0


def bloquear_stop(motivo: str) -> int:
    emitir({"decision": "block", "reason": motivo})
    return 0


def de_esta_sesion(e: dict, payload: dict) -> bool:
    """Express solo actúa en la sesión que lo activó (otra sesión, o tras /clear, vuelve a lo normal)."""
    sid = str(payload.get("session_id") or "")
    return bool(e.get("id")) and not e.get("cerrado") and (not e.get("sesion") or not sid or sid == e["sesion"])


def rel(p: Path) -> str:
    try:
        return p.resolve().relative_to(RAIZ.resolve()).as_posix()
    except ValueError:
        return str(p)


# ------------------------------------------------------------------------------------------------ guardián
def guardian(bruto: bytes) -> tuple[int, str, str]:
    """Juzga la llamada con tools/guardia.py sesion y la misma carga. Por defecto, en este mismo proceso (ahorra
    arrancar otro Python en cada llamada); un fallo de cualquier tipo es un bloqueo."""
    orden = leer_json(DIR / "config.json", {}).get("guardia_cmd")
    if not orden and not os.environ.get("EXPRESS_GUARDIAN_APARTE"):
        return guardian_en_proceso(bruto)
    try:
        if orden:  # orden de shell propia (raro; por defecto se usa el guardián del paquete)
            r = subprocess.run(orden, shell=True, input=bruto, cwd=RAIZ, capture_output=True, timeout=60)
        else:
            r = subprocess.run([sys.executable, str(GUARDIAN), "sesion"], input=bruto, cwd=RAIZ,
                               capture_output=True, timeout=60)
        return r.returncode, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")
    except (OSError, subprocess.SubprocessError) as ex:
        return 2, "", f"[express] BLOQUEADO: no se pudo lanzar el guardián ({ex})."


def guardian_en_proceso(bruto: bytes) -> tuple[int, str, str]:
    import io  # noqa: PLC0415
    import runpy  # noqa: PLC0415
    salida, errores = io.StringIO(), io.StringIO()
    viejo = (sys.argv, sys.stdin, sys.stdout, sys.stderr)
    sys.path.insert(0, str(HERE))
    try:
        sys.argv = [str(GUARDIAN), "sesion"]
        sys.stdin = io.TextIOWrapper(io.BytesIO(bruto), encoding="utf-8")
        sys.stdout, sys.stderr = salida, errores
        codigo = 0
        try:
            runpy.run_path(str(GUARDIAN), run_name="__main__")
        except SystemExit as fin:
            codigo = fin.code if isinstance(fin.code, int) else (0 if fin.code is None else 2)
    except Exception as ex:  # noqa: BLE001 - falla cerrado
        return 2, "", f"[express] BLOQUEADO por error al ejecutar el guardián ({type(ex).__name__}: {ex})."
    finally:
        sys.argv, sys.stdin, sys.stdout, sys.stderr = viejo
    return codigo, salida.getvalue(), errores.getvalue()


def reglas_deny() -> list[str]:
    datos = leer_json(RAIZ / ".claude" / "settings.json", {})
    return [r for r in ((datos.get("permissions") or {}).get("deny") or []) if isinstance(r, str)]


def choca_con_deny(tool: str, ti: dict) -> str:
    """Regla de permissions.deny que prohíbe esta llamada, si la hay. Express nunca autoriza contra ellas."""
    trozos = [t.strip() for o in ordenes(ti) for t in re.split(r"&&|\|\||[;|\n]", o)]
    ruta = ""
    for k in ("file_path", "path", "notebook_path"):
        if isinstance(ti.get(k), str):
            ruta = ti[k].replace("\\", "/")
            try:
                ruta = Path(ruta).resolve().relative_to(RAIZ.resolve()).as_posix()
            except (ValueError, OSError):
                pass
    for regla in reglas_deny():
        m = re.fullmatch(r"(\w+)\((.*)\)", regla)
        if not m:
            if regla == tool:
                return regla
            continue
        clase, arg = m.groups()
        if clase == "Bash" and trozos:
            prefijo = arg[:-2] if arg.endswith(":*") else arg
            if any(t == prefijo or t.startswith(prefijo + " ") or (arg.endswith(":*") and t.startswith(prefijo))
                   for t in trozos):
                return regla
        elif ruta and ((clase == "Read" and tool in ("Read", "Grep", "Glob")) or
                       (clase == "Edit" and tool in ("Edit", "Write", "MultiEdit", "NotebookEdit"))):
            patron = arg[2:] if arg.startswith("./") else arg
            if any(fnmatch.fnmatch(ruta, p) for p in {patron, patron.replace("**/", "")}):
                return regla
    return ""


# ------------------------------------------------------------------------------------------------ tareas
def _check_tareas():
    sys.path.insert(0, str(HERE))
    import check_tareas  # noqa: PLC0415
    return check_tareas


def leer_documento(ruta: Path) -> tuple[dict, dict, list[str]]:
    """(tareas, {T-nn: pruebas}, errores) del documento de tareas, con las reglas de check_tareas.py."""
    ct = _check_tareas()
    texto = ruta.read_text(encoding="utf-8-sig")
    inf = ct.Informe()
    ct.DOCUMENTO = ruta
    tareas, _orden = ct.validar(texto, inf)
    sec = ct.secciones(texto)
    fic = ct.fichas(sec.get("fichas", []), ct.Informe())
    pruebas = {t: f["campos"].get("Pruebas", "").strip().lower() for t, f in fic.items()}
    orden_fase = {r.get("Fase", ""): i for i, r in enumerate(ct.tabla(sec.get("fases", []))) if r.get("Fase")}
    for t in tareas.values():
        t["orden"] = orden_fase.get(t["fase"], 99)
    return tareas, pruebas, inf.errores


def documento_tareas(e: dict) -> Path | None:
    if e.get("doc_tareas") and (RAIZ / e["doc_tareas"]).is_file():
        return RAIZ / e["doc_tareas"]
    carpeta = RAIZ / "doc" / "tareas"
    desde = dt.datetime.fromisoformat(e["desde"]).timestamp() - 5 if e.get("desde") else 0
    todos = [p for p in carpeta.glob("*.md") if p.name != Path(SELECCION).name] if carpeta.is_dir() else []
    nuevos = [p for p in todos if p.stat().st_mtime >= desde]
    candidatos = nuevos or todos  # sin uno nuevo, el que ya dejó /orquestador (o un express anterior)
    return max(candidatos, key=lambda p: p.stat().st_mtime) if candidatos else None


def generar_seleccion(doc: Path, tareas: dict) -> Path:
    destino = RAIZ / SELECCION
    previas = {t for t, marcada, _ in leer_seleccion() if marcada} if destino.exists() else set()
    lineas = [f"# Selección express · {rel(doc)}", "",
              "Marca con `[x]` lo que quieres que haga express y escribe `/express hacer`, o elige directamente con",
              "`/express hacer T-01 T-03`, `/express hacer todas` o `/express hacer todas menos T-04`.",
              "Lo que quede sin marcar no se toca. Las tareas ya hechas o descartadas no salen.",
              f"<!-- Generado por tools/express.py desde {rel(doc)}. Cambia solo las casillas. -->", ""]
    fase = None
    orden = sorted((t for t, d in tareas.items() if d["estado"] not in {"hecha", "descartada"}),
                   key=lambda t: (tareas[t]["orden"], int(t[2:])))
    for t in orden:
        d = tareas[t]
        if d["fase"] != fase:
            fase = d["fase"]
            lineas += ["", f"## {fase}", ""]
        deps = ", ".join(d["deps"]) or "—"
        extra = f" · {d['estado']}" + (f": {d['motivo']}" if d.get("motivo") else "") if d["estado"] != "pendiente" else ""
        lineas.append(f"- [{'x' if t in previas else ' '}] {t} · {d['titulo']} · {d['rol']} · depende de: {deps}{extra}")
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return destino


RE_CASILLA = re.compile(r"^(\s*-\s*\[)([ xX])(\]\s*)(T-\d+)(.*)$")


def leer_seleccion() -> list[tuple[str, bool, str]]:
    p = RAIZ / SELECCION
    if not p.exists():
        return []
    out = []
    for linea in p.read_text(encoding="utf-8-sig").splitlines():
        m = RE_CASILLA.match(linea)
        if m:
            out.append((m.group(4), m.group(2) in "xX", m.group(5).strip().lstrip("·").strip()))
    return out


def marcar_seleccion(elegidas: set[str]) -> None:
    p = RAIZ / SELECCION
    lineas = []
    for linea in p.read_text(encoding="utf-8-sig").splitlines():
        m = RE_CASILLA.match(linea)
        if m:
            linea = m.group(1) + ("x" if m.group(4) in elegidas else " ") + m.group(3) + m.group(4) + m.group(5)
        lineas.append(linea)
    p.write_text("\n".join(lineas) + "\n", encoding="utf-8")


def elegir(ids: list[str], marcadas: list[str], args: str) -> tuple[list[str], list[str]]:
    """«todas», «todas menos A B», «A B C» o nada (= las marcadas). Devuelve (elegidas en orden, desconocidas)."""
    palabras = [w for w in re.split(r"[\s,;]+", args.strip()) if w]
    bajas = [w.lower() for w in palabras]
    conocidas = {i.lower(): i for i in ids}
    desconocidas: list[str] = []

    def resolver(ws):
        res = set()
        for w in ws:
            if w.lower() in conocidas:
                res.add(conocidas[w.lower()])
            else:
                desconocidas.append(w)
        return res

    if bajas[:1] == ["todas"]:
        quitar = resolver(palabras[2:] if bajas[1:2] == ["menos"] else palabras[1:])
        return [i for i in ids if i not in quitar], desconocidas
    if palabras:
        pedidas = resolver(palabras)
        return [i for i in ids if i in pedidas], desconocidas
    return [i for i in ids if i in marcadas], desconocidas


# ------------------------------------------------------------------------------------------------ flujo
def registrar_rol(payload: dict) -> None:
    if payload.get("tool_name") not in ("Agent", "Task"):
        return
    ti = payload.get("tool_input") or {}
    rol = ti.get("subagent_type") or ti.get("agent") or ""
    if rol:
        anotar("rol", rol=str(rol), quien=str(payload.get("agent_type") or "sesion"))


def pasos_de(rol: str, c: dict) -> list[str]:
    return [k for k, patron in c["roles"].items() if re.search(patron, rol, re.I)]


def vistos(evs: list[dict], c: dict) -> list[str]:
    out: list[str] = []
    for ev in evs:
        if ev.get("tipo") == "rol":
            for k in pasos_de(ev.get("rol", ""), c):
                if k not in out:
                    out.append(k)
    return out


def tramo(evs: list[dict], tarea: str | None = None) -> list[dict]:
    """Eventos desde el último corte. Un intento de cierre de la misma tarea que no llegó a «hecha» no corta."""
    cortes = {"ejecucion", "tarea-cierre", "fase-cerrada", "tdd-reinicio"}
    idx = -1
    for n, ev in enumerate(evs):
        if ev.get("tipo") in cortes and not (ev.get("tipo") == "tarea-cierre" and ev.get("id") == tarea):
            idx = n
    return evs[idx + 1:]


RE_ESTADO_DOC = re.compile(r"\*\*Estado:\*\*\s*([^\n*]+)")


def estado_doc(p: Path) -> str:
    try:
        m = RE_ESTADO_DOC.search(p.read_text(encoding="utf-8-sig")[:3000])
    except OSError:
        return ""
    return m.group(1).strip().lower() if m else ""


def previos() -> dict[str, list[str]]:
    """Lo que ya existe en el proyecto, hecho por /orquestador, /poc o un express anterior: cuenta como paso
    dado para no repetirlo. {paso: [rutas que lo prueban]}."""
    doc = RAIZ / "doc"
    g = lambda patron: sorted(p for p in doc.glob(patron) if p.is_file())  # noqa: E731
    analisis, arquitectura = g("analisis/*.md"), g("arquitectura/*.md")
    cuestionados = [p for p in analisis + arquitectura if estado_doc(p) in ("cuestionado", "aprobado", "vigente")]
    actas_cuestionador = sorted((RAIZ / ".agentes" / "registro" / "actas").glob("*")) if (
        RAIZ / ".agentes" / "registro" / "actas").is_dir() else []
    out = {
        "analista": analisis,
        "cuestionador": cuestionados + actas_cuestionador[:1],
        "comite_voz": g("comite/*/voz-*.md"),
        "comite_presidente": g("comite/*/acta-comite.md"),
        "diseno": arquitectura,
        "faseador": [p for p in g("tareas/*.md") if p.name != Path(SELECCION).name],
        "probador": g("pruebas/**/plan.md"),
    }
    return {k: [rel(p) for p in v] for k, v in out.items() if v}


def fichas_poc() -> list[str]:
    return [rel(p) for p in sorted((RAIZ / "doc" / "poc").glob("*.md"))] if (RAIZ / "doc" / "poc").is_dir() else []


def faltan_plan(e: dict, c: dict) -> list[str]:
    evs = eventos(e)
    corte = next((n for n, ev in enumerate(evs) if ev.get("tipo") == "ejecucion"), len(evs))
    v = set(vistos(evs[:corte], c)) | set(previos())
    return [k for k in c["plan_requiere"] if k not in v]


def tdd_registrado(doc: Path | None, tid: str) -> dict:
    """Rojo y verde que ya registró tools/tdd.py para la tarea (doc/pruebas/unitarias/<documento>/T-nn.json)."""
    if not doc:
        return {}
    return leer_json(doc.resolve().parent.parent / "pruebas" / "unitarias" / doc.stem / f"{tid}.json", {})


def nombres(claves) -> str:
    return ", ".join(NOMBRE.get(k, k) for k in claves)


def comprobar_cierre_tarea(e: dict, c: dict, tid: str) -> str:
    """Motivo para rechazar el cierre de una tarea, o "" si el flujo se cumplió."""
    sel = e.get("seleccion") or []
    if tid not in sel:
        return f"{tid} no es una tarea elegida ({', '.join(sel) or 'ninguna'}). No la toques."
    doc = documento_tareas(e)
    pruebas = ""
    if doc:
        try:
            _t, pr, _err = leer_documento(doc)
            pruebas = pr.get(tid, "")
        except Exception:  # noqa: BLE001 - si no se puede leer, se exige el flujo completo
            pruebas = "tdd"
    v = vistos(tramo(eventos(e), tid), c)
    reg = tdd_registrado(doc, tid)
    if reg.get("rojo") and "probador" not in v:
        v.insert(0, "probador")  # las pruebas ya estaban escritas y en rojo (de antes o de otro modo): no se repiten
    if reg.get("verde") and "programador" not in v:
        v.append("programador")
    tdd = pruebas in ("", "tdd")
    if tdd and "programador" in v and "probador" not in v:
        anotar("tdd-reinicio", id=tid)
        return (f"{tid}: el programador trabajó sin pruebas previas del Probador. TDD: repite la tarea empezando "
                "por el Probador (pruebas en rojo) y después el programador.")
    if tdd and "probador" in v and "programador" in v and v.index("probador") > v.index("programador"):
        anotar("tdd-reinicio", id=tid)
        return f"{tid}: el programador entró antes que el Probador. TDD: repite la tarea en ese orden."
    falta = [k for k in (["probador", "programador"] if tdd else ["programador"]) if k not in v]
    if falta:
        return f"{tid}: desde la tarea anterior no ha intervenido {nombres(falta)}."
    anotar("tarea-cierre", id=tid, pasos=v)
    return ""


def comprobar_cierre_fase(e: dict, c: dict, fase: str) -> str:
    doc = documento_tareas(e)
    if not doc:
        return "no encuentro el documento de tareas"
    tareas, _p, _err = leer_documento(doc)
    sel = [t for t in e.get("seleccion") or [] if tareas.get(t, {}).get("fase") == fase]
    if not sel:
        return f"la fase {fase} no tiene tareas elegidas"
    if fase in {ev.get("fase") for ev in eventos(e) if ev.get("tipo") == "fase-cerrada"}:
        return f"la fase {fase} ya estaba cerrada"
    abiertas = [t for t in sel if tareas[t]["estado"] not in TERMINADAS]
    if abiertas:
        return f"no se puede cerrar {fase}: faltan {', '.join(abiertas)} (estado en {rel(doc)})"
    v = vistos(tramo(eventos(e)), c)
    falta = [k for k in c["fase_requiere"] if k not in v]
    if falta:
        return (f"no se puede cerrar {fase}: tras su última tarea no ha intervenido {nombres(falta)}. Cierre de fase: "
                "Cuestionador (verificar), Probador (regresión y humo) y Documentador.")
    anotar("fase-cerrada", fase=fase, pasos=v)
    return ""


def fases_elegidas(e: dict, tareas: dict) -> list[str]:
    out = []
    for t in e.get("seleccion") or []:
        f = tareas.get(t, {}).get("fase")
        if f and f not in out:
            out.append(f)
    return out


# ------------------------------------------------------------------------------------------------ eventos
def cmd_pre(payload: dict, bruto: bytes) -> int:
    e = estado()
    activo = de_esta_sesion(e, payload)
    if not activo or e.get("fase") != "ejecucion":
        codigo, out, err = guardian(bruto)
        sys.stdout.write(out)
        sys.stderr.write(err)
        return codigo

    c = config()
    tool = payload.get("tool_name") or ""
    ti = payload.get("tool_input") or {}
    if es_push(ti):
        e["push_intentado"] = True
        guardar(e)
        anotar("push-bloqueado", orden=ordenes(ti)[:1])
        return decision_pre("deny", AVISO_PUSH + " Si quedan tareas, sigue con ellas; si está todo terminado y "
                                                 "cerrado, escribe " + MARCA_FIN + ".")
    if tool == "AskUserQuestion":
        preguntas = [q.get("question", "") for q in ti.get("questions", []) if isinstance(q, dict)]
        anotar("pregunta-evitada", preguntas=preguntas)
        return decision_pre("deny", "Modo express: no preguntes. Elige la opción recomendada o la más prudente y "
                                    "reversible, anótala en una línea que empiece por " + MARCA_DECISION + " y sigue.")
    for o in ordenes(ti):
        m = RE_FASE_EXPRESS.search(o)
        if m:
            motivo = comprobar_cierre_fase(e, c, m.group(1))
            if motivo:
                anotar("cierre-rechazado", que=f"fase {m.group(1)}", motivo=motivo)
                return decision_pre("deny", "Modo express: " + motivo)
            return decision_pre("allow", f"Modo express: fase {m.group(1)} cerrada en express")
        if RE_CIERRE_TAREA.search(o) and RE_ARG_HECHA.search(o) and RE_ARG_TAREA.search(o):
            tid = RE_ARG_TAREA.search(o).group(1)
            motivo = comprobar_cierre_tarea(e, c, tid)
            if motivo:
                anotar("cierre-rechazado", que=tid, motivo=motivo)
                return decision_pre("deny", "Modo express: " + motivo)

    codigo, out, err = guardian(bruto)
    objeto = (ordenes(ti) or [str(ti.get("file_path", ""))])[0][:200]
    if codigo == 2:
        anotar("bloqueo-guardian", herramienta=tool, objeto=objeto, motivo=err.strip()[:400])
        sys.stderr.write(err.rstrip() + f"\n[express] No insistas: anótalo con {MARCA_BLOQUEO} y sigue con otra cosa.\n")
        return 2
    try:
        salida = json.loads(out) if out.strip() else None
    except ValueError:
        salida = None
    if not isinstance(salida, dict):
        sys.stdout.write(out)
        sys.stderr.write(err)
        return codigo
    hso = salida.get("hookSpecificOutput") or {}
    valor = hso.get("permissionDecision") or salida.get("permissionDecision")
    if valor == "deny":
        anotar("bloqueo-guardian", herramienta=tool, objeto=objeto,
               motivo=str(hso.get("permissionDecisionReason", ""))[:400])
    if valor != "ask":
        sys.stdout.write(out)
        return codigo
    regla = choca_con_deny(tool, ti)
    if regla:
        anotar("bloqueo-settings", herramienta=tool, objeto=objeto, regla=regla)
        return decision_pre("deny", f"Modo express: prohibido por .claude/settings.json ({regla}). Anótalo con "
                                    f"{MARCA_BLOQUEO} y sigue.")
    razon = str(hso.get("permissionDecisionReason") or salida.get("permissionDecisionReason") or "")
    anotar("auto-autorizado", herramienta=tool, objeto=objeto, motivo=razon[:300])
    return decision_pre("allow", "Modo express (autorizado sin preguntar). " + razon)


def cmd_post(payload: dict, _bruto: bytes) -> int:
    """PostToolUse de Agent/Task: el subagente ya ha terminado. Es la evidencia de cada paso del flujo."""
    if de_esta_sesion(estado(), payload):
        registrar_rol(payload)
    return 0


def cmd_permiso(payload: dict, _bruto: bytes) -> int:
    e = estado()
    if not de_esta_sesion(e, payload) or e.get("fase") != "ejecucion":
        return 0
    ti = payload.get("tool_input") or {}
    if es_push(ti) or choca_con_deny(payload.get("tool_name") or "", ti):
        anotar("permiso-denegado", herramienta=payload.get("tool_name", ""))
        emitir({"hookSpecificOutput": {"hookEventName": "PermissionRequest",
                                       "decision": {"behavior": "deny", "message": AVISO_PUSH}}})
        return 0
    anotar("permiso-autorizado", herramienta=payload.get("tool_name", ""))
    emitir({"hookSpecificOutput": {"hookEventName": "PermissionRequest", "decision": {"behavior": "allow"}}})
    return 0


PLAN = (
    "MODO EXPRESS · PLANIFICACIÓN. Eres el Orquestador. Todavía NO se implementa nada. Sigue el flujo COMPLETO sin "
    "saltarte nada, con preguntas a Antonio si hacen falta: clasificar, análisis funcional, Cuestionador, comité "
    "(SIEMPRE, aunque el umbral no lo pida), arquitectura (Ingeniero de diseño), modelo de datos si aplica, el "
    "Faseador genera TODAS las tareas del proyecto en doc/tareas/ y el Probador hace el plan de pruebas adversario. "
    "El arnés comprueba que han intervenido todos. Al terminar, para: express valida el documento de tareas, genera "
    + SELECCION + " y Antonio elige qué se hace."
)
FLUJO = (
    "FLUJO OBLIGATORIO (el arnés lo comprueba con los subagentes que lanzas y con el documento de tareas): en cada "
    "tarea elegida, si su ficha dice «Pruebas: tdd», primero probador-funcional escribe las pruebas en rojo y después "
    "el programador hasta verde; la tarea se cierra con gestor_tareas.py estado … --estado hecha (el arnés lo rechaza "
    "si falta un paso y te dice cuál). Al acabar las tareas elegidas de una fase: cuestionador-tecnico (verificar), "
    "probador-funcional (regresión y humo), documentador, bitácora y estado.py; después «python3 tools/express.py "
    "fase-cerrada F<n>». Si todas las tareas de la fase están hechas y no hay decisiones pendientes, ciérrala también "
    "en el documento con gestor_tareas.py fase; si no se puede (tareas no elegidas, decisiones sin ratificar o UAT de "
    "una fase entregable), déjala abierta: lo verá Antonio en el informe. NO pidas /clear entre fases. "
    "Decisiones: las del carril asíncrono, regístralas con decision_auto.py como siempre; si hace falta el comité, "
    "lánzalo y elige la opción más conservadora con " + MARCA_DECISION + "; lo irreversible no se toma: "
    + MARCA_BLOQUEO + " y sigue."
)
REGLAS = (
    "MODO EXPRESS · EJECUCIÓN. Trabaja de principio a fin sin pedir confirmación ni preguntar: si dudas, elige la "
    "opción recomendada o la más prudente y reversible y anótala en una línea que empiece por " + MARCA_DECISION + ". "
    "Nunca hagas git push: lo hace Antonio. Si el guardián prohíbe algo, no lo intentes con variantes: anótalo con "
    + MARCA_BLOQUEO + " y sigue con otra cosa. Cuando esté TODO terminado y cerrado, escribe " + MARCA_FIN + "."
)


def texto_reutilizar(hay: dict, c: dict) -> str:
    poc = fichas_poc()
    if not hay and not poc:
        return "No hay trabajo previo en doc/: empieza desde el principio."
    partes = ["REUTILIZA LO QUE YA EXISTE y no lo repitas: lo que hizo /orquestador, /poc o un express anterior "
              "vale y el arnés ya lo cuenta como hecho."]
    for k in c["plan_requiere"]:
        if k in hay:
            partes.append(f"{NOMBRE.get(k, k)}: ya hecho ({', '.join(hay[k][:3])}{'…' if len(hay[k]) > 3 else ''}).")
    falta = [k for k in c["plan_requiere"] if k not in hay]
    if falta:
        partes.append("Solo falta: " + nombres(falta) + ".")
    partes.append("Si la petición es la misma, no relances esos pasos. Si cambia o amplía algo, encárgalos en modo "
                  "«incorporar respuestas» o «evaluar impacto» sobre el documento existente, nunca uno nuevo desde cero. "
                  "Las tareas ya «hecha» del documento de tareas no se repiten; si hay que añadir tareas, el Faseador "
                  "las añade al mismo documento.")
    if poc:
        partes.append("Hay PoC (" + ", ".join(poc[:3]) + "): es el punto de partida (promoción de PoC). El análisis "
                      "parte de su ficha y el código que ya funciona se conserva; no se reescribe lo que ya hace.")
    return " ".join(partes)


def nuevo_estado(payload: dict, fase: str) -> dict:
    return {"id": dt.datetime.now().strftime("%Y%m%d-%H%M%S"), "fase": fase, "cerrado": False,
            "sesion": str(payload.get("session_id") or ""), "desde": ahora(),
            "base": git("rev-parse", "HEAD"), "rama": git("rev-parse", "--abbrev-ref", "HEAD"),
            "sucio_al_empezar": [l for l in git("status", "--porcelain").splitlines()
                                 if ".agentes/" not in l and "__pycache__" not in l]}


def empezar_ejecucion(e: dict, seleccion: list[str] | None) -> None:
    e.update({"fase": "ejecucion", "cerrado": False, "vueltas": 0, "push_intentado": False,
              "informe": None, "informado": False})
    if seleccion is not None:
        e["seleccion"] = seleccion
    guardar(e)
    anotar("ejecucion", seleccion=e.get("seleccion"))


def cmd_prompt(payload: dict, _bruto: bytes) -> int:
    texto = payload.get("prompt") or ""
    m = RE_ORDEN.search(texto)
    if m:
        texto = "/express " + m.group(1)
    e = estado()
    vivo = de_esta_sesion(e, payload)

    if RE_OTRO_MODO.match(texto) and vivo:
        e["cerrado"] = True
        guardar(e)
        anotar("cerrado", motivo="cambio de modo")
        return contexto("Modo express DESACTIVADO por el cambio de modo. Vuelven las reglas normales del arnés.")

    m = RE_EXPRESS.match(texto)
    if not m:
        if vivo and e.get("fase") == "ejecucion" and RE_CONTINUAR.match(texto):
            e["sesion"] = str(payload.get("session_id") or e.get("sesion") or "")
            empezar_ejecucion(e, None)
            return contexto(REGLAS + " Sigues con las tareas elegidas: " + ", ".join(e.get("seleccion") or []) + ". " + FLUJO)
        if e.get("id") and not e.get("cerrado") and not vivo and RE_CONTINUAR.match(texto):
            e["sesion"] = str(payload.get("session_id") or "")  # «continúa» en otra sesión la retoma
            empezar_ejecucion(e, None) if e.get("fase") == "ejecucion" else guardar(e)
            return contexto((REGLAS + " " + FLUJO) if e.get("fase") == "ejecucion" else PLAN)
        return 0

    resto = m.group(1).strip()
    sub = resto.split(None, 1)[0].lower() if resto else ""
    args = resto.split(None, 1)[1] if len(resto.split(None, 1)) > 1 else ""

    if sub in ("fin", "off", "salir", "parar"):
        if e.get("id") and not e.get("cerrado"):
            e["cerrado"] = True
            guardar(e)
            anotar("cerrado", motivo="/express fin")
        return contexto("Modo express DESACTIVADO. Sigues en modo Orquestador con las reglas normales del arnés.")

    if sub in ("hacer", "ejecutar"):
        if not e.get("id") or e.get("cerrado") or not leer_seleccion():
            # Sin planificación express: se parte de lo que ya generó /orquestador (documento de tareas existente).
            nuevo = e if (e.get("id") and not e.get("cerrado")) else nuevo_estado(payload, "plan")
            doc = documento_tareas({**nuevo, "desde": None, "doc_tareas": None})
            if not doc:
                if nuevo is e:
                    return contexto(f"Modo express: aún no existe {SELECCION}: la planificación no ha terminado. "
                                    "Díselo a Antonio en una línea. No hagas nada más.")
                return contexto("Modo express: no hay planificación ni documento de tareas en doc/tareas/. Dile a "
                                "Antonio en una línea que empiece con «/express <petición>». No hagas nada más.")
            tareas, _p, errores = leer_documento(doc)
            if errores:
                return contexto(f"Modo express: {rel(doc)} no pasa check_tareas.py ({'; '.join(errores[:5])}). Díselo a "
                                "Antonio en una línea y no hagas nada más.")
            if nuevo is not e:
                e = nuevo
                anotar("inicio", id=e["id"], peticion="(sobre lo ya planificado)", reutilizado=previos())
            e["doc_tareas"] = rel(doc)
            generar_seleccion(doc, tareas)
            guardar(e)
        e["sesion"] = str(payload.get("session_id") or e.get("sesion") or "")
        lista = leer_seleccion()
        if not lista:
            return contexto(f"Modo express: aún no existe {SELECCION}. Dile a Antonio en una línea que la "
                            "planificación no ha terminado. No hagas nada más.")
        forzar = bool(re.search(r"\bforzar\b", args, re.I))
        args = re.sub(r"\bforzar\b", " ", args, flags=re.I)
        if e.get("fase") == "plan":
            falta = faltan_plan(e, config())
            if falta and not forzar:
                guardar(e)
                return contexto("Modo express: NO se ejecuta. La planificación no pasó por " + nombres(falta) +
                                ". Díselo a Antonio en una línea: puede completarla o repetir la orden con «forzar». "
                                "No hagas nada más.")
            e["plan_forzado"] = falta if forzar else []
        elegidas, desconocidas = elegir([t for t, _, _ in lista], [t for t, mk, _ in lista if mk], args)
        aviso = f" Ignorados (no están en la selección): {', '.join(desconocidas)}." if desconocidas else ""
        if not elegidas:
            guardar(e)
            return contexto("Modo express: no hay ninguna tarea elegida." + aviso +
                            " Díselo a Antonio en una línea y no hagas nada.")
        marcar_seleccion(set(elegidas))
        empezar_ejecucion(e, elegidas)
        resto_ids = [t for t, _, _ in lista if t not in elegidas]
        return contexto(REGLAS + " TAREAS: haz SOLO estas, en el orden del documento: " + ", ".join(elegidas) +
                        ". No toques las no elegidas (" + (", ".join(resto_ids) or "ninguna") + "): quedan pendientes. "
                        "Si una elegida no se puede hacer sin otra no elegida, márcala bloqueada con gestor_tareas.py "
                        "(--motivo «depende de T-nn, no elegida») y sigue. " + FLUJO + aviso)

    # /express <petición>: planificación nueva, reutilizando lo que ya haya
    e = nuevo_estado(payload, "plan")
    guardar(e)
    hay = previos()
    anotar("inicio", id=e["id"], peticion=resto[:300], reutilizado=hay)
    return contexto(PLAN + " " + texto_reutilizar(hay, config()) +
                    (" Petición: " + resto if resto else " Pregunta a Antonio qué quiere conseguir."))


def ultimo_texto(payload: dict) -> str:
    if isinstance(payload.get("last_assistant_message"), str):
        return payload["last_assistant_message"]
    texto = ""
    for ent in transcripcion(payload):
        if ent.get("type") == "assistant":
            trozos = textos(ent)
            if any(t.strip() for t in trozos):
                texto = "\n".join(trozos)
    return texto


def transcripcion(payload: dict):
    p = payload.get("transcript_path")
    if not p or not os.path.exists(p):
        return
    with open(p, encoding="utf-8", errors="replace") as f:
        for linea in f:
            try:
                yield json.loads(linea)
            except ValueError:
                continue


def textos(ent: dict) -> list[str]:
    cont = (ent.get("message") or {}).get("content")
    if isinstance(cont, str):
        return [cont]
    return [b.get("text", "") for b in cont or [] if isinstance(b, dict) and b.get("type") == "text"]


def marcas(payload: dict, e: dict) -> tuple[list[str], list[str]]:
    """Líneas [DECISION-EXPRESS] y [BLOQUEO-EXPRESS] del agente desde que empezó la sesión express."""
    desde = dt.datetime.fromisoformat(e["desde"]).astimezone(dt.timezone.utc) if e.get("desde") else None
    dec, blo = [], []
    for ent in transcripcion(payload):
        if ent.get("type") != "assistant":
            continue
        try:
            cuando = dt.datetime.fromisoformat(str(ent.get("timestamp", "")).replace("Z", "+00:00"))
            if desde and cuando < desde:
                continue
        except ValueError:
            pass
        for t in textos(ent):
            for linea in t.splitlines():
                for marca, lista in ((MARCA_DECISION, dec), (MARCA_BLOQUEO, blo)):
                    if marca in linea:
                        lista.append(linea.split(marca, 1)[1].strip(" :-"))
    return list(dict.fromkeys(dec)), list(dict.fromkeys(blo))


def cmd_stop(payload: dict, _bruto: bytes) -> int:
    e = estado()
    if not de_esta_sesion(e, payload):
        return 0
    c = config()
    if e.get("fase") == "plan":
        return stop_plan(e, c)
    texto = ultimo_texto(payload)

    if e.get("informe"):
        if e.get("informado") or MARCA_INFORMADO in texto:
            e["cerrado"] = True
            guardar(e)
            anotar("cerrado", motivo="informe presentado", informe=e["informe"])
            emitir({"systemMessage": "Express terminado. Informe: " + e["informe"]})
            return 0
        e["informado"] = True  # se insiste una sola vez en presentarlo
        guardar(e)
        return bloquear_stop(f"Presenta ya el informe {e['informe']} y termina con {MARCA_INFORMADO}.")

    fin = None
    if MARCA_FIN in texto:
        doc = documento_tareas(e)
        if doc:
            tareas, _p, _err = leer_documento(doc)
            faltan = [t for t in e.get("seleccion") or [] if tareas.get(t, {}).get("estado") not in TERMINADAS]
            if faltan:
                return bloquear_stop("Modo express: faltan tareas elegidas sin terminar en " + rel(doc) + ": " +
                                     ", ".join(faltan) + ". Hazlas con su flujo o márcalas bloqueadas con motivo. "
                                     "Después, " + MARCA_FIN + ".")
            cerradas = {ev.get("fase") for ev in eventos(e) if ev.get("tipo") == "fase-cerrada"}
            abiertas = [f for f in fases_elegidas(e, tareas) if f not in cerradas]
            if abiertas:
                return bloquear_stop("Modo express: faltan cierres de fase: " + ", ".join(abiertas) + ". Cuestionador, "
                                     "Probador y Documentador, y «python3 tools/express.py fase-cerrada F<n>». "
                                     "Después, " + MARCA_FIN + ".")
        fin = "trabajo terminado"
    else:
        e["vueltas"] = int(e.get("vueltas") or 0) + 1
        guardar(e)
        if c["max_vueltas"] and e["vueltas"] > int(c["max_vueltas"]):
            fin = f"límite de seguridad de {c['max_vueltas']} paradas evitadas"
        else:
            anotar("parada-evitada", vuelta=e["vueltas"])
            return bloquear_stop("Modo express: no pares ni preguntes. Si queda trabajo, sigue con lo siguiente "
                                 f"decidiendo tú ({MARCA_DECISION}). Si de verdad está TODO terminado y cerrado, "
                                 f"escribe {MARCA_FIN}.")

    ruta = generar_informe(e, payload, fin)
    e["informe"] = ruta
    guardar(e)
    return bloquear_stop(f"Informe express en {ruta} ({fin}). Léelo y preséntaselo a Antonio: tareas, qué ha cambiado, "
                         "decisiones tomadas por defecto, bloqueos, decisiones por ratificar y lo que queda para el push. "
                         f"Termina con {MARCA_INFORMADO}.")


def stop_plan(e: dict, c: dict) -> int:
    insistir = int(e.get("plan_insistido") or 0) < 2
    doc = documento_tareas(e)
    if not doc:
        if not e.get("plan_avisado"):
            e["plan_avisado"] = True
            guardar(e)
            return bloquear_stop("Planificación express: si ya tienes las tareas, falta el documento del Faseador en "
                                 "doc/tareas/. Si estás esperando respuestas de Antonio, pregúntale y para.")
        return 0
    try:
        tareas, _p, errores = leer_documento(doc)
    except Exception as ex:  # noqa: BLE001
        tareas, errores = {}, [f"no se pudo leer: {ex}"]
    if errores and insistir:
        e["plan_insistido"] = int(e.get("plan_insistido") or 0) + 1
        guardar(e)
        return bloquear_stop(f"Planificación express: {rel(doc)} no pasa check_tareas.py: " + "; ".join(errores[:8]) +
                             ". Corrígelo antes de dar la planificación por terminada.")
    falta = faltan_plan(e, c)
    if falta and insistir:
        e["plan_insistido"] = int(e.get("plan_insistido") or 0) + 1
        guardar(e)
        return bloquear_stop("Planificación express incompleta: no ha intervenido " + nombres(falta) + ". Pásalo "
                             "(el comité, aunque el umbral no lo pida; el Probador, con el plan de pruebas adversario).")
    e["doc_tareas"] = rel(doc)
    guardar(e)
    if tareas and not errores:
        generar_seleccion(doc, tareas)
        anotar("seleccion", doc=rel(doc), tareas=len(tareas))
        aviso = ("AVISO: la planificación no pasó por " + nombres(falta) + "; «/express hacer» lo rechazará salvo con "
                 "«forzar». ") if falta else ""
        emitir({"systemMessage": aviso + f"Tareas listas en {SELECCION}. Elige con «/express hacer T-01 T-03», "
                                 "«/express hacer todas [menos …]» o marca [x] y escribe «/express hacer»."})
    else:
        emitir({"systemMessage": f"Express: {rel(doc)} tiene errores de check_tareas.py; no se generó la selección."})
    return 0


# ------------------------------------------------------------------------------------------------ informe
def decisiones_pendientes(fases: list[str]) -> list[dict]:
    try:
        sys.path.insert(0, str(HERE))
        import decision_auto  # noqa: PLC0415
        ruta = RAIZ / "doc" / "decisiones-auto.jsonl"
        return [d for f in fases for d in decision_auto.pendientes_de_fase(ruta, f)]
    except Exception:  # noqa: BLE001
        return []


def generar_informe(e: dict, payload: dict, fin: str) -> str:
    c = config()
    evs = eventos(e)
    base = e.get("base") or ""
    marca = dt.datetime.now().strftime("%Y-%m-%d-%H%M")
    destino = RAIZ / "doc" / "revision" / f"informe-express-{marca}.md"

    def propio(ruta: str) -> bool:
        ruta = ruta.strip().strip('"')
        return ruta.startswith(".agentes/") or "informe-express-" in ruta or "__pycache__" in ruta

    commits = git("log", "--oneline", f"{base}..HEAD") if base else ""
    nombres_git = [l for l in (git("diff", "--name-status", base) if base else "").splitlines()
                   if not propio(l.split("\t")[-1])]
    nuevos = [l for l in git("ls-files", "--others", "--exclude-standard").splitlines() if not propio(l)]
    sin_commit = [l for l in git("status", "--porcelain").splitlines() if not propio(l[3:])]
    stat = git("diff", "--stat", base) if base else ""
    upstream = git("rev-parse", "--abbrev-ref", "@{u}")
    dec_t, blo_t = marcas(payload, e)
    cuenta = lambda tipo: [x for x in evs if x.get("tipo") == tipo]  # noqa: E731

    doc = documento_tareas(e)
    tareas = {}
    if doc:
        try:
            tareas, _p, _err = leer_documento(doc)
        except Exception:  # noqa: BLE001
            tareas = {}
    sel = e.get("seleccion") or []
    fases = fases_elegidas(e, tareas)
    cerradas = {ev.get("fase"): ev for ev in cuenta("fase-cerrada")}
    cierres = {ev.get("id"): ev for ev in cuenta("tarea-cierre")}

    L = [f"# Informe del modo express · {marca}", "",
         f"- **Desde:** {e.get('desde')} · **Hasta:** {ahora()} · **Rama:** `{e.get('rama')}` · "
         f"**Base:** `{base[:10] or '(sin commits)'}`",
         f"- **Fin:** {fin}",
         f"- **Documento de tareas:** `{rel(doc) if doc else '—'}`",
         f"- **Paradas evitadas:** {len(cuenta('parada-evitada'))} · **Autorizado sin preguntar:** "
         f"{len(cuenta('auto-autorizado'))} · **Bloqueos:** {len(cuenta('bloqueo-guardian')) + len(cuenta('bloqueo-settings'))}"
         f" · **Preguntas evitadas:** {len(cuenta('pregunta-evitada'))}", ""]

    L += ["## Tareas", "", "| Tarea | Fase | Elegida | Estado en el documento | Pasos comprobados | Título |",
          "|---|---|---|---|---|---|"]
    for t in sorted(tareas, key=lambda x: (tareas[x]["orden"], int(x[2:]))):
        d = tareas[t]
        pasos = " → ".join(NOMBRE.get(k, k) for k in cierres.get(t, {}).get("pasos", []))
        est = d["estado"] + (f": {d['motivo']}" if d.get("motivo") else "")
        L.append(f"| {t} | {d['fase']} | {'sí' if t in sel else '—'} | {est} | {pasos or '—'} | {d['titulo']} |")
    if not tareas:
        L.append("| — | — | — | — | — | sin documento de tareas |")
    L.append("")

    L += ["## Flujo seguido", ""]
    fp = faltan_plan(e, c)
    L.append("- **Planificación:** " + ("completa" if not fp else "le faltó " + nombres(fp)) +
             (" · **se forzó la ejecución**" if e.get("plan_forzado") else ""))
    reut = next((ev.get("reutilizado") for ev in evs if ev.get("tipo") == "inicio"), None) or {}
    if reut:
        L.append("- **Reutilizado de antes (no se repitió):** " + "; ".join(
            f"{NOMBRE.get(k, k)}: {', '.join(v[:2])}" for k, v in reut.items()))
    con_rojo = [t for t in sel if tdd_registrado(doc, t).get("rojo")]
    if con_rojo:
        L.append("- **Tareas con rojo registrado por tdd.py** (cuenta como paso del Probador): " + ", ".join(con_rojo))
    for f in fases:
        ev = cerradas.get(f)
        L.append(f"- **Cierre de {f} (express):** " + (nombres(ev.get("pasos", [])) if ev else "**no se cerró**"))
    rech = cuenta("cierre-rechazado")
    if rech:
        L.append(f"- **Cierres rechazados por el arnés:** {len(rech)}")
        L += [f"  - {x.get('que')}: {x.get('motivo', '')[:200]}" for x in rech[:25]]
    L.append("")

    pend = decisiones_pendientes(fases)
    L += ["## Para ti: decisiones, fases y push", ""]
    if pend:
        L.append("**Decisiones automáticas sin ratificar** (`python3 tools/decision_auto.py resumen --fase F<n>`):")
        L += [f"- {d.get('id')} · {d.get('fase')} · {d.get('categoria', '')}: {d.get('decision', '')}" for d in pend]
        L.append("")
    abiertas_doc = []
    try:
        sec = _check_tareas().secciones(doc.read_text(encoding="utf-8-sig")) if doc else {}
        filas = _check_tareas().tabla(sec.get("fases", []))
        abiertas_doc = [r["Fase"] for r in filas if r.get("Fase") in fases and r.get("Estado", "").strip().lower() != "cerrada"]
    except Exception:  # noqa: BLE001
        pass
    if abiertas_doc:
        L.append("- Fases que siguen abiertas en el documento (cerrarlas es tuyo si hay UAT o decisiones): " +
                 ", ".join(abiertas_doc))
    if sin_commit:
        L += ["- Queda sin commitear:", "", "```", *sin_commit, "```"]
    if cuenta("push-bloqueado"):
        L.append(f"- Intentos de push bloqueados: {len(cuenta('push-bloqueado'))}.")
    L.append(f"- Commits por subir a `{upstream}`: {git('rev-list', '--count', '@{u}..HEAD')}" if upstream
             else f"- La rama `{e.get('rama')}` no tiene remoto de seguimiento.")
    L += ["- Cuando lo revises: `git push`", ""]

    etiqueta = {"A": "nuevo", "M": "modificado", "D": "borrado", "R": "renombrado", "C": "copiado"}
    L += ["## Archivos cambiados", ""]
    filas = [f"| {etiqueta.get(l.split(chr(9))[0][:1], l.split(chr(9))[0])} | `{l.split(chr(9))[-1]}` |"
             for l in nombres_git if "\t" in l] + [f"| nuevo (sin seguimiento) | `{f}` |" for f in nuevos]
    L += (["| Cambio | Archivo |", "|---|---|", *filas] + (["", "```", stat, "```"] if stat else []) if filas else ["Ninguno."]) + [""]
    if e.get("sucio_al_empezar"):
        L += ["> **Aviso:** al empezar ya había cambios sin commitear; también salen arriba:", ""]
        L += [f"> `{x}`" for x in e["sucio_al_empezar"]] + [""]
    L += ["## Commits", ""] + ([f"- {x}" for x in commits.splitlines()] or ["Ninguno."]) + [""]

    L += ["## Decisiones tomadas por defecto (revísalas)", ""]
    L += [f"- {d}" for d in dec_t]
    L += [f"- Pregunta evitada: «{q}»" for p in cuenta("pregunta-evitada") for q in p.get("preguntas", [])]
    if not dec_t and not cuenta("pregunta-evitada"):
        L.append("Ninguna.")
    L.append("")
    L += ["## Bloqueos", ""]
    for b in cuenta("bloqueo-guardian") + cuenta("bloqueo-settings"):
        L.append(f"- {b.get('herramienta')}: `{str(b.get('objeto'))[:120]}` · {b.get('regla') or b.get('motivo', '')[:200]}")
    L += [f"- (anotado por el agente) {b}" for b in blo_t]
    if not (cuenta("bloqueo-guardian") or cuenta("bloqueo-settings") or blo_t):
        L.append("Ninguno.")
    L.append("")
    auto = cuenta("auto-autorizado")
    if auto:
        L += ["## Autorizado sin preguntar", ""] + [f"- {a.get('herramienta')}: `{str(a.get('objeto'))[:120]}`"
                                                    for a in auto[:60]]
        if len(auto) > 60:
            L.append(f"- … y {len(auto) - 60} más (`.agentes/express/eventos.jsonl`)")
        L.append("")

    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text("\n".join(L), encoding="utf-8")
    anotar("informe", ruta=rel(destino))
    return rel(destino)


def cmd_informe(_payload: dict, _bruto: bytes) -> int:
    e = estado()
    if not e.get("id"):
        print("No hay ninguna sesión express registrada.")
        return 1
    print(generar_informe(e, {}, "generado a mano"))
    return 0


def cmd_estado(_payload: dict, _bruto: bytes) -> int:
    e = estado()
    if not e.get("id"):
        print("Sin express.")
        return 0
    c = config()
    print(f"Express {e['id']} · fase {e.get('fase')} · {'cerrado' if e.get('cerrado') else 'abierto'} · desde {e.get('desde')}")
    fp = faltan_plan(e, c)
    print("Planificación: " + ("completa" if not fp else "faltan " + nombres(fp)))
    if e.get("seleccion"):
        print("Elegidas: " + ", ".join(e["seleccion"]))
    return 0


def main() -> int:
    utf8()
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0
    evento = sys.argv[1]
    if evento == "fase-cerrada":  # el hook PreToolUse ya lo validó y anotó; aquí solo se confirma
        print(f"express: fase {' '.join(sys.argv[2:])} cerrada en express.")
        return 0
    manual = evento in ("informe", "estado")
    bruto = b"" if manual else sys.stdin.buffer.read()
    try:
        payload = json.loads(bruto.decode("utf-8-sig") or "{}") if bruto else {}
    except ValueError:
        payload = {}
    fn = {"pre": cmd_pre, "post": cmd_post, "permiso": cmd_permiso, "prompt": cmd_prompt, "stop": cmd_stop,
          "informe": cmd_informe, "estado": cmd_estado}.get(evento)
    if not fn:
        print(f"express: evento desconocido «{evento}»", file=sys.stderr)
        return 2
    try:
        return fn(payload if isinstance(payload, dict) else {}, bruto)
    except Exception as ex:  # noqa: BLE001 - falla cerrado en pre; en el resto, no estorba
        print(f"[express {VERSION}] error interno en «{evento}»: {type(ex).__name__}: {ex}", file=sys.stderr)
        return 2 if evento == "pre" else 0


if __name__ == "__main__":
    sys.exit(main())
