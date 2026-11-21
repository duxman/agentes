#!/usr/bin/env python3
"""Guardián del arnés de agentes.

Se ejecuta como hook PreToolUse en Claude Code y en VS Code, antes de cada herramienta:

    python3 tools/guardia.py <rol>        # <rol> = orquestador, faseador, …, o «comun»

El <rol> de la orden es el del hilo principal. Si la carga del hook trae el agente que llama
(«agent_type») y es un rol de la política, se juzga con ese rol: el hook global también se dispara
dentro de los subagentes.

Lee la llamada (JSON por stdin), aplica .agentes/politica.json y decide:
  · bloquear → salida 2 con el motivo por stderr (el agente lo ve; no se ejecuta),
  · preguntar → JSON con permissionDecision «ask» (el usuario autoriza o no),
  · nada que objetar → salida 0 sin salida: siguen mandando los permisos normales.

Falla cerrado: un error del propio guardián bloquea la llamada. Cada decisión se registra en
.agentes/registro/guardia.jsonl (sin contenidos de archivos ni secretos).
"""
from __future__ import annotations

import datetime as dt
import fnmatch
import json
import os
import re
import sys
import difflib
import tempfile
import unicodedata
from pathlib import Path, PurePosixPath

import contratos  # tools/contratos.py: ENCARGO y ENTREGA en JSON

RAIZ = Path(__file__).resolve().parents[1]
POLITICA = RAIZ / ".agentes" / "politica.json"
AUTORIZADOS = RAIZ / ".agentes" / "autorizados.json"
REGISTRO = Path(os.environ.get("GUARDIA_REGISTRO") or RAIZ / ".agentes" / "registro" / "guardia.jsonl")
CONVERSACIONES = Path(os.environ.get("GUARDIA_CONVERSACIONES") or RAIZ / ".agentes" / "registro" / "conversaciones.jsonl")

# Nombres conocidos de herramientas (Claude Code, VS Code Local y Copilot), normalizados.
CLASES = {
    "lectura": {"read", "grep", "glob", "ls", "view", "readfile", "listdir", "filesearch", "grepsearch",
                "semanticsearch", "search", "codebase", "geterrors", "problems", "findtestfiles", "notebookread",
                "readnotebookcelloutput", "testfailure", "usages", "changes", "githubrepo",
                "findfiles", "findtextinfiles", "searchcodebase", "listdirectory", "getchangedfiles",
                "searchworkspacesymbols", "listcodeusages", "getnotebooksummary", "gettaskoutput",
                "getterminaloutput", "rg", "readfiles"},
    "escritura": {"write", "edit", "multiedit", "notebookedit", "createfile", "create", "editfile", "editfiles",
                  "replacestringinfile", "multireplacestringinfile", "insertedit", "insertedittofile",
                  "insertedittointofile", "applypatch", "strreplace", "createdirectory", "editnotebookfile",
                  "newjupyternotebook", "deletefile", "renamefile", "movefile", "replacestring",
                  "multireplacestring", "editnotebook", "strreplaceeditor"},
    "ejecucion": {"bash", "powershell", "runinterminal", "terminal", "shell", "execute", "runcommands",
                  "runtask", "createandruntask", "runtests", "monitor", "runvscodecommand", "runnotebookcell"},
    "web": {"webfetch", "websearch", "fetch", "fetchwebpage", "web", "opensimplebrowser"},  # web_fetch → webfetch
    "agente": {"agent", "task", "runsubagent", "subagent"},
    "neutra": {"todowrite", "managetodolist", "todo", "todos", "toolsearch", "skill", "think",
               "askuserquestion", "exitplanmode", "taskstop", "sendmessage", "listagents", "askuser",
               "updatetodo", "subagenthandback"},
}
CAMPOS_RUTA = ("file_path", "filePath", "path", "notebook_path", "filename", "target_file", "targetFile",
               "uri", "new_path", "newPath", "old_path", "oldPath", "dirPath", "directory")
CAMPOS_RUTAS = ("paths", "files", "filePaths", "includePattern")
CAMPOS_ORDEN = ("command", "commandLine", "cmd", "script")
CAMPOS_CONTENIDO = ("content", "file_text", "new_string", "new_str", "newString", "text", "code", "patch", "input",
                    "newCode")
CAMPOS_AGENTE = ("subagent_type", "agentName", "agent_type", "agent")  # por prioridad; «name» no es el tipo
# Agente que hace la llamada, según el propio harness (primer nivel de la carga del hook, no tool_input).
CAMPOS_ROL_REAL = ("agent_type", "agentType", "subagent_type", "subagentType")
CAMPOS_ENCARGO = ("prompt", "description", "task", "message", "input", "query")
ENCADENA = re.compile(r"(;|&&|\|\||\||`|\$\(|\n|>|<)")
SECRETOS_TEXTO = [
    r"AKIA[0-9A-Z]{16}", r"-----BEGIN (RSA |EC |OPENSSH |DSA |ENCRYPTED )?PRIVATE KEY-----",
    r"\bghp_[A-Za-z0-9]{36}\b", r"\bgithub_pat_[A-Za-z0-9_]{40,}", r"\bsk-ant-[A-Za-z0-9_\-]{20,}",
    r"\bsk-[A-Za-z0-9]{32,}\b", r"\bxox[baprs]-[A-Za-z0-9\-]{10,}", r"\bAIza[0-9A-Za-z\-_]{35}\b",
    r"(?i)\b(password|passwd|pwd|secret|api[_-]?key|token)\s*[:=]\s*[\"'][^\"'\s]{8,}[\"']",
]


class Bloqueo(Exception):
    pass


def normal(nombre: str) -> str:
    nombre = nombre.split("/")[-1]
    for pref in ("mcp__", "vscode_", "copilot_"):
        if nombre.lower().startswith(pref) and pref != "mcp__":
            nombre = nombre[len(pref):]
    return re.sub(r"[^a-z0-9]", "", nombre.lower())


