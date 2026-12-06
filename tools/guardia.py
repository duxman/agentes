#!/usr/bin/env python3
"""Guardián del arnés de agentes.

Se ejecuta como hook PreToolUse en Claude Code y en VS Code, antes de cada herramienta:

    python3 tools/guardia.py <rol>        # <rol> = orquestador, faseador, …, «comun» o «sesion»

El <rol> de la orden es el del hilo principal. Si la carga del hook trae el agente que llama
(«agent_type») y es un rol de la política, se juzga con ese rol: el hook global también se dispara
dentro de los subagentes.

«sesion» es el hook global de Claude Code. El hilo principal no tiene rol propio: lo fija el usuario con
/orquestador o /poc (tools/modo.py escribe .agentes/modo.json y el primer hook de la sesión lo liga a su
session_id). Sin modo fijado para esta sesión solo se permite leer: así nadie trabaja sin saber en qué modo está.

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
MODO = Path(os.environ.get("GUARDIA_MODO") or RAIZ / ".agentes" / "modo.json")
MODOS = {"orquestador": "orquestador", "poc": "poc"}  # lo que se escribe tras la barra → rol de la política
# La orden que lanzan /orquestador y /poc (y nada más): python3, python o py -3, con o sin ruta, sin encadenar.
ORDEN_MODO = re.compile(r'^\s*(?:"[^"]+"|py(?:\.exe)?(?:\s+-3)?|python3?(?:\.exe)?)\s+"?(?:\$CLAUDE_PROJECT_DIR"?[/\\])?'
                        r'(?:\./)?tools[/\\]modo\.py"?\s+(?:orquestador|poc|ver|directo\s+[\w-]+)\s*$', re.I)
# Agentes que pueden ir directos (/directo-<agente>): la sesión es ese rol, sin permisos de orden que pregunten.
DIRECTO_ROLES = frozenset({"documentador", "ingeniero-inverso", "programador-python", "analista-funcional"})
DIRECTO = False  # lo fija modo_sesion() cuando el hilo principal trabaja en modo directo
SIN_MODO = ("no hay modo elegido en esta sesión. El usuario escribe /orquestador (equipo completo) o /poc "
            "(prueba de concepto) y después se trabaja; hasta entonces solo se puede leer")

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
CAMPOS_ECO = {"prompt", "description"}  # lo que la respuesta de una delegación repite del encargo
CAMPOS_USO = ("tool_use_id", "toolUseId", "tool_call_id", "toolCallId")  # identificador de la llamada, si el harness lo da
ESTADOS_LANZADA = {"async_launched", "launched", "running", "started", "in_progress", "background"}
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
PENDIENTE = ""  # por qué se pregunta una orden: va en el motivo del registro y en lo que ve el usuario
RAZON_USUARIO = ""  # texto de la pregunta al usuario cuando no basta el motivo técnico
CAMPOS_FINALIDAD = ("description", "explanation", "goal", "purpose")  # Bash de Claude Code, terminal de Copilot


def finalidad(entrada: dict) -> str:
    """Para qué quiere el agente la orden, en sus palabras (campo «description» o «explanation»), recortado."""
    for k in CAMPOS_FINALIDAD:
        v = entrada.get(k)
        if isinstance(v, str) and v.strip():
            return ocultar(re.sub(r"\s+", " ", v).strip())[:300]
    return ""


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


# Línea de cabecera de un archivo de código: un comentario que habla de versión, fecha, autor, función o hora.
# Cambiarla (versionado, estampar la fecha) no es trabajo fuera de la tarea: no pregunta por cada archivo.
CABECERA_LINEA = re.compile(r"(?i)^\s*(#|//|/\*|\*|--|;)\s*(versi[oó]n|fecha|autor|funci[oó]n|prop[oó]sito|modificad|hora)\b.*$|"
                            r"^\s*(#|//|/\*|\*|--|;)?\s*\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}.*$")


def solo_cabecera(entrada: dict) -> bool:
    """Un Edit cuyo texto cambiado son solo líneas de cabecera (comentarios de versión, fecha, autor o función)."""
    viejo, nuevo = entrada.get("old_string"), entrada.get("new_string")
    if not isinstance(viejo, str) or not isinstance(nuevo, str):
        return False
    lineas = viejo.splitlines() + nuevo.splitlines()
    return bool(lineas) and all(not l.strip() or CABECERA_LINEA.match(l) for l in lineas)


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
                   "sha256sum", "md5sum", "grep", "find", "sort", "uniq", "cut", "tr", "sed", "git", "awk", "which"]
# awk solo lee si su programa no ejecuta nada, no escribe en archivos ni lee el entorno
AWK_PROHIBIDO = re.compile(r"\bsystem\b|\bgetline\b|\|&?|\bENVIRON\b|\bPROCINFO\b|\bprintf?\b[^;{}]*>|\bclose\b|@include|@load")
AWK_OPCIONES_PROHIBIDAS = {"-f", "-i", "-l", "-E", "--file", "--include", "--load", "--exec", "-o", "--pretty-print",
                           "-d", "--dump-variables", "-p", "--profile"}
GREP_CON_VALOR = {"-A", "-B", "-C", "-m", "--max-count", "--context", "--after-context", "--before-context"}
SED_RANGOS = re.compile(r"\d+(,\d+)?p(;\d+(,\d+)?p)*;?")
GIT_LECTURA = {"status", "log", "diff", "show", "ls-files", "rev-parse"}
GIT_CONFIG_LECTURA = {"--get", "--get-all", "--get-regexp", "--list", "-l"}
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
    # «..» se admite: realpath lo resuelve (también los enlaces) y lo que cuenta es dónde acaba la ruta
    if not ruta or any(c in ruta for c in "$~`"):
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

    Separa por &&, ||, ; y |. No admite $(…), comillas invertidas, <, &, paréntesis, saltos de línea, variables
    ($VAR, ${…}; «$?» sí) fuera de comillas simples ni asignaciones de variables: ante cualquiera de ellos devuelve
    None y la orden se pregunta. Dentro de comillas simples todo es literal («grep -v '^\\s*$'» se trocea).
    """
    trozos, args, redirs = [], [], []
    buf, hay, comilla, espera_redir, i, n = "", False, "", False, 0, len(orden)

    def expande(j: int) -> bool:
        """«$VAR», «${…}», «$1»… fuera de comillas simples: el valor no se puede comprobar. «$?» y un «$» suelto, sí."""
        return orden[j] == "$" and j + 1 < n and re.match(r"[A-Za-z_{0-9@*#!$-]", orden[j + 1]) is not None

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
            elif c == "`" or orden.startswith("$(", i) or expande(i):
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
        elif c in "`\n\r<()" or orden.startswith("$(", i) or expande(i):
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
    # las variables ya las descarta trocear(): un «$» que llega aquí es literal (entre comillas simples o «$?»)
    if nombre == "cd":
        return len(resto) == 1 and ruta_legible(resto[0], base, temporal=False)
    if nombre in {"echo", "true", "pwd"}:
        return True
    if nombre == "which":  # solo nombres de programas: no lee archivos
        return bool(resto) and all(not any(c in a for c in "/\\") for a in resto)
    if nombre == "awk":
        # opciones permitidas: -F sep, -v var=valor; luego el programa y los archivos (que se comprueban abajo)
        i = 0
        while i < len(resto) and resto[i].startswith("-") and resto[i] != "-":
            op = resto[i]
            if op in AWK_OPCIONES_PROHIBIDAS or op.startswith(("--file", "--include", "--load", "--exec", "-f", "-i", "-l")):
                return False
            if op in {"-F", "-v"}:
                i += 1
                if op == "-v" and (i >= len(resto) or AWK_PROHIBIDO.search(resto[i])):
                    return False
            elif op.startswith("-v") and AWK_PROHIBIDO.search(op):
                return False
            elif not (op.startswith("-F") or op.startswith("-v")):
                return False
            i += 1
        if i >= len(resto) or AWK_PROHIBIDO.search(resto[i]):
            return False
        resto = resto[i + 1:]
        if any(re.match(r"^[A-Za-z_]\w*=", a) for a in resto):
            return False  # asignaciones entre archivos: mejor preguntar
        return all(ruta_legible(a.rstrip("/\\") or a, base) for a in resto)
    if nombre == "git":
        if resto and resto[0] == "config":
            # solo consultar: «git config --get user.name», «git config --list»; nunca escribir ni leer otro archivo
            return len(resto) >= 2 and resto[1] in GIT_CONFIG_LECTURA and \
                not any(a in {"-f", "--file", "--blob"} or a.startswith(("--file=", "--blob=")) for a in resto[1:])
        if not resto or resto[0] not in GIT_LECTURA or any(a.startswith(("--output", "-o", "--ext-diff", "-c")) for a in resto[1:]):
            return False
        resto = [a for a in resto[1:] if a != "--"]
    if nombre == "find" and any(a in FIND_PROHIBIDO for a in resto):
        return False
    if nombre == "sort" and any(a == "-o" or a.startswith(("-o", "--output")) for a in resto):
        return False
    if nombre == "sed":
        if len(resto) < 2 or resto[0] != "-n" or not SED_RANGOS.fullmatch(resto[1]):
            return False  # solo «sed -n N,Mp» o varios rangos «N,Mp;P,Qp»
        resto = resto[2:]
    if nombre == "tr":
        return True  # solo conjuntos de caracteres: no nombra archivos
    if nombre == "uniq":  # su segundo argumento sería un archivo de salida
        return all(a.startswith("-") and "/" not in a and "\\" not in a for a in resto)
    if nombre == "grep":
        # el patrón no es una ruta: el primer argumento que no es opción, o los valores de -e
        quitar, i, con_e = set(), 0, False
        while i < len(resto):
            a = resto[i]
            if a == "--":
                break
            if a in {"-e", "--regexp"} and i + 1 < len(resto):
                quitar.add(i + 1)
                con_e = True
                i += 2
                continue
            if a in GREP_CON_VALOR:
                quitar.add(i + 1)  # «-A 3», «-m 5»: el valor no es el patrón ni una ruta
                i += 2
                continue
            if a.startswith("--regexp="):
                quitar.add(i)
                con_e = True
            if a in {"-f", "--file"} or a.startswith("--file="):
                return False  # patrones de un archivo: mejor preguntar
            i += 1
        if not con_e:
            libres = [j for j, a in enumerate(resto) if j not in quitar and not a.startswith("-")]
            if libres:
                quitar.add(libres[0])
        resto = [a for j, a in enumerate(resto) if j not in quitar]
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


def relativa_al_repo(arg: str) -> str:
    """Una ruta absoluta que cae dentro del repositorio se escribe relativa y con «/», para compararla con lo autorizado:
    «python "c:\\repo\\tools\\check_comite.py"» vale lo mismo que «python tools/check_comite.py». Lo demás no cambia."""
    if not arg or arg.startswith("-") or any(c in arg for c in "$~`*?"):
        return arg
    p = ruta_shell(arg)
    if not (os.path.isabs(p) or re.match(r"^[A-Za-z]:[\\/]", p)):
        return arg
    try:
        if not _dentro(p, RAIZ):
            return arg
        rel = os.path.relpath(os.path.realpath(p), os.path.realpath(str(RAIZ)))
    except (OSError, ValueError):
        return arg
    return arg if rel.startswith("..") else rel.replace("\\", "/")


def que_es(args: list[str]) -> str:
    """Por qué no pasa sola una parte de la orden, en palabras que se entienden sin leer la orden."""
    nombre = re.sub(r"(?i)\.(exe|cmd|bat)$", "", os.path.basename(args[0]))
    resto = args[1:]
    if nombre.lower() in {"py", "python", "python3", "node", "perl", "ruby"} and any(a in {"-c", "-e"} for a in resto):
        return f"ejecuta código escrito en la propia orden ({nombre} {'-c' if '-c' in resto else '-e'})"
    if nombre.lower() in {"powershell", "pwsh", "cmd", "bash", "sh"}:
        return f"abre otro intérprete ({nombre})"
    if nombre.lower() in {"py", "python", "python3"} and resto:
        script = next((a for a in resto if not a.startswith("-")), "")
        return f"ejecuta el script «{script}», que no está en el perfil ni en autorizados.json" if script else \
            f"ejecuta {nombre}, que no está autorizado"
    if any(c in args[0] for c in "/\\"):
        return f"ejecuta un programa por su ruta ({os.path.basename(args[0])}), que no está autorizado"
    if nombre in LECTURA_DEFECTO:
        return f"«{nombre}» lee o nombra algo fuera del repositorio, o usa opciones que pueden escribir"
    return f"«{nombre}» no está autorizada ni es de solo lectura"