def slug(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower().strip()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def cargar(ruta: Path, defecto=None):
    try:
        return json.loads(ruta.read_text(encoding="utf-8"))
    except FileNotFoundError:
        if defecto is not None:
            return defecto
        raise Bloqueo(f"arnés: falta {ruta.relative_to(RAIZ)}; sin política no se permite nada")
    except ValueError as e:
        raise Bloqueo(f"arnés: {ruta.relative_to(RAIZ)} no es JSON válido ({e}); se bloquea por seguridad")


def coincide(rel: str, patrones) -> bool:
    for p in patrones:
        if fnmatch.fnmatchcase(rel, p):
            return True
        if p.endswith("/**") and (rel == p[:-3] or rel.startswith(p[:-2])):
            return True
        if p.startswith("**/") and (fnmatch.fnmatchcase(rel, p[3:]) or fnmatch.fnmatchcase(PurePosixPath(rel).name, p[3:])):
            return True
    return False


BASE = RAIZ  # directorio de trabajo de la llamada; se fija en decidir()
EXTRA: dict = {}  # datos de la llamada horizontal que van al registro (canal, referencia, ronda)


def relativa(ruta: str, base: Path | None = None) -> str:
    """Ruta relativa al repositorio con «/», o error si sale de él."""
    if ruta.startswith("file://"):
        ruta = ruta[7:]
    p = Path(ruta).expanduser()
    if not p.is_absolute():
        p = (base or BASE) / p
    try:
        absoluta = Path(os.path.realpath(p))
        return absoluta.relative_to(RAIZ).as_posix()
    except ValueError:
        raise Bloqueo(f"«{ruta}» está fuera del repositorio; el arnés no permite salir de él")


def recoger(valor, claves, salida: list) -> None:
    """Busca recursivamente en tool_input los valores de las claves dadas."""
    if isinstance(valor, dict):
        for k, v in valor.items():
            if k in claves:
                if isinstance(v, str):
                    salida.append(v)
                elif isinstance(v, list):
                    salida.extend(x for x in v if isinstance(x, str))
                    for x in v:
                        if isinstance(x, dict):
                            recoger(x, claves, salida)
                elif isinstance(v, dict):
                    recoger(v, claves, salida)
            else:
                recoger(v, claves, salida)
    elif isinstance(valor, list):
        for x in valor:
            recoger(x, claves, salida)


def rutas_de(entrada: dict) -> list[str]:
    rutas: list[str] = []
    recoger(entrada, set(CAMPOS_RUTA) | set(CAMPOS_RUTAS), rutas)
    for texto in [entrada.get(k) for k in ("patch", "input") if isinstance(entrada.get(k), str)]:
        rutas += re.findall(r"^\*\*\* (?:Add|Update|Delete) File: (.+)$", texto, re.M)
        rutas += re.findall(r"^\*\*\* Move to: (.+)$", texto, re.M)
    return [r.strip() for r in rutas if r and r.strip()]


def clase_de(nombre: str, politica: dict) -> str:
    if nombre.startswith("mcp__"):
        return "mcp"
    n = normal(nombre)
    extra = politica.get("herramientas_extra", {})
    for clase, nombres in CLASES.items():
        if n in nombres or n in {normal(x) for x in extra.get(clase, [])}:
            return clase
    return "desconocida"


def lectura_fuera_permitida(ruta: str, politica: dict) -> bool:
    """Lectura (nunca escritura) de una carpeta de fuera del repositorio que el proyecto permite: caché de la
    herramienta, paquetes de PlatformIO, ~/.m2… (política «lectura_fuera»). Los secretos siguen bloqueados por nombre."""
    if not os.path.isabs(os.path.expanduser(ruta)):
        return False
    real = os.path.normcase(os.path.realpath(os.path.expanduser(ruta)))
    for d in politica.get("lectura_fuera", []):
        if not isinstance(d, str) or d.startswith("_"):
            continue
        base = os.path.expandvars(os.path.expanduser(d.replace("%LOCALAPPDATA%", os.environ.get("LOCALAPPDATA", "%LOCALAPPDATA%"))))
        if "%" in base or "$" in base:
            continue
        base = os.path.normcase(os.path.realpath(base))
        if real == base or real.startswith(base.rstrip("\\/") + os.sep):
            return not coincide(PurePosixPath(real.replace("\\", "/")).name, politica["secretos"])
    return False


def comprobar_lectura(rol: str, entrada: dict, politica: dict) -> None:
    for r in rutas_de(entrada):
        if lectura_fuera_permitida(r, politica):
            continue
        if any(c in r for c in "*?[") and not os.path.isabs(r):
            if coincide(r.lstrip("./"), politica["secretos"]) or re.search(r"\.env\b|\.pem\b|id_rsa|secret", r):
                raise Bloqueo(f"patrón de búsqueda sobre archivos de secretos («{r}»)")
            continue
        rel = relativa(r)
        if coincide(rel, politica["secretos"]):
            raise Bloqueo(f"«{rel}» es un archivo de secretos: ningún agente lo lee. Pide al usuario lo que necesites")
    for k in ("pattern", "query", "glob"):
        v = entrada.get(k)
        if isinstance(v, str) and re.search(r"(^|/)\.env\b|\.pem\b|id_rsa|\bprivate key\b", v, re.I):
            raise Bloqueo(f"búsqueda dirigida a secretos («{v}»)")


def comprobar_escritura(rol: str, entrada: dict, politica: dict, nombre: str = "") -> list[str]:
    rutas = rutas_de(entrada)
    if not rutas:
        raise Bloqueo("escritura sin ruta reconocible; el arnés no puede comprobarla y la bloquea")
    permitidas = [p.replace("{memoria}", politica.get("memoria_decisiones", "doc/decisiones-arquitectura.md"))
                  for p in politica["roles"][rol]["escribe"]]
    relativas = []
    for r in rutas:
        rel = relativa(r)
        relativas.append(rel)
        if coincide(rel, politica["protegidos"]):
            raise Bloqueo(f"«{rel}» está protegido: la configuración del arnés y de los agentes solo la cambia el usuario")
        if coincide(rel, politica["secretos"]):
            raise Bloqueo(f"«{rel}» es un archivo de secretos: ningún agente lo escribe")
        if not coincide(rel, permitidas):
            raise Bloqueo(f"el rol «{rol}» no puede escribir en «{rel}». Puede escribir en: "
                          + (", ".join(permitidas) or "ningún sitio"))
        if coincide(rel, politica["roles"][rol].get("no_escribe", [])):
            raise Bloqueo(f"«{rel}» es de otro rol: las pruebas las escribe el Probador funcional y el programador no las "
                          "toca. Si una prueba te parece incorrecta, usa el canal «prueba»")
        for patron, modos in politica.get("edicion_por_campos", {}).items():
            if patron.startswith("_") or not isinstance(modos, dict):
                continue
            if coincide(rel, [patron]) and rol in modos:
                comprobar_campos(rol, modos[rol], rel, nombre, entrada)
    contenido: list[str] = []
    recoger(entrada, set(CAMPOS_CONTENIDO), contenido)
    for texto in contenido:
        for patron in SECRETOS_TEXTO:
            if re.search(patron, texto):
                raise Bloqueo("el contenido parece incluir un secreto (clave, token o contraseña). "
                              "Usa una variable de entorno y no lo escribas en el repositorio")
    return relativas


EXENTOS_TAREA = ["CHANGELOG.md", "README.md", "RELEASE_NOTES.md", "doc/**", "{memoria}"]
PROGRAMADORES = {"programador-java", "programador-python", "programador-arduino", "programador-oracle", "programador-frontend", "programador-power-automate"}


def archivos_de_tarea(rol: str) -> tuple[list[str], list[str]] | None:
    """Archivos que la ficha de la tarea EN CURSO de este rol permite tocar y los que dice «no tocar».
    None si no hay tarea en curso o su ficha no lista archivos (entonces no se comprueba)."""
    permitidos: list[str] = []
    prohibidos: list[str] = []
    hay = False
    for doc in sorted((BASE / "doc" / "tareas").glob("*.md")):
        try:
            lineas = doc.read_text(encoding="utf-8-sig").splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        en_curso, cab, en_tablero = [], [], False
        for l in lineas:
            if l.startswith("## "):
                en_tablero = l[3:].strip().lower() == "tablero"
                cab = []
                continue
            if en_tablero and l.lstrip().startswith("|"):
                c = _tabla_celdas(l)
                if not cab:
                    cab = [x.lower() for x in c]
                elif "rol" in cab and "estado" in cab and len(c) == len(cab) and re.match(r"T-\d+", c[0].strip("` ")) \
                        and c[cab.index("rol")].strip("` ") == rol and c[cab.index("estado")].partition(":")[0].strip("` ").lower() == "en curso":
                    en_curso.append(c[0].strip("` "))
        for tid in en_curso:
            ini = next((i for i, l in enumerate(lineas) if re.match(rf"###\s+{re.escape(tid)}\b", l)), None)
            if ini is None:
                continue
            for l in lineas[ini + 1:]:
                if l.startswith("#"):
                    break
                if l.lstrip().startswith("- **Archivos:**"):
                    for segmento in l.split(":**", 1)[1].split("·"):
                        rutas = re.findall(r"`([^`]+)`", segmento)
                        (prohibidos if segmento.strip().lower().startswith("no tocar") else permitidos).extend(rutas)
                        hay = hay or bool(rutas)
    return (permitidos, prohibidos) if hay else None


def _de_ficha(rel: str, patrones: list[str]) -> bool:
    return any(rel == p.rstrip("/") or rel.startswith(p.rstrip("/") + "/") or coincide(rel, [p]) for p in patrones)


def fuera_de_tarea(rol: str, relativas: list[str], politica: dict) -> list[str]:
    """Rutas que el programador escribe y que no figuran en la ficha de su tarea en curso."""
    if rol not in PROGRAMADORES or (politica.get("tareas") or {}).get("archivos_fuera", "preguntar") == "desactivado":
        return []
    datos = archivos_de_tarea(rol)
    if datos is None:
        return []
    permitidos, prohibidos = datos
    exentos = [p.replace("{memoria}", politica.get("memoria_decisiones", "doc/decisiones-arquitectura.md")) for p in EXENTOS_TAREA]
    return [r for r in relativas if not coincide(r, exentos) and (_de_ficha(r, prohibidos) or not _de_ficha(r, permitidos))]


def _tabla_celdas(linea: str) -> list[str]:
    return [c.strip() for c in linea.strip().strip("|").split("|")]


def zonas_tareas(lineas: list[str]) -> list[tuple]:
    """Para cada línea de un documento de tareas: (zona, tarea). Zonas: estado-tarea, check, ejecucion,
    estado-fase, bitacora, estado-doc, fijo."""
    zonas, seccion, tarea, campo, cab = [], "", None, None, []
    for linea in lineas:
        if linea.startswith("## "):
            seccion, tarea, campo, cab = linea[3:].strip().lower(), None, None, []
            zonas.append(("fijo", None))
            continue
        if seccion == "" and linea.startswith("- **Estado del documento:**"):
            zonas.append(("estado-doc", None))
            continue
        if seccion == "tablero" and linea.strip().startswith("|"):
            celdas = _tabla_celdas(linea)
            if not cab:
                cab = celdas
            m = re.fullmatch(r"T-\d+", celdas[0]) if celdas else None
            zonas.append(("estado-tarea", celdas[0]) if m else ("fijo", None))
            continue
        if seccion == "fases" and linea.strip().startswith("|"):
            celdas = _tabla_celdas(linea)
            m = re.fullmatch(r"F\d+", celdas[0]) if celdas else None
            zonas.append(("estado-fase", celdas[0]) if m else ("fijo", None))
            continue
        if seccion == "bitácora":
            zonas.append(("bitacora", None))
            continue
        if seccion == "fichas":
            m = re.match(r"^###\s+(T-\d+)", linea)
            if m:
                tarea, campo = m.group(1), None
                zonas.append(("fijo", tarea))
                continue
            c = re.match(r"^- \*\*(.+?):\*\*", linea)
            if c:
                campo = c.group(1)
                zonas.append(("ejecucion", tarea) if campo == "Ejecución" else ("fijo", tarea))
                continue
            if campo == "Hecho cuando" and re.match(r"^\s+- \[( |x|X)\]", linea):
                zonas.append(("check", tarea))
                continue
            zonas.append(("ejecucion", tarea) if campo == "Ejecución" and linea.strip() else ("fijo", tarea))
            continue
        zonas.append(("fijo", None))
    return zonas


def _solo_cambia_columna(viejo: str, nuevo: str, columna: int) -> bool:
    a, b = _tabla_celdas(viejo), _tabla_celdas(nuevo)
    return len(a) == len(b) and all(x == y for i, (x, y) in enumerate(zip(a, b)) if i != columna)


def contenido_resultante(nombre: str, entrada: dict, ruta: Path) -> str:
    """Aplica la edición sobre el contenido actual, como lo haría la herramienta."""
    n = normal(nombre)
    if n in {"write", "createfile", "create"}:
        for k in ("content", "file_text", "text"):
            if isinstance(entrada.get(k), str):
                return entrada[k]
        raise Bloqueo("escritura sin contenido reconocible")
    try:
        actual = ruta.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        raise Bloqueo(f"no puedo leer {ruta.name} para comprobar qué campos cambia la edición")
    ediciones = []
    if n in {"edit", "strreplace", "replacestringinfile"}:
        ediciones = [entrada]
    elif n in {"multiedit"}:
        ediciones = entrada.get("edits") or []
    elif n in {"multireplacestringinfile"}:
        ediciones = [e for e in entrada.get("replacements") or [] if isinstance(e, dict)
                     and Path(str(e.get("filePath", ""))).name == ruta.name]
    else:
        raise Bloqueo("en este documento solo se admiten ediciones simples (sustituir un texto) para poder "
                      "comprobar qué campos cambian")
    for e in ediciones:
        viejo = e.get("old_string", e.get("oldString", e.get("old_str")))
        nuevo = e.get("new_string", e.get("newString", e.get("new_str")))
        if not isinstance(viejo, str) or not isinstance(nuevo, str) or viejo not in actual:
            raise Bloqueo("no puedo comprobar la edición: el texto a sustituir no está en el documento")
        actual = actual.replace(viejo, nuevo) if e.get("replace_all") else actual.replace(viejo, nuevo, 1)
    return actual


def comprobar_campos(rol: str, modo: str, rel: str, nombre: str, entrada: dict) -> None:
    """Control por campo en documentos compartidos (doc/tareas/): cada rol solo cambia lo suyo."""
    ruta = RAIZ / rel
    if not ruta.exists():
        raise Bloqueo(f"el rol «{rol}» no crea documentos de tareas: los crea el Faseador")
    antes = ruta.read_text(encoding="utf-8", errors="replace").splitlines()
    despues = contenido_resultante(nombre, entrada, ruta).splitlines()
    zonas = zonas_tareas(antes)
    cab_tablero = next((_tabla_celdas(l) for l, z in zip(antes, zonas) if z[0] == "estado-tarea"), None)
    tareas_tocadas: set[str] = set()
    sm = difflib.SequenceMatcher(a=antes, b=despues, autojunk=False)

    def zona(i: int):
        return zonas[i] if 0 <= i < len(zonas) else ("fijo", None)

    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            continue
        viejas, nuevas = antes[i1:i2], despues[j1:j2]
        if modo == "tarea":
            if op == "replace" and len(viejas) == len(nuevas):
                for k, (v, nv) in enumerate(zip(viejas, nuevas)):
                    z, t = zona(i1 + k)
                    if z == "estado-tarea":
                        col = len(_tabla_celdas(v)) - 1
                        if not _solo_cambia_columna(v, nv, col):
                            raise Bloqueo(f"{t}: en el tablero solo puedes cambiar la columna «Estado» de tu tarea")
                    elif z == "check":
                        if re.sub(r"\[( |x|X)\]", "[]", v) != re.sub(r"\[( |x|X)\]", "[]", nv):
                            raise Bloqueo(f"{t}: en «Hecho cuando» solo puedes marcar o desmarcar criterios, no cambiarlos")
                    elif z == "ejecucion":
                        if v.startswith("- **Ejecución:**") != nv.startswith("- **Ejecución:**") or \
                                (not v.startswith("- **") and re.match(r"^(#|\||- \*\*)", nv)):
                            raise Bloqueo(f"{t}: dentro de «Ejecución» no se añaden campos, títulos ni tablas")
                    else:
                        raise Bloqueo(f"solo puedes cambiar el estado, los criterios marcados y la «Ejecución» de tu "
                                      f"tarea; la línea «{v.strip()[:60]}» pertenece a otra parte del documento")
                    tareas_tocadas.add(t)
            else:
                # inserciones o borrados: solo dentro del campo «Ejecución» de una tarea
                ancla = zona(i1 - 1) if i1 == i2 else zona(i1)
                cab = "- **Ejecución:**"
                mismas_cabeceras = sum(l.startswith(cab) for l in viejas) == sum(l.startswith(cab) for l in nuevas)
                if ancla[0] != "ejecucion" or any(zona(i)[0] != "ejecucion" for i in range(i1, i2)) or \
                        not mismas_cabeceras or any(re.match(r"^(#|\||- \*\*)", l) and not l.startswith(cab) for l in nuevas):
                    raise Bloqueo("solo puedes añadir o quitar líneas dentro del campo «Ejecución» de tu tarea")
                tareas_tocadas.add(ancla[1])
        elif modo == "fases-bitacora":
            if op == "replace" and len(viejas) == len(nuevas):
                for k, (v, nv) in enumerate(zip(viejas, nuevas)):
                    z, f = zona(i1 + k)
                    if z == "estado-fase":
                        if not _solo_cambia_columna(v, nv, len(_tabla_celdas(v)) - 1):
                            raise Bloqueo(f"{f}: en la tabla de fases solo cambias la columna «Estado»")
                    elif z == "estado-doc":
                        pass
                    else:
                        raise Bloqueo("solo cambias los estados de las fases, el estado del documento y la bitácora; "
                                      "la bitácora solo crece: no se reescriben entradas anteriores")
            elif op == "insert":
                ancla = zona(i1 - 1)
                if ancla[0] != "bitacora" and not (i1 < len(zonas) and zona(i1)[0] == "bitacora"):
                    raise Bloqueo("solo añades líneas en la bitácora")
            else:
                raise Bloqueo("la bitácora solo crece: no se borran ni se reescriben entradas")
    if modo == "tarea" and len(tareas_tocadas - {None}) > 1:
        raise Bloqueo(f"una edición solo puede tocar una tarea, y esta toca {', '.join(sorted(tareas_tocadas - {None}))}")


# --- órdenes de solo lectura y órdenes encadenadas -------------------------------------------------
# Una orden encadenada (&&, ;, |, redirecciones) se autoriza sola únicamente si se puede trocear sin
# ambigüedad y CADA trozo es una orden autorizada o una orden de solo lectura cuyas rutas quedan dentro
# del repositorio o del directorio temporal. Todo lo demás (variables, $(…), bucles, <, &) se pregunta.
LECTURA_DEFECTO = ["cd", "pwd", "echo", "true", "ls", "cat", "head", "tail", "wc", "du", "stat", "file", "diff", "cmp",
                   "sha256sum", "md5sum", "grep", "find", "sort", "uniq", "cut", "tr", "sed", "git"]
GIT_LECTURA = {"status", "log", "diff", "show", "ls-files", "rev-parse"}
FIND_PROHIBIDO = {"-exec", "-execdir", "-ok", "-okdir", "-delete", "-fprint", "-fprint0", "-fprintf", "-fls"}
NULOS = {"/dev/null", "nul", "NUL"}


def ruta_shell(ruta: str, windows: bool | None = None) -> str:
    """En Windows, Git Bash escribe C:\\x como /c/x: se devuelve en la forma que entiende Python."""
    windows = (os.name == "nt") if windows is None else windows
    if windows and re.match(r"^/[A-Za-z](/|$)", ruta):
        return ruta[1] + ":" + (ruta[2:] or "/")
    return ruta


def _dentro(ruta: str, carpeta) -> bool:
    a = os.path.normcase(os.path.realpath(ruta))
    b = os.path.normcase(os.path.realpath(str(carpeta)))
    return a == b or a.startswith(b.rstrip("\\/") + os.sep)


def _temporales() -> list[str]:
    t = [tempfile.gettempdir()]
    if os.environ.get("LOCALAPPDATA"):
        t.append(os.path.join(os.environ["LOCALAPPDATA"], "Temp"))
    return t


def ruta_legible(ruta: str, base: Path, temporal: bool = True, repo: bool = True) -> bool:
    """La ruta (de una orden) queda dentro del repositorio o del directorio temporal, sin trucos."""
    if not ruta or any(c in ruta for c in "$~`") or ".." in re.split(r"[\\/]", ruta):
        return False
    p = Path(ruta_shell(ruta))
    if not p.is_absolute():
        p = base / p
    try:
        en_repo = _dentro(str(p), RAIZ)
        if en_repo:
            return repo  # aunque el repositorio esté bajo el directorio temporal, manda el repositorio
        return temporal and any(_dentro(str(p), t) for t in _temporales())
    except (OSError, ValueError):
        return False


def trocear(orden: str):
    """Trocea una orden de shell en [(argumentos, destinos de redirección)] o None si no se puede asegurar.

    Separa por &&, ||, ; y |. No admite $(…), comillas invertidas, <, &, paréntesis, saltos de línea ni
    asignaciones de variables: ante cualquiera de ellos devuelve None y la orden se pregunta.
    """
    trozos, args, redirs = [], [], []
    buf, hay, comilla, espera_redir, i, n = "", False, "", False, 0, len(orden)

    def soltar():
        nonlocal buf, hay, espera_redir
        if hay:
            (redirs if espera_redir else args).append(buf)
            espera_redir = False
        buf, hay = "", False

    def cerrar() -> bool:
        nonlocal args, redirs
        soltar()
        if espera_redir or not args:
            return False
        trozos.append((args, redirs))
        args, redirs = [], []
        return True

    while i < n:
        c = orden[i]
        if comilla == "'":
            if c == "'":
                comilla = ""
            else:
                buf += c
        elif comilla == '"':
            if c == '"':
                comilla = ""
            elif c == "`" or orden.startswith("$(", i):
                return None
            elif c == "\\" and i + 1 < n and orden[i + 1] in '"\\$`':
                buf += orden[i + 1]
                i += 1
            else:
                buf += c
        elif c in "'\"":
            comilla, hay = c, True
        elif c == "\\" and i + 1 < n and orden[i + 1] != "\n":
            buf += orden[i + 1]
            hay = True
            i += 1
        elif c in " \t":
            soltar()
        elif c in "`\n\r<()" or orden.startswith("$(", i):
            return None
        elif c == ";" or orden.startswith("&&", i) or c == "|":
            if not cerrar():
                return None
            if orden.startswith("&&", i) or orden.startswith("||", i):
                i += 1
        elif c == "&":
            return None
        elif c == ">":
            if hay and buf in {"1", "2"}:
                buf, hay = "", False  # descriptor: 2> o 1>
            soltar()
            if espera_redir:
                return None
            if i + 1 < n and orden[i + 1] == ">":
                i += 1
            if i + 1 < n and orden[i + 1] == "&":  # 2>&1
                if i + 2 < n and orden[i + 2] in "12" and (i + 3 == n or orden[i + 3] in " \t;|&"):
                    i += 2
                else:
                    return None
            else:
                espera_redir = True
        else:
            buf += c
            hay = True
        i += 1
    if comilla:
        return None
    if (args or hay or espera_redir) and not cerrar():
        return None
    for a, _ in trozos:
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", a[0]):
            return None  # asignación de variable: las rutas ya no se pueden comprobar
    return trozos or None


def es_lectura(args: list[str], base: Path, permitidas: set) -> bool:
    """El trozo es una orden de solo lectura y todo lo que nombra queda dentro del repositorio o del temporal."""
    nombre, resto = args[0], args[1:]
    if nombre not in permitidas:
        return False
    if any("$" in x.replace("$?", "") or "`" in x for x in args):
        return False  # variables: podrían volcar el entorno o cambiar la ruta
    if nombre == "cd":
        return len(resto) == 1 and ruta_legible(resto[0], base, temporal=False)
    if nombre in {"echo", "true", "pwd"}:
        return True
    if nombre == "git":
        if not resto or resto[0] not in GIT_LECTURA or any(a.startswith(("--output", "-o", "--ext-diff", "-c")) for a in resto[1:]):
            return False
        resto = [a for a in resto[1:] if a != "--"]
    if nombre == "find" and any(a in FIND_PROHIBIDO for a in resto):
        return False
    if nombre == "sort" and any(a == "-o" or a.startswith(("-o", "--output")) for a in resto):
        return False
    if nombre == "sed":
        if len(resto) < 2 or resto[0] != "-n" or not re.fullmatch(r"\d+(,\d+)?p", resto[1]):
            return False
        resto = resto[2:]
    if nombre == "tr":
        return True  # solo conjuntos de caracteres: no nombra archivos
    if nombre == "uniq":  # su segundo argumento sería un archivo de salida
        return all(a.startswith("-") and "/" not in a and "\\" not in a for a in resto)
    for a in resto:
        if a.startswith("-") and not re.fullmatch(r"-\d+", a):
            valor = a.split("=", 1)[1] if "=" in a else ""
            if valor and not ruta_legible(valor, base):
                return False
            if not valor and ("/" in a or "\\" in a):
                return False
            continue
        if nombre in {"grep", "find"} and not any(c in a for c in "/\\") and not os.path.isabs(ruta_shell(a)):
            if any(c in a for c in "$`"):
                return False
            continue  # patrón o nombre suelto: se queda en el directorio de trabajo
        if not ruta_legible(a.rstrip("/\\") or a, base):
            return False
    return True


def orden_compuesta_autorizada(orden: str, autorizados: list[str], cfg: dict) -> bool:
    trozos = trocear(orden)
    if not trozos:
        return False
    lectura = set(cfg.get("lectura", LECTURA_DEFECTO)) if cfg.get("autorizar_lectura") else {"cd", "echo", "true"}
    base = BASE
    for args, redirs in trozos:
        for destino in redirs:
            if destino not in NULOS and not ruta_legible(destino, base, repo=False):
                return False  # redirigir a un archivo del repositorio sería escribir saltándose las zonas
        if es_lectura(args, base, lectura):
            if args[0] == "cd":
                p = Path(ruta_shell(args[1]))
                base = p if p.is_absolute() else base / p
            continue
        texto = " ".join(args)
        for a in (x.strip() for x in autorizados if x.strip()):
            prefijo = a.rstrip("*").rstrip()
            if texto == a or (a.endswith("*") and texto.startswith(prefijo)):
                break
        else:
            return False
    return True


def comprobar_orden(rol: str, entrada: dict, politica: dict) -> str:
    ordenes: list[str] = []
    recoger(entrada, set(CAMPOS_ORDEN), ordenes)
    orden = " ".join(ordenes).strip()
    if not orden:
        raise Bloqueo("ejecución sin orden reconocible; el arnés la bloquea")
    if politica["roles"][rol]["ejecuta"] == "no":
        raise Bloqueo(f"el rol «{rol}» no ejecuta órdenes; propónla en tu entrega")
    if any(re.search(p, orden) for p in SECRETOS_TEXTO):
        raise Bloqueo("la orden lleva un secreto en el texto: posible fuga")
    if re.search(r"(?i)\b(sql|sqlplus|sqlcl|utplsql|exp|imp|expdp|impdp|rman)\b.*?(?:\s|^|\")[\w$#]+/[^\s@/\"]+@", orden):
        raise Bloqueo("la orden lleva usuario y contraseña de base de datos (usuario/clave@base). "
                      "Usa una conexión guardada (sql -name), una cartera o variables de entorno")
    for patron in politica["comandos_prohibidos"]:
        if re.search(patron, orden, re.I):
            raise Bloqueo(f"orden prohibida por el arnés (coincide con «{patron}»). Si hace falta, la ejecuta el usuario")
    sin_descriptores = re.sub(r"\d?>>?\s*(/dev/null|nul)\b|\d?>&\d", " ", orden, flags=re.I)
    escribe = re.search(r"((?<![-=<])>(?!=)|\btee\b|\bsed\s+-i|\bmv\b|\bcp\b|\brm\b|\bchmod\b|\btruncate\b|\btouch\b|Set-Content|Out-File|Remove-Item|Move-Item|Copy-Item)", sin_descriptores)
    for p in politica["protegidos"] + politica["secretos"]:
        nucleo = p.replace("**/", "").replace("/**", "").replace("*", "").strip("/")
        if p in politica["protegidos"] and p.endswith("/**"):  # carpeta: «.git» no es «.gitignore»
            presente = re.search(r"(?<![\w.\-])" + re.escape(nucleo) + r"(?![\w.\-])", orden) is not None
        else:
            presente = nucleo in orden
        if len(nucleo) >= 3 and presente:
            if p in politica["secretos"] or escribe:
                raise Bloqueo(f"la orden toca «{nucleo}», que está protegido o es un secreto")
    if ".." in re.findall(r"(?:^|\s)(\.\.)(?:/|\\|\s|$)", orden) or re.search(r"(?:^|\s)(/|~)(?:etc|home|root|Users|\.ssh|\.aws)", orden):
        raise Bloqueo("la orden apunta fuera del repositorio")
    if re.search(r"(gestor_tareas|decision_auto)\.py", orden):  # la vía estructurada de las tareas: el rol declarado debe ser el que llama
        declarado = re.search(r"--rol[=\s]+[\"']?([\w-]+)", orden)
        if not declarado or declarado.group(1) != rol:
            raise Bloqueo(f"esa herramienta exige --rol {rol}: el rol declarado debe ser el que llama")
    cfg = politica.get("comandos", {})
    preguntar = cfg.get("siempre_preguntar_todo", []) if cfg.get("autorizar_todo") else cfg.get("siempre_preguntar", [])
    if any(re.search(p, orden, re.I) for p in preguntar):
        return "ask"
    datos = cargar(AUTORIZADOS, {"ordenes": []})
    autorizados = [a for a in datos.get("ordenes", []) if isinstance(a, str)]
    for lista in (datos.get("por_documento") or {}).values():
        autorizados += [a for a in lista if isinstance(a, str)]
    if cfg.get("autorizar_perfil"):
        for perfil in politica["roles"][rol].get("perfil", []):
            autorizados += cfg.get("perfil", {}).get(perfil, [])
    if not ENCADENA.search(orden):
        for a in (x.strip() for x in autorizados if x.strip()):
            prefijo = a.rstrip("*").rstrip()
            if orden == a or (a.endswith("*") and orden.startswith(prefijo)):
                return "allow"
    # encadenada o de solo lectura: solo si cada trozo está autorizado o es lectura dentro del repositorio
    if orden_compuesta_autorizada(orden, autorizados, cfg):
        return "allow"
    # «autorizar_todo»: lo que no es prohibido ni «siempre_preguntar» se ejecuta sin preguntar (decisión del proyecto)
    return "allow" if cfg.get("autorizar_todo") else "ask"


def rondas_previas(rol: str, destino: str, canal: str, referencia: str) -> int:
    """Llamadas ya permitidas por este canal y esta referencia (el registro está protegido)."""
    try:
        lineas = REGISTRO.read_text(encoding="utf-8").splitlines()
    except OSError:
        return 0
    n = 0
    for linea in lineas:
        try:
            d = json.loads(linea)
        except ValueError:
            continue
        if (d.get("rol"), d.get("canal"), d.get("referencia"), d.get("objetivo")) == (rol, canal, referencia, destino) \
                and d.get("decision") in {"sin_objecion", "preguntar"}:
            n += 1
    return n


def encargo_de(entrada: dict) -> dict:
    textos: list[str] = []
    recoger(entrada, set(CAMPOS_ENCARGO), textos)
    try:
        obj = contratos.extraer_json("\n".join(textos))
    except ValueError as e:
        raise Bloqueo(f"el ENCARGO no es JSON válido ({e}); corrígelo y vuelve a delegar")
    if obj is None:
        raise Bloqueo("el encargo debe llevar un bloque ```json con el contrato ENCARGO "
                      "(contrato.instructions.md)")
    return obj


def comprobar_canal(rol: str, destino: str, objetivo: str, obj: dict, politica: dict) -> dict:
    """Llamada horizontal: solo por un canal declarado, con referencia, modo correcto y dentro del límite de rondas."""
    canales = {k: v for k, v in politica.get("canales", {}).items() if isinstance(v, dict)}
    posibles = [k for k, c in canales.items() if rol in c.get("de", []) and destino in c.get("a", []) and destino != rol]
    if not posibles:
        permitidos = politica["roles"][rol]["llama"]
        raise Bloqueo(f"el rol «{rol}» no puede llamar a «{objetivo}»: no es un rol que le corresponda "
                      f"({', '.join(permitidos) or 'ninguno'}) ni hay un canal directo entre ambos")
    canal = str(obj.get("canal", "")).lower()
    if canal not in posibles:
        raise Bloqueo(f"una llamada directa de «{rol}» a «{objetivo}» debe indicar en el ENCARGO «canal» "
                      f"con un canal válido ({', '.join(posibles)}) y su «referencia»")
    c = canales[canal]
    referencia = str(obj.get("referencia", ""))
    if not re.fullmatch(c.get("referencia", ".+"), referencia):
        raise Bloqueo(f"el canal «{canal}» exige una referencia que encaje con «{c.get('referencia')}» "
                      "(la tarea o el defecto ya autorizados)")
    if c.get("modo") and obj.get("modo") != c["modo"]:
        raise Bloqueo(f"por el canal «{canal}» el modo es «{c['modo']}», no «{obj.get('modo')}»")
    hechas = rondas_previas(rol, destino, canal, referencia)
    maximo = int(c.get("max_rondas", 2))
    if hechas >= maximo:
        raise Bloqueo(f"canal «{canal}» con {referencia}: alcanzadas las {maximo} rondas. Para y escala al Orquestador")
    confirmar = c.get("confirmar", True)
    pregunta = confirmar is True or (confirmar == "primera" and hechas == 0)
    return {"canal": canal, "referencia": referencia, "ronda": hechas + 1, "max": maximo, "confirmar": pregunta}


def comprobar_agente(rol: str, entrada: dict, politica: dict):
    campos = list(CAMPOS_AGENTE) + list(politica.get("herramientas_extra", {}).get("campos_agente", []))
    objetivo = next((entrada[k] for k in campos if isinstance(entrada.get(k), str) and entrada[k].strip()), "")
    alias = {slug(k): v for k, v in politica.get("alias_agentes", {}).items()}
    destino = alias.get(slug(objetivo), slug(objetivo))
    permitidos = politica["roles"][rol]["llama"]
    if not destino:
        raise Bloqueo(f"el rol «{rol}» solo puede delegar en agentes con nombre: {', '.join(permitidos) or 'ninguno'}")
    obj = encargo_de(entrada)
    errores = contratos.validar_encargo(obj, de=None if "*" in permitidos else rol, para=destino)
    if errores:
        raise Bloqueo("ENCARGO no válido: " + "; ".join(errores[:12]) + ". Lo único obligatorio es «objetivo» "
                      "(y «tarea» en el modo «revisar pruebas»). Corrígelo y vuelve a delegar")
    avisos = contratos.avisos_encargo(obj, de=None if "*" in permitidos else rol, para=destino)
    if avisos:
        registrar({"fecha": dt.datetime.now().isoformat(timespec="seconds"), "rol": rol, "evento": "pre",
                   "decision": "aviso contrato", "objetivo": destino, "avisos": avisos[:12]})
    textos_enc: list[str] = []
    recoger(entrada, set(CAMPOS_ENCARGO), textos_enc)
    extra_c = {"modo": obj.get("modo")} if isinstance(obj, dict) and obj.get("modo") else {}
    if "*" in permitidos or destino in permitidos:
        anotar_conversacion(rol, destino, "encargo", "\n".join(textos_enc), **extra_c)
        return destino
    canal_c = comprobar_canal(rol, destino, objetivo, obj, politica)
    anotar_conversacion(rol, destino, "encargo", "\n".join(textos_enc), canal=canal_c["canal"], referencia=canal_c["referencia"],
                        ronda=canal_c["ronda"], **extra_c)
    return destino, canal_c


def texto_respuesta(valor) -> str:
    """Todo el texto de la respuesta de una herramienta, sea cual sea su forma."""
    partes: list[str] = []

    def recorrer(v):
        if isinstance(v, str):
            partes.append(v)
        elif isinstance(v, dict):
            for x in v.values():
                recorrer(x)
        elif isinstance(v, list):
            for x in v:
                recorrer(x)
    recorrer(valor)
    return "\n".join(partes)


def revisar_entrega(rol: str, llamada: dict) -> str | None:
    """Tras una delegación: la entrega del subagente cumple el contrato. Devuelve el motivo si no."""
    politica = cargar(POLITICA)
    nombre = llamada.get("tool_name") or llamada.get("toolName") or ""
    if clase_de(nombre, politica) != "agente":
        return None
    entrada = llamada.get("tool_input") if isinstance(llamada.get("tool_input"), dict) else {}
    campos = list(CAMPOS_AGENTE) + list(politica.get("herramientas_extra", {}).get("campos_agente", []))
    objetivo = next((entrada[k] for k in campos if isinstance(entrada.get(k), str) and entrada[k].strip()), "")
    alias = {slug(k): v for k, v in politica.get("alias_agentes", {}).items()}
    destino = alias.get(slug(objetivo), slug(objetivo))
    texto = texto_respuesta(llamada.get("tool_response", llamada.get("tool_output", llamada.get("toolResult", ""))))
    try:
        obj = contratos.extraer_json(texto)
    except ValueError as e:
        return f"la ENTREGA de «{destino}» no es JSON válido ({e})"
    if obj is None:
        return f"la entrega de «{destino}» no trae el bloque ```json con el contrato ENTREGA"
    errores = contratos.validar_entrega(obj, de=destino or None)
    return ("la ENTREGA de «" + destino + "» no cumple el contrato: " + "; ".join(errores[:12])
            + ". Lo único obligatorio es «estado» y «resultado»") if errores else None


def rol_efectivo(rol_hook: str, llamada: dict) -> tuple[str, str]:
    """Rol con el que se juzga la llamada y nombre del agente que la hace según el harness.

    El hook global de la sesión lleva un rol fijo en la orden, pero también se dispara dentro de los
    subagentes. Si la carga del hook dice qué agente llama y ese agente es un rol de la política, manda
    ese dato: lo pone el harness, no el agente. Si no lo dice (hilo principal) o no es un rol conocido,
    vale el rol de la orden del hook.
    """
    real = next((llamada[k] for k in CAMPOS_ROL_REAL if isinstance(llamada.get(k), str) and llamada[k].strip()), "")
    if not real:
        return rol_hook, ""
    try:
        politica = cargar(POLITICA)
    except Bloqueo:
        return rol_hook, real  # sin política ya bloquea decidir() con su motivo
    alias = {slug(k): v for k, v in politica.get("alias_agentes", {}).items()}
    candidato = alias.get(slug(real), slug(real))
    if candidato != "comun" and candidato in politica.get("roles", {}):
        return candidato, real
    return rol_hook, real


def _candado(f, poner: bool) -> None:
    """Candado exclusivo sobre el primer byte de un archivo abierto (Windows y POSIX)."""
    f.seek(0)
    if os.name == "nt":
        import msvcrt
        msvcrt.locking(f.fileno(), msvcrt.LK_LOCK if poner else msvcrt.LK_UNLCK, 1)
    else:
        import fcntl
        fcntl.flock(f.fileno(), fcntl.LOCK_EX if poner else fcntl.LOCK_UN)


def registrar(datos: dict, destino: Path | None = None) -> None:
    """Añade una línea al registro (o a «destino»). Con candado: dos guardianes a la vez (hook global y hook del agente)
    se pisaban en Windows y se perdían líneas."""
    linea = (json.dumps(datos, ensure_ascii=False) + "\n").encode("utf-8")
    fichero = destino or REGISTRO
    try:
        fichero.parent.mkdir(parents=True, exist_ok=True)
        cerrojo = None
        try:
            cerrojo = open(str(fichero) + ".lock", "a+b")
            _candado(cerrojo, True)
        except (OSError, ImportError):
            cerrojo = cerrojo.close() if cerrojo else None  # sin candado se escribe igual
        try:
            with open(fichero, "ab") as f:
                f.write(linea)
        finally:
            if cerrojo:
                try:
                    _candado(cerrojo, False)
                except OSError:
                    pass
                cerrojo.close()
    except OSError:
        pass  # el registro no puede impedir trabajar, pero la decisión ya está tomada


def anotar_conversacion(de: str, a: str, tipo: str, texto: str, **extra) -> None:
    """Guarda lo que se dijeron dos agentes (encargo y entrega) en .agentes/registro/conversaciones.jsonl, para que
    tools/historial.py lo presente como un chat de revisión. Los secretos se ocultan y el texto se recorta. Nunca impide trabajar.
    Se desactiva con «conversaciones»: {«activo»: false} en la política."""
    try:
        cfg = cargar(POLITICA).get("conversaciones") or {}
        if cfg.get("activo", True) is False or not texto:
            return
        for patron in SECRETOS_TEXTO:
            texto = re.sub(patron, "«oculto»", texto)
        # un secreto dentro de un JSON llega con las comillas escapadas (\"): también se oculta
        texto = re.sub(r"(?i)\b(password|passwd|pwd|secret|api[_-]?key|token|clave|contraseña)(\\?\"?\s*[:=]\s*\\?[\"']?)[^\s\"',}\\]{6,}",
                       r"\1\2«oculto»", texto)
        registrar({"fecha": dt.datetime.now().isoformat(timespec="seconds"), "de": de, "a": a, "tipo": tipo,
                   "texto": texto[:int(cfg.get("max_caracteres", 8000))], **extra}, CONVERSACIONES)
    except Exception:  # noqa: BLE001 - el historial no puede impedir trabajar
        pass


def ocultar(texto: str) -> str:
    for patron in SECRETOS_TEXTO:
        texto = re.sub(patron, "«oculto»", texto)
    return texto[:200]


def decidir(rol: str, llamada: dict) -> tuple[str, str, str]:
    """Devuelve (decisión, motivo, objetivo). decisión: bloquear | preguntar | permitir | sin_objecion."""
    global BASE
    politica = cargar(POLITICA)
    BASE = Path(llamada["cwd"]).resolve() if isinstance(llamada.get("cwd"), str) and llamada["cwd"] else RAIZ
    if rol not in politica.get("roles", {}):
        raise Bloqueo(f"arnés: rol desconocido «{rol}»; revisa el hook del agente")
    nombre = llamada.get("tool_name") or llamada.get("toolName") or ""
    entrada = llamada.get("tool_input")
    if entrada is None and isinstance(llamada.get("toolArgs"), str):
        try:
            entrada = json.loads(llamada["toolArgs"])
        except ValueError:
            entrada = {"command": llamada["toolArgs"]}
    entrada = entrada if isinstance(entrada, dict) else {}
    clase = clase_de(nombre, politica)
    if politica.get("modo", "estricto") not in {"estricto", "aprendizaje"}:
        raise Bloqueo(f"arnés: modo «{politica.get('modo')}» no válido (estricto o aprendizaje)")

    if clase == "lectura":
        comprobar_lectura(rol, entrada, politica)
        return "sin_objecion", "lectura", ""
    if clase == "escritura":
        rutas = comprobar_escritura(rol, entrada, politica, nombre)
        fuera = fuera_de_tarea(rol, rutas, politica)
        if fuera:
            aviso = (f"fuera de la tarea en curso: {', '.join(fuera)} no figura en «Archivos» de la ficha de tu tarea "
                     "(o está en «no tocar»). Si hace falta, actualiza la ficha por bloqueo/refaseo; no amplíes el alcance por tu cuenta")
            if (politica.get("tareas") or {}).get("archivos_fuera", "preguntar") == "bloquear":
                raise Bloqueo(aviso)
            return "preguntar", aviso, ", ".join(rutas)
        return "sin_objecion", "escritura permitida", ", ".join(rutas)
    if clase == "ejecucion":
        d = comprobar_orden(rol, entrada, politica)
        orden = ocultar(" ".join(str(entrada.get(k, "")) for k in CAMPOS_ORDEN).strip())
        if d == "allow":
            return "permitir", "orden autorizada (.agentes/autorizados.json, perfil o solo lectura)", orden
        return "preguntar", "orden pendiente de autorización del usuario (proceso común, punto 6)", orden
    if clase == "web":
        if not politica["roles"][rol].get("web", False):
            raise Bloqueo(f"el rol «{rol}» no accede a la web")
        texto = json.dumps(entrada, ensure_ascii=False)
        if re.search(r"[A-Za-z0-9+/=_\-]{120,}", texto) or any(re.search(p, texto) for p in SECRETOS_TEXTO):
            raise Bloqueo("la petición web lleva datos codificados o un secreto: posible fuga")
        return "sin_objecion", "web", ocultar(str(entrada.get("url") or entrada.get("query") or ""))
    if clase == "agente":
        destino_c, ref_c, _, _ = clave_entrega({"tool_name": nombre, "tool_input": entrada}, politica)
        maximo_c = int((politica.get("contratos") or {}).get("max_reintentos", 2))
        if destino_c and rechazos_seguidos(rol, destino_c, ref_c) > maximo_c:
            raise Bloqueo(f"circuito cortado para «{destino_c}» (referencia {ref_c}): su entrega incumplió el contrato "
                          f"{maximo_c + 1} veces seguidas. No vuelvas a delegar en él: pregunta al usuario si inspecciona y corrige "
                          "a mano o reintenta con una sugerencia. Solo el usuario lo reabre (tools/reabrir_circuito.py)")
        resultado = comprobar_agente(rol, entrada, politica)
        if isinstance(resultado, str):
            return "sin_objecion", "delegación permitida", resultado
        destino, c = resultado
        EXTRA.update({"canal": c["canal"], "referencia": c["referencia"], "ronda": c["ronda"]})
        motivo = f"canal directo «{c['canal']}» · {c['referencia']} · ronda {c['ronda']} de {c['max']}"
        return ("preguntar" if c["confirmar"] else "sin_objecion"), motivo, destino
    if clase == "neutra":
        return "sin_objecion", "herramienta neutra", ""
    if clase == "mcp":
        if normal(nombre) in {normal(x) for x in politica.get("mcp_permitidos", [])} or \
           any(nombre.startswith(x.rstrip("*")) for x in politica.get("mcp_permitidos", []) if x.endswith("*")):
            return "sin_objecion", "MCP permitido", nombre
        raise Bloqueo(f"la herramienta MCP «{nombre}» no está en mcp_permitidos de la política")
    if politica.get("modo") == "aprendizaje":
        # Solo para descubrir los nombres de una herramienta nueva (por ejemplo, el harness Local de VS Code):
        # lo desconocido se pregunta al usuario y se registra con sus campos; todo lo conocido sigue igual de estricto.
        campos = ",".join(sorted(entrada.keys()))[:200]
        return "preguntar", f"herramienta no clasificada (modo aprendizaje; campos: {campos})", nombre
    raise Bloqueo(f"herramienta «{nombre}» no reconocida por el arnés. Si es legítima, el usuario la añade a "
                  "«herramientas_extra» de .agentes/politica.json (tools/descubrir_herramientas.py ayuda)")


def clave_entrega(llamada: dict, politica: dict) -> tuple[str, str, str, str]:
    """(destino, referencia, tarea, modo) de una delegación. La referencia de la cuenta de rechazos es la del canal,
    o la tarea, o «-»."""
    entrada = llamada.get("tool_input") if isinstance(llamada.get("tool_input"), dict) else {}
    campos = list(CAMPOS_AGENTE) + list(politica.get("herramientas_extra", {}).get("campos_agente", []))
    objetivo = next((entrada[k] for k in campos if isinstance(entrada.get(k), str) and entrada[k].strip()), "")
    alias = {slug(k): v for k, v in politica.get("alias_agentes", {}).items()}
    destino = alias.get(slug(objetivo), slug(objetivo))
    try:
        enc = encargo_de(entrada)
    except Bloqueo:
        enc = {}
    tarea = str(enc.get("tarea") or "")
    return destino, str(enc.get("referencia") or tarea or "-"), tarea, str(enc.get("modo") or "")


def rechazos_seguidos(rol: str, destino: str, referencia: str) -> int:
    """Rechazos consecutivos de la entrega de este destino y referencia, desde la última aceptada."""
    n = 0
    try:
        lineas = REGISTRO.read_text(encoding="utf-8").splitlines()
    except OSError:
        return 0
    for linea in lineas:
        try:
            d = json.loads(linea)
        except ValueError:
            continue
        if (d.get("rol"), d.get("objetivo"), d.get("referencia")) != (rol, destino, referencia):
            continue
        if d.get("decision") == "entrega rechazada":
            n += 1
        elif d.get("decision") in {"entrega aceptada", "circuito reabierto"}:
            n = 0
    return n


def utf8_es() -> None:
    """Claude Code y VS Code hablan UTF-8; Windows usaría la página de códigos de la consola (cp1252) y «técnico» llegaría como
    «tÃ©cnico» (y el rol saldría «tacnico»). Se fuerza UTF-8 en entrada y salidas."""
    for flujo in (sys.stdin, sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError, OSError):
            pass


def main_post(rol: str) -> int:
    """PostToolUse: una entrega que no cumple el contrato se devuelve con el error exacto; tras max_reintentos rechazos
    seguidos se corta el circuito de ese agente (por defecto) o, si se configura, la sesión."""
    base = {"fecha": dt.datetime.now().isoformat(timespec="seconds"), "rol": rol, "evento": "post"}
    destino, referencia, tarea, modo = "", "-", "", ""
    objeciones = 0
    cuerpo, avisos = "", []
    texto_entrega, estado_entrega = "", ""
    try:
        llamada = json.loads(sys.stdin.read() or "{}")
        motivo = revisar_entrega(rol, llamada) if isinstance(llamada, dict) else None
        if isinstance(llamada, dict):
            politica = cargar(POLITICA)
            if clase_de(llamada.get("tool_name") or llamada.get("toolName") or "", politica) == "agente":
                destino, referencia, tarea, modo = clave_entrega(llamada, politica)
                try:
                    texto_entrega = texto_respuesta(llamada.get("tool_response", llamada.get("tool_output", llamada.get("toolResult", ""))))
                    obj = contratos.extraer_json(texto_entrega)
                    estado_entrega = str(obj.get("estado", "")) if isinstance(obj, dict) else ""
                    objeciones = len(obj.get("objeciones") or []) if isinstance(obj, dict) else 0
                    cuerpo = json.dumps(obj, ensure_ascii=False)[:800] if obj is not None else ""
                    avisos = contratos.avisos_entrega(obj, de=destino or None)[:12]
                except ValueError:
                    pass
    except Exception as e:  # noqa: BLE001 - tras la herramienta no se puede deshacer nada: se avisa
        motivo = f"no se pudo comprobar la entrega ({type(e).__name__})"
    clave = {"objetivo": destino, "referencia": referencia}
    if not motivo:
        if destino:  # toda entrega aceptada queda registrada: tools/tdd.py comprueba así la revisión previa de las pruebas
            registrar({**base, "decision": "entrega aceptada", **clave, "modo": modo, "tarea": tarea, "objeciones": objeciones,
                       **({"avisos": avisos} if avisos else {})})
            anotar_conversacion(destino, rol, "entrega", texto_entrega, estado=estado_entrega, referencia=referencia, tarea=tarea)
        return 0
    cfg = cargar(POLITICA).get("contratos") or {}
    maximo = int(cfg.get("max_reintentos", 2))
    previos = rechazos_seguidos(rol, destino, referencia)
    registrar({**base, "decision": "entrega rechazada", "motivo": motivo, **clave, **({"objeto": cuerpo} if cuerpo else {})})
    if destino:
        anotar_conversacion(destino, rol, "entrega rechazada", texto_entrega, motivo=motivo, referencia=referencia)
    if previos >= maximo:
        resumen = (f"[arnés] Circuito cortado: la entrega de «{destino or '?'}» (referencia {referencia}) ha incumplido el contrato "
                   f"{previos + 1} veces seguidas. Último error: {motivo}.")
        if cfg.get("corte", "escalar") == "sesion":
            print(json.dumps({"continue": False, "stopReason": resumen + " El Orquestador no debe reintentar solo."}, ensure_ascii=False))
        else:
            print(json.dumps({"decision": "block", "reason": resumen + (
                " NO vuelvas a delegar en ese agente. Detén este flujo y pregunta al usuario con dos opciones: «Inspeccionar y corregir "
                "manualmente» o «Reintentar con sugerencia del sistema». Solo el usuario reabre el circuito "
                f"(py -3 tools/reabrir_circuito.py --rol {rol} --destino {destino} --referencia {referencia}).")}, ensure_ascii=False))
        return 0
    print(json.dumps({"decision": "block", "reason": (
        f"[arnés] Entrega rechazada (intento {previos + 1} de {maximo}; al siguiente fallo se corta el circuito). Error exacto: {motivo}. "
        "Pide al agente que rehaga solo la ENTREGA, corrigiendo ese error, con el contrato de contrato.instructions.md.")},
        ensure_ascii=False))
    return 0


def main() -> int:
    utf8_es()
    rol = slug(sys.argv[1]) if len(sys.argv) > 1 else ""
    if "--post" in sys.argv[2:]:
        return main_post(rol)
    base = {"fecha": dt.datetime.now().isoformat(timespec="seconds"), "rol": rol}
    try:
        crudo = sys.stdin.read()
        llamada = json.loads(crudo) if crudo.strip() else {}
        if not isinstance(llamada, dict):
            raise Bloqueo("arnés: entrada del hook no reconocida")
        base["herramienta"] = llamada.get("tool_name") or llamada.get("toolName") or ""
        if not rol:
            raise Bloqueo("arnés: el hook no indica el rol del agente")
        rol_hook = rol
        rol, agente_real = rol_efectivo(rol_hook, llamada)
        base["rol"] = rol
        if agente_real:
            base["agente"] = agente_real[:60]
        if rol != rol_hook:
            base["hook"] = rol_hook
        decision, motivo, objetivo = decidir(rol, llamada)
    except Bloqueo as e:
        registrar({**base, "decision": "bloquear", "motivo": str(e)})
        print(f"[arnés · {rol or '?'}] BLOQUEADO: {e}. No busques otra vía: dilo en tu entrega.", file=sys.stderr)
        return 2
    except Exception as e:  # noqa: BLE001 - falla cerrado
        registrar({**base, "decision": "bloquear", "motivo": f"error interno: {type(e).__name__}: {e}"})
        print(f"[arnés · {rol or '?'}] BLOQUEADO por error interno del guardián ({type(e).__name__}). "
              "Avisa al usuario.", file=sys.stderr)
        return 2
    registrar({**base, "decision": decision, "motivo": motivo, "objetivo": objetivo, **EXTRA})
    if decision in {"preguntar", "permitir"}:
        valor = "ask" if decision == "preguntar" else "allow"
        razon = f"[arnés · {rol}] {motivo}: {objetivo}"
        # hookSpecificOutput: Claude Code y VS Code Local. Campos de primer nivel: harness Copilot (formato camelCase).
        print(json.dumps({"permissionDecision": valor, "permissionDecisionReason": razon,
                          "hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": valor,
                                                 "permissionDecisionReason": razon}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