def orden_compuesta_autorizada(orden: str, autorizados: list[str], cfg: dict) -> bool:
    global PENDIENTE
    trozos = trocear(orden)
    if not trozos:
        if re.search(r"(?:^|&&|;|\|)\s*[A-Za-z_]\w*=\S", sin_textos(orden)):
            PENDIENTE = ("lleva una asignación de variable delante (VAR=…): el valor podría cambiar qué se ejecuta. "
                         "La variable se define fuera del agente (entorno del usuario o de la configuración)")
        else:
            PENDIENTE = ("lleva variables, bucles, subórdenes $(…), < o &: no se puede comprobar de antemano qué leerá "
                         "o escribirá")
        return False
    lectura = set(cfg.get("lectura", LECTURA_DEFECTO)) if cfg.get("autorizar_lectura") else {"cd", "echo", "true"}
    base = BASE
    for args, redirs in trozos:
        for destino in redirs:
            if destino not in NULOS and not ruta_legible(destino, base, repo=False):
                PENDIENTE = f"redirige a «{destino}»"
                return False  # redirigir a un archivo del repositorio sería escribir saltándose las zonas
        if es_lectura(args, base, lectura):
            if args[0] == "cd":
                p = Path(ruta_shell(args[1]))
                base = p if p.is_absolute() else base / p
            continue
        texto = " ".join(relativa_al_repo(x) for x in args)
        for a in (x.strip() for x in autorizados if x.strip()):
            prefijo = a.rstrip("*").rstrip()
            if texto == a or (a.endswith("*") and texto.startswith(prefijo)):
                break
        else:
            PENDIENTE = que_es(args)
            return False
    return True


INTERPRETE = re.compile(r"(?i)\b(?:sh|bash|zsh|dash|cmd(?:\.exe)?|pwsh|powershell(?:\.exe)?|python3?|py|node|perl|ruby|wsl)\b"
                        r"[^;&|]*?\s(?:-c|/c|/k|-e|-command|-encodedcommand)\b|\bgit\s+-c\b|\bxargs\b|\balias\b")


def sin_textos(orden: str) -> str:
    """La orden con el texto entre comillas que lleva espacios cambiado por «texto»: un mensaje de commit o un echo que
    diga «sin git push» no es la orden prohibida. Una palabra entre comillas («git "push"») se queda, sin comillas.
    Si la orden pasa texto a un intérprete (bash -c, python -c, cmd /c…), se juzga entera."""
    if INTERPRETE.search(orden):
        return orden

    def cambiar(m):
        dentro = m.group(0)[1:-1]
        return "«texto»" if re.search(r"\s", dentro) else dentro
    return re.sub(r"'[^']*'|\"(?:[^\"\\]|\\.)*\"", cambiar, orden)


ESCRIBEN_TODO = {"mv", "rm", "rmdir", "touch", "chmod", "chown", "truncate", "tee", "mkdir", "unlink", "ln", "shred"}
ESCRITURA_POWERSHELL = re.compile(r"(?i)Set-Content|Out-File|Remove-Item|Move-Item|Copy-Item|Add-Content|New-Item")


def _seguir_cd(args: list[str], base: Path) -> Path:
    if args[0] == "cd" and len(args) == 2:
        p = Path(ruta_shell(args[1]))
        return p if p.is_absolute() else base / p
    return base


def destinos_escritura(trozos) -> list[Path] | None:
    """Rutas en las que escribe una orden troceada (destino de cp, archivos de mv/rm/touch…, redirecciones).
    None si no se puede saber con seguridad: entonces se juzga la orden entera, como antes."""
    if not trozos:
        return None
    base, salida = BASE, []
    for args, redirs in trozos:
        nombre = re.sub(r"(?i)\.exe$", "", os.path.basename(args[0]))
        if ESCRITURA_POWERSHELL.search(" ".join(args)):
            return None
        sueltos = [a for a in args[1:] if not a.startswith("-")]
        if nombre == "cp":
            if any(a.startswith("--target-directory") or re.match(r"^-[A-Za-z]*t", a) for a in args[1:]):
                return None  # «-t destino»: el destino no es el último argumento
            elegidos = sueltos[-1:]
        elif nombre in ESCRIBEN_TODO or (nombre == "sed" and any(a.startswith(("-i", "--in-place")) for a in args[1:])):
            elegidos = sueltos
        else:
            elegidos = []
        for r in (x for x in redirs if x not in NULOS):
            elegidos.append(r)
        for e in elegidos:
            q = Path(ruta_shell(e))
            salida.append(q if q.is_absolute() else base / q)
        base = _seguir_cd(args, base)
    return salida


def toca_protegido(destino: Path, nucleo: str, patron: str, politica: dict) -> bool:
    if re.search(r"(?<![\w.\-])" + re.escape(nucleo) + r"(?![\w.\-])", str(destino).replace("\\", "/")):
        return True
    try:
        rel = Path(os.path.realpath(destino)).relative_to(Path(os.path.realpath(RAIZ))).as_posix()
    except ValueError:
        return False
    return coincide(rel, [patron])


def sale_del_repositorio(orden: str, trozos) -> bool:
    """Una ruta con «..» que acaba fuera del repositorio, o una ruta de sistema (/etc, ~/.ssh…).
    Con la orden troceada, «..» se resuelve desde el directorio de cada trozo (tras los cd); si no, cualquier «..» cuenta."""
    if re.search(r"(?:^|\s)(/|~)(?:etc|home|root|Users|\.ssh|\.aws)", orden):
        return True
    if not trozos:
        return ".." in re.findall(r"(?:^|\s)(\.\.)(?:/|\\|\s|$)", orden)
    base = BASE
    for args, redirs in trozos:
        for a in args[1:] + redirs:
            valor = a.split("=", 1)[1] if a.startswith("-") and "=" in a else a
            if ".." not in re.split(r"[\\/]", valor):
                continue
            q = Path(ruta_shell(valor))
            q = q if q.is_absolute() else base / q
            try:
                if not _dentro(str(q), RAIZ):
                    return True
            except (OSError, ValueError):
                return True
        base = _seguir_cd(args, base)
    return False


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
    juzgada = sin_textos(orden)
    for patron in politica["comandos_prohibidos"]:
        if re.search(patron, juzgada, re.I):
            raise Bloqueo(f"orden prohibida por el arnés (coincide con «{patron}»). Si hace falta, la ejecuta el usuario")
    sin_descriptores = re.sub(r"\d?>>?\s*(/dev/null|nul)\b|\d?>&\d", " ", orden, flags=re.I)
    escribe = re.search(r"((?<![-=<])>(?!=)|\btee\b|\bsed\s+-i|\bmv\b|\bcp\b|\brm\b|\bchmod\b|\btruncate\b|\btouch\b|Set-Content|Out-File|Remove-Item|Move-Item|Copy-Item)", sin_descriptores)
    trozos = trocear(orden)
    destinos = destinos_escritura(trozos) if escribe else []
    for p in politica["protegidos"] + politica["secretos"]:
        nucleo = p.replace("**/", "").replace("/**", "").replace("*", "").strip("/")
        if p in politica["protegidos"] and p.endswith("/**"):  # carpeta: «.git» no es «.gitignore»
            presente = re.search(r"(?<![\w.\-])" + re.escape(nucleo) + r"(?![\w.\-])", orden) is not None
        else:
            presente = nucleo in orden
        if len(nucleo) >= 3 and presente:
            if p in politica["secretos"]:
                raise Bloqueo(f"la orden toca «{nucleo}», que está protegido o es un secreto")
            # protegido: se bloquea si se escribe en él. Si la orden se puede trocear, solo cuentan los destinos
            # (copiar DESDE .claude/skills es leer); si no, basta con que escriba algo en cualquier parte
            if escribe and (destinos is None or any(toca_protegido(d, nucleo, p, politica) for d in destinos)):
                raise Bloqueo(f"la orden toca «{nucleo}», que está protegido o es un secreto")
    if sale_del_repositorio(orden, trozos):
        raise Bloqueo("la orden apunta fuera del repositorio")
    if re.search(r"(gestor_tareas|decision_auto)\.py", orden):  # la vía estructurada de las tareas: el rol declarado debe ser el que llama
        declarado = re.search(r"--rol[=\s]+[\"']?([\w-]+)", orden)
        if not declarado or declarado.group(1) != rol:
            raise Bloqueo(f"esa herramienta exige --rol {rol}: el rol declarado debe ser el que llama")
    if politica["roles"][rol]["ejecuta"] == "solo_lectura":
        # analista de código: solo lectura dentro del repositorio (grep, ls, git log…); lo demás se bloquea sin preguntar.
        # Va después de los controles de secretos y de zonas protegidas, que siguen valiendo
        if orden_compuesta_autorizada(orden, [], politica.get("comandos", {})):
            return "allow"
        raise Bloqueo(f"el rol «{rol}» solo lee el código: esta orden no es de lectura o puede cambiar algo")
    cfg = politica.get("comandos", {})
    # modo directo (/directo-<agente>): la sesión trabaja como «autorizar_todo», solo para ese agente
    auto = bool(cfg.get("autorizar_todo")) or DIRECTO
    preguntar = cfg.get("siempre_preguntar_todo", []) if auto else cfg.get("siempre_preguntar", [])
    global PENDIENTE
    PENDIENTE = ""
    # Los textos entre comillas (un patrón de grep, un mensaje de commit) no se ejecutan: se juzga la orden sin ellos.
    # sin_textos no los quita si la orden pasa código a un intérprete (python -c…).
    sola = sin_textos(orden)
    for p in preguntar:
        if re.search(p, sola, re.I):
            PENDIENTE = f"coincide con «siempre_preguntar» ({p})"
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
    # «autorizar_todo» o modo directo: lo que no es prohibido ni «siempre_preguntar» se ejecuta sin preguntar
    return "allow" if auto else "ask"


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
    """Todo el texto de la respuesta de una herramienta, sea cual sea su forma. Sin el «prompt»: Claude Code repite el
    encargo en la respuesta y su bloque JSON no es la entrega."""
    partes: list[str] = []

    def recorrer(v):
        if isinstance(v, str):
            partes.append(v)
        elif isinstance(v, dict):
            for k, x in v.items():
                if k not in CAMPOS_ECO:
                    recorrer(x)
        elif isinstance(v, list):
            for x in v:
                recorrer(x)
    recorrer(valor)
    return "\n".join(partes)


def uso_de(llamada: dict) -> str:
    """Identificador de la llamada (el mismo en PreToolUse y PostToolUse). Sin él, cadena vacía."""
    return next((str(llamada[k]) for k in CAMPOS_USO if isinstance(llamada.get(k), (str, int)) and str(llamada[k]).strip()), "")


def es_lanzamiento(llamada: dict) -> bool:
    """La respuesta de la delegación es el aviso de que el subagente arranca en segundo plano, no su entrega."""
    resp = llamada.get("tool_response", llamada.get("tool_output", llamada.get("toolResult")))
    if isinstance(resp, dict):
        estado = str(resp.get("status") or resp.get("state") or "").strip().lower()
        if estado in ESTADOS_LANZADA:
            return True
        if estado:
            return False
    texto = texto_respuesta(resp).lstrip()
    return texto.split("\n", 1)[0].strip().lower() in ESTADOS_LANZADA


def guardar_acta(obj, destino: str, referencia: str) -> str:
    """El acta de una entrega se guarda entera en .agentes/registro/actas/: el historial la recorta y el Cuestionador no escribe."""
    acta = obj.get("acta") if isinstance(obj, dict) else None
    if not isinstance(acta, str) or not acta.strip():
        return ""
    try:
        carpeta = REGISTRO.parent / "actas"
        carpeta.mkdir(parents=True, exist_ok=True)
        contenido = acta.rstrip() + "\n"
        base = slug(destino) or "agente"
        # La misma entrega llega por SubagentHandback y por el PostToolUse: si ya hay un acta idéntica de este agente
        # escrita hace menos de dos minutos, se reutiliza y no se duplica el fichero.
        limite = dt.datetime.now().timestamp() - 120
        for previo in carpeta.glob(f"*-{base}*.md"):
            if previo.stat().st_mtime >= limite and previo.read_text(encoding="utf-8") == contenido:
                return _ruta_acta(previo)
        marca = dt.datetime.now().strftime("%Y-%m-%d-%H%M%S")
        ruta = carpeta / f"{marca}-{base}{'-' + slug(referencia) if referencia not in {'', '-'} else ''}.md"
        ruta.write_text(contenido, encoding="utf-8")
        return _ruta_acta(ruta)
    except OSError:
        return ""


def _ruta_acta(ruta: Path) -> str:
    """Ruta de un acta, relativa al proyecto cuando está dentro de él."""
    return ruta.relative_to(REGISTRO.parent.parent.parent).as_posix() if REGISTRO.parent.parent.parent in ruta.parents else str(ruta)


def lineas_registro() -> list[dict]:
    try:
        crudas = REGISTRO.read_text(encoding="utf-8-sig").splitlines()
    except OSError:
        return []
    salida = []
    for linea in crudas:
        try:
            d = json.loads(linea)
        except ValueError:
            continue
        if isinstance(d, dict):
            salida.append(d)
    return salida


def encargo_pendiente(destino: str, modo: str = "") -> dict:
    """La delegación a «destino» que aún no tiene entrega aceptada (la más reciente de las últimas 12 horas; con el mismo
    modo si la entrega lo dice).
    Sirve para saber, al devolver el subagente su resultado, quién lo encargó y con qué referencia."""
    encargos: dict[str, dict] = {}
    hechos: set[str] = set()
    lanzados: set[str] = set()
    for d in lineas_registro():
        if d.get("decision") in {"sin_objecion", "preguntar"} and d.get("objetivo") == destino and d.get("encargo"):
            clave = d.get("uso") or f"{d.get('fecha')}|{d.get('rol')}|{d.get('modo')}"
            encargos.setdefault(clave, d)
        elif d.get("decision") == "entrega aceptada" and d.get("objetivo") == destino:
            if d.get("encargo_uso"):
                hechos.add(d["encargo_uso"])
            elif d.get("uso"):
                hechos.add(d["uso"])
        elif d.get("decision") == "lanzada" and d.get("objetivo") == destino and d.get("uso"):
            lanzados.add(d["uso"])
    limite = (dt.datetime.now() - dt.timedelta(hours=12)).isoformat(timespec="seconds")
    abiertos = [(k, v) for k, v in encargos.items() if k not in hechos and str(v.get("fecha", "")) >= limite]
    if modo:
        mismos = [kv for kv in abiertos if kv[1].get("modo") == modo]
        abiertos = mismos or abiertos
    if not abiertos:
        return {}
    clave, d = abiertos[-1]  # el más reciente: un encargo viejo sin entrega (subagente colgado) no se lleva la de otro
    return {**d, "_clave": clave, "_segundo_plano": clave in lanzados}


def revisar_handback(rol: str, entrada: dict, politica: dict, uso: str) -> tuple[str, str]:
    """SubagentHandback: el subagente devuelve su resultado. Aquí se valida la ENTREGA, también la de los subagentes
    en segundo plano, que no pasan por el PostToolUse de la delegación. Si no cumple, se bloquea y el propio subagente
    la rehace con el error exacto. Configurable en «contratos»: «handback»: «bloquear» (defecto), «avisar» o «no»."""
    cfg = politica.get("contratos") or {}
    modo_cfg = str(cfg.get("handback", "bloquear")).lower()
    if modo_cfg == "no" or rol in {"orquestador", "comun"}:
        return "sin_objecion", "herramienta neutra"
    texto = texto_respuesta(entrada)
    if not texto.strip():
        return "sin_objecion", "entrega sin texto que comprobar"
    try:
        obj = contratos.extraer_json(texto)
        errores = ["no trae el bloque ```json con el contrato ENTREGA"] if obj is None else contratos.validar_entrega(obj, de=rol)
    except ValueError as e:
        obj, errores = None, [f"el JSON no es válido ({e})"]
    enc = encargo_pendiente(rol, str(obj.get("modo") or "") if isinstance(obj, dict) else "")
    llamante = enc.get("rol") or "?"
    referencia = enc.get("referencia") or "-"
    clave = {"evento": "handback", "rol": llamante, "objetivo": rol, "referencia": referencia,
             "encargo_uso": enc.get("_clave", ""), **({"uso": uso} if uso else {})}
    base = {"fecha": dt.datetime.now().isoformat(timespec="seconds")}
    if not errores:
        acta = guardar_acta(obj, rol, referencia)
        registrar({**base, "decision": "entrega aceptada", **clave, "modo": enc.get("modo", ""), "tarea": enc.get("tarea", ""),
                   "objeciones": len(obj.get("objeciones") or []) if isinstance(obj, dict) else 0, **({"acta": acta} if acta else {})})
        if enc.get("_segundo_plano") or not enc:
            anotar_conversacion(rol, llamante, "entrega", texto, estado=str(obj.get("estado", "")), referencia=referencia,
                                tarea=enc.get("tarea", ""), **({"acta": acta} if acta else {}))
        return "sin_objecion", "entrega conforme al contrato"
    motivo = "la ENTREGA no cumple el contrato: " + "; ".join(errores[:12]) + ". Lo único obligatorio es «estado» y «resultado»"
    if modo_cfg == "avisar":
        registrar({**base, "decision": "aviso contrato", **clave, "motivo": motivo})
        return "sin_objecion", "entrega con avisos de contrato"
    maximo = int(cfg.get("max_reintentos", 2))
    previos = rechazos_seguidos(llamante, rol, referencia)
    registrar({**base, "decision": "entrega rechazada", **clave, "motivo": motivo})
    if previos >= maximo:
        # se deja salir para que el subagente termine; el circuito queda cortado y la próxima delegación se bloquea
        return "sin_objecion", f"entrega fuera de contrato por {previos + 1}.ª vez: circuito cortado para «{rol}»"
    raise Bloqueo(f"entrega rechazada (intento {previos + 1} de {maximo + 1}): {motivo}. Rehaz solo el bloque ```json de la "
                  "ENTREGA con «estado» y «resultado» y vuelve a entregar")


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


def modo_sesion(llamada: dict) -> str:
    global DIRECTO
    """Rol del hilo principal según .agentes/modo.json, o "" si no hay modo para esta sesión.

    tools/modo.py deja {"modo": ..., "sesion": null}; el primer hook con session_id lo liga a esa sesión, y otra
    sesión (una ventana nueva, o tras /clear si el harness cambia el id) vuelve a necesitar /orquestador o /poc.
    Sin session_id en la carga (harness que no lo da), el modo vale tal cual."""
    try:
        datos = json.loads(MODO.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return ""
    if not isinstance(datos, dict):
        return ""
    if slug(str(datos.get("modo") or "")) == "directo":
        rol = slug(str(datos.get("rol") or ""))
        if rol not in DIRECTO_ROLES:
            return ""
    else:
        rol = MODOS.get(slug(str(datos.get("modo") or "")), "")
    if not rol:
        return ""
    sid = next((str(llamada[k]) for k in ("session_id", "sessionId") if llamada.get(k)), "")
    ligada = str(datos.get("sesion") or "")
    if sid and ligada and ligada != sid:
        return ""
    if sid and not ligada:
        datos["sesion"] = sid
        try:
            tmp = MODO.with_name(MODO.name + ".tmp")
            tmp.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            os.replace(tmp, MODO)
        except OSError:
            pass  # sin poder ligarlo, el modo sigue valiendo en esta llamada
    DIRECTO = slug(str(datos.get("modo") or "")) == "directo"
    if rol == "poc":  # política de la 2.5.x sin aplicar_politica.py: el rol se llamaba programador-ligero
        try:
            roles = cargar(POLITICA).get("roles", {})
        except Bloqueo:
            roles = {}
        if "poc" not in roles and "programador-ligero" in roles:
            return "programador-ligero"
    return rol


def es_orden_modo(llamada: dict) -> bool:
    """La orden de /orquestador o /poc (tools/modo.py), sola y sin encadenar."""
    entrada = llamada.get("tool_input") if isinstance(llamada.get("tool_input"), dict) else {}
    orden = next((entrada[k] for k in CAMPOS_ORDEN if isinstance(entrada.get(k), str)), "")
    return bool(orden) and not ENCADENA.search(orden) and bool(ORDEN_MODO.match(orden))


def rol_efectivo(rol_hook: str, llamada: dict) -> tuple[str, str]:
    """Rol con el que se juzga la llamada y nombre del agente que la hace según el harness.

    El hook global de la sesión lleva un rol fijo en la orden, pero también se dispara dentro de los
    subagentes. Si la carga del hook dice qué agente llama y ese agente es un rol de la política, manda
    ese dato: lo pone el harness, no el agente. Si no lo dice (hilo principal) o no es un rol conocido,
    vale el rol de la orden del hook.
    """
    real = next((llamada[k] for k in CAMPOS_ROL_REAL if isinstance(llamada.get(k), str) and llamada[k].strip()), "")
    if rol_hook == "sesion" and not real:
        # hilo principal de Claude Code: el modo que eligió el usuario; sin modo, «comun» (y main() solo deja leer)
        return (modo_sesion(llamada) or "comun"), ""
    if rol_hook == "sesion":
        rol_hook = "comun"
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
                   "texto": texto[:int(cfg.get("max_caracteres_entrega", 40000) if tipo.startswith("entrega")
                                       else cfg.get("max_caracteres", 8000))], **extra}, CONVERSACIONES)
    except Exception:  # noqa: BLE001 - el historial no puede impedir trabajar
        pass


def ocultar(texto: str) -> str:
    for patron in SECRETOS_TEXTO:
        texto = re.sub(patron, "«oculto»", texto)
    return texto[:200]


def decidir(rol: str, llamada: dict) -> tuple[str, str, str]:
    """Devuelve (decisión, motivo, objetivo). decisión: bloquear | preguntar | permitir | sin_objecion."""
    global BASE, RAZON_USUARIO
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
        fuera = [] if solo_cabecera(entrada) else fuera_de_tarea(rol, rutas, politica)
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
        motivo = "orden pendiente de autorización del usuario (proceso común, punto 6)"
        fin = finalidad(entrada)
        if fin:
            EXTRA["para_que"] = fin
        # lo que ve el usuario: para qué sirve (en palabras del agente) y por qué no pasa sola; la orden exacta ya la
        # enseña el propio diálogo y queda en el registro
        RAZON_USUARIO = (f"Para qué: {fin}" if fin else
                         "Para qué: el agente no lo ha explicado (rechaza y pídele que diga en 1-2 líneas la finalidad)") + \
                        f"\nPor qué pregunto: {PENDIENTE or 'no está autorizada'}"
        return "preguntar", motivo + (f": {PENDIENTE}" if PENDIENTE else ""), orden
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
        _, ref_e, tarea_e, modo_e = clave_entrega({"tool_name": nombre, "tool_input": entrada}, politica)
        EXTRA.update({"encargo": True, "referencia": ref_e, **({"modo": modo_e} if modo_e else {}),
                      **({"tarea": tarea_e} if tarea_e else {})})
        if isinstance(resultado, str):
            return "sin_objecion", "delegación permitida", resultado
        destino, c = resultado
        EXTRA.update({"canal": c["canal"], "referencia": c["referencia"], "ronda": c["ronda"]})
        motivo = f"canal directo «{c['canal']}» · {c['referencia']} · ronda {c['ronda']} de {c['max']}"
        return ("preguntar" if c["confirmar"] else "sin_objecion"), motivo, destino
    if clase == "neutra":
        if normal(nombre) == "subagenthandback":
            decision, motivo = revisar_handback(rol, entrada, politica, uso_de(llamada))
            return decision, motivo, ""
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
    vistos: set[str] = set()
    for d in lineas_registro():
        if (d.get("rol"), d.get("objetivo"), d.get("referencia")) != (rol, destino, referencia):
            continue
        if d.get("decision") == "entrega rechazada":
            if d.get("uso"):  # varios guardianes sobre la misma llamada cuentan una vez
                if d["uso"] in vistos:
                    continue
                vistos.add(d["uso"])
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
        if isinstance(llamada, dict):
            rol, _ = rol_efectivo(rol, llamada)
            base["rol"] = rol
        politica_p = cargar(POLITICA) if isinstance(llamada, dict) else {}
        if isinstance(llamada, dict) and clase_de(llamada.get("tool_name") or llamada.get("toolName") or "", politica_p) == "agente" \
                and es_lanzamiento(llamada):
            # el subagente arranca en segundo plano: su entrega llegará por SubagentHandback, que es donde se valida
            destino, referencia, _, modo = clave_entrega(llamada, politica_p)
            uso = uso_de(llamada)
            registrar({**base, "decision": "lanzada", "objetivo": destino, "referencia": referencia,
                       **({"modo": modo} if modo else {}), **({"uso": uso} if uso else {})})
            return 0
        motivo = revisar_entrega(rol, llamada) if isinstance(llamada, dict) else None
        if isinstance(llamada, dict):
            politica = politica_p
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
    uso = uso_de(llamada) if isinstance(llamada, dict) else ""
    clave = {"objetivo": destino, "referencia": referencia, **({"uso": uso} if uso else {})}
    if not motivo:
        if destino:  # toda entrega aceptada queda registrada: tools/tdd.py comprueba así la revisión previa de las pruebas
            try:
                acta = guardar_acta(contratos.extraer_json(texto_entrega), destino, referencia)
            except ValueError:
                acta = ""
            registrar({**base, "decision": "entrega aceptada", **clave, "modo": modo, "tarea": tarea, "objeciones": objeciones,
                       **({"avisos": avisos} if avisos else {}), **({"acta": acta} if acta else {})})
            anotar_conversacion(destino, rol, "entrega", texto_entrega, estado=estado_entrega, referencia=referencia, tarea=tarea,
                                **({"acta": acta} if acta else {}))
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


def objetivo_de(llamada: dict) -> str:
    """Qué se intentó (la orden, las rutas o el agente), recortado y sin secretos, para el registro de un bloqueo."""
    try:
        entrada = llamada.get("tool_input") if isinstance(llamada.get("tool_input"), dict) else {}
        ordenes: list[str] = []
        recoger(entrada, set(CAMPOS_ORDEN), ordenes)
        if ordenes:
            return ocultar(" ".join(ordenes).strip())
        rutas = rutas_de(entrada)
        if rutas:
            return ocultar(", ".join(rutas[:5]))
        return ocultar(next((str(entrada[k]) for k in CAMPOS_AGENTE if isinstance(entrada.get(k), str)), ""))
    except Exception:  # noqa: BLE001 - el registro nunca impide trabajar
        return ""


def main() -> int:
    utf8_es()
    rol = slug(sys.argv[1]) if len(sys.argv) > 1 else ""
    if "--post" in sys.argv[2:]:
        return main_post(rol)
    base = {"fecha": dt.datetime.now().isoformat(timespec="seconds"), "rol": rol}
    llamada: dict = {}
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
        principal = rol_hook == "sesion" and not agente_real
        if principal and es_orden_modo(llamada):
            decision, motivo, objetivo = "permitir", "cambio de modo (/orquestador o /poc)", objetivo_de(llamada)
        elif principal and rol == "comun" and clase_de(base["herramienta"], cargar(POLITICA)) not in {"lectura", "neutra"}:
            rol = base["rol"] = "sin modo"
            raise Bloqueo(SIN_MODO)
        else:
            decision, motivo, objetivo = decidir(rol, llamada)
    except Bloqueo as e:
        llamada = llamada if isinstance(llamada, dict) else {}
        registrar({**base, "decision": "bloquear", "motivo": str(e), "objetivo": objetivo_de(llamada),
                   **({"uso": uso_de(llamada)} if uso_de(llamada) else {})})
        print(f"[arnés · {rol or '?'}] BLOQUEADO: {e}. No busques otra vía: dilo en tu entrega.", file=sys.stderr)
        return 2
    except Exception as e:  # noqa: BLE001 - falla cerrado
        registrar({**base, "decision": "bloquear", "motivo": f"error interno: {type(e).__name__}: {e}"})
        print(f"[arnés · {rol or '?'}] BLOQUEADO por error interno del guardián ({type(e).__name__}). "
              "Avisa al usuario.", file=sys.stderr)
        return 2
    uso = uso_de(llamada)
    registrar({**base, "decision": decision, "motivo": motivo, "objetivo": objetivo, **EXTRA, **({"uso": uso} if uso else {})})
    if decision in {"preguntar", "permitir"}:
        valor = "ask" if decision == "preguntar" else "allow"
        razon = f"[arnés · {rol}] {RAZON_USUARIO}" if decision == "preguntar" and RAZON_USUARIO else \
            f"[arnés · {rol}] {motivo}: {objetivo}"
        # hookSpecificOutput: Claude Code y VS Code Local. Campos de primer nivel: harness Copilot (formato camelCase).
        print(json.dumps({"permissionDecision": valor, "permissionDecisionReason": razon,
                          "hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": valor,
                                                 "permissionDecisionReason": razon}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
