#!/usr/bin/env python3
"""Memoria del trabajo para que otra persona, en otro ordenador, pueda continuar: doc/MEMORIA.md.

    python tools/memoria.py añadir --modo express --agentes "analista, arquitecto" \\
        --hecho "Análisis y arquitectura de pedidos (doc/analisis/pedidos.md)" --siguiente "Faseo y tareas" \\
        [--decidido "…"] [--ojo "…"] [--estado "…"]
    python tools/memoria.py mostrar     # lo imprime
    python tools/memoria.py subido      # ¿hay cambios sin confirmar o sin subir a git? (otro ordenador no los ve)

Pone la fecha y la hora del sistema, deja la entrada más nueva arriba, regenera «Pendiente de confirmar» desde
doc/preguntas/ y rechaza rutas de tu ordenador y entradas largas. Formato: .claude/formatos/memoria.md.
Se ejecuta desde la raíz del proyecto. No hace commit ni push.
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_preguntas  # noqa: E402

for _flujo in (sys.stdout, sys.stderr):
    try:
        _flujo.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError, OSError):
        pass

DOC = Path("doc/MEMORIA.md")
MODOS = ("orquestador", "express", "poc", "directo")
MAX_ENTRADA = 900
MAX_ESTADO = 5
LOCAL = re.compile(r"[A-Za-z]:[\\/]|\\Users\\|/Users/|/home/[\w.-]+|/mnt/", re.I)
PORTADA = ("# Memoria del trabajo\n\n> Para retomar el trabajo desde otro ordenador sin la conversación. "
           "Se escribe con `python tools/memoria.py añadir …` (`.claude/formatos/memoria.md`).\n")
RETOMAR = """1. Traer lo último: `git pull`. Lo que no esté subido a git no existe en este ordenador.
2. Tener el equipo de agentes instalado (`python instalar.py <proyecto>`, o `python instalar_global.py --activar <proyecto>`) y abrir una sesión nueva en el proyecto.
3. Leer «Dónde estamos» y «Pendiente de confirmar» aquí, y `doc/ESTADO.md` (`python tools/estado.py`).
4. Pedir `/express continúa` o `/orquestador continúa`: el equipo empieza leyendo esta memoria."""
SECCIONES = ("Dónde estamos", "Pendiente de confirmar", "Cómo retomar", "Registro")


def ahora() -> str:
    t = dt.datetime.now().astimezone()
    z = t.strftime("%z")
    return t.strftime("%Y-%m-%d %H:%M ") + z[:3] + ":" + z[3:]


def partes(texto: str) -> dict[str, str]:
    """Cuerpo de cada sección «## …» del documento."""
    out = {}
    for m in re.finditer(r"^##\s+(.+?)\s*$(.*?)(?=^##\s|\Z)", texto, re.M | re.S):
        out[m.group(1)] = m.group(2).strip("\n")
    return out


def pendiente() -> str:
    """Lo que sigue sin confirmar en doc/preguntas/, para quien llega nuevo."""
    lineas = []
    for archivo in sorted(Path("doc/preguntas").glob("*.md")):
        filas = check_preguntas.leer(archivo)
        en_uso = [f["ID"] for f in filas if f.get("Estado", "").lower() == "propuesta"]
        abiertas = [f["ID"] for f in filas if f.get("Estado", "").lower() == "pendiente"]
        if en_uso or abiertas:
            texto = f"- `{archivo.as_posix()}`:"
            if en_uso:
                texto += f" {len(en_uso)} propuesta(s) en uso sin confirmar ({', '.join(en_uso)})."
            if abiertas:
                texto += f" {len(abiertas)} sin respuesta, con lo que depende de ellas bloqueado ({', '.join(abiertas)})."
            lineas.append(texto)
    return "\n".join(lineas) or "Nada: no hay suposiciones sin confirmar."


def armar(estado: str, entradas: str) -> str:
    return (f"{PORTADA}\n## Dónde estamos\n\n{estado}\n\n## Pendiente de confirmar\n\n{pendiente()}\n\n"
            f"## Cómo retomar\n\n{RETOMAR}\n\n## Registro\n\n{entradas}".rstrip("\n") + "\n")


def añadir(args: argparse.Namespace) -> int:
    campos = {"Hecho": args.hecho, "Decidido": args.decidido, "Siguiente": args.siguiente, "Ojo": args.ojo}
    if args.modo not in MODOS:
        print(f"--modo debe ser uno de: {', '.join(MODOS)}")
        return 1
    for nombre, valor in (*campos.items(), ("Estado", args.estado), ("Agentes", args.agentes)):
        if valor and LOCAL.search(valor):
            print(f"«{nombre}» lleva una ruta de tu ordenador: escribe rutas relativas al proyecto (doc/…), sin unidades ni carpetas de usuario.")
            return 1
    if not args.hecho or not args.siguiente:
        print("Faltan --hecho y --siguiente (en uno terminado, «Nada: terminado»).")
        return 1
    largo = sum(len(v or "") for v in campos.values())
    if largo > MAX_ENTRADA:
        print(f"La entrada tiene {largo} caracteres (máximo {MAX_ENTRADA}): resume; el detalle está en doc/.")
        return 1
    estado = args.estado
    if estado and len([l for l in estado.strip().splitlines() if l.strip()]) > MAX_ESTADO:
        print(f"«Dónde estamos» admite {MAX_ESTADO} líneas como mucho.")
        return 1
    actual = DOC.read_text(encoding="utf-8-sig") if DOC.is_file() else ""
    sec = partes(actual)
    estado = estado.strip() if estado else sec.get("Dónde estamos", "").strip() or "Sin resumen todavía: se escribe con --estado."
    agentes = args.agentes.strip() if args.agentes else "—"
    lineas = [f"### {ahora()} · {args.modo} · {agentes}", f"- **Hecho:** {args.hecho.strip()}"]
    if args.decidido:
        lineas.append(f"- **Decidido:** {args.decidido.strip()}")
    lineas.append(f"- **Siguiente:** {args.siguiente.strip()}")
    if args.ojo:
        lineas.append(f"- **Ojo:** {args.ojo.strip()}")
    previas = sec.get("Registro", "").strip()
    DOC.parent.mkdir(parents=True, exist_ok=True)
    DOC.write_text(armar(estado, "\n".join(lineas) + ("\n\n" + previas if previas else "")), encoding="utf-8")
    print(f"Anotado en {DOC.as_posix()}. Antes de cambiar de ordenador: `python tools/memoria.py subido`.")
    return 0


def git(*argumentos: str) -> tuple[int, str]:
    r = subprocess.run(["git", *argumentos], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout.strip()


def subido() -> int:
    codigo, salida = git("status", "--porcelain", "--untracked-files=all")
    if codigo != 0:
        print("No es un repositorio git: otro ordenador solo verá lo que copies a mano.")
        return 1
    sin_confirmar = [l for l in salida.splitlines() if l.strip()]
    codigo, ahead = git("rev-list", "--count", "@{u}..HEAD")
    problemas = []
    if sin_confirmar:
        problemas.append(f"{len(sin_confirmar)} archivo(s) cambiados sin confirmar (commit)")
    if codigo != 0:
        problemas.append("la rama no tiene remota configurada (nada se ha subido)")
    elif ahead not in ("", "0"):
        problemas.append(f"{ahead} commit(s) sin subir (push)")
    if not problemas:
        print("Todo está en git y subido: otro ordenador lo verá con git pull.")
        return 0
    print("Otro ordenador NO verá todo: " + "; ".join(problemas) + ". Los agentes no hacen commit ni push: hazlo tú.")
    return 1


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("orden", choices=["añadir", "anadir", "add", "mostrar", "subido"])
    for nombre in ("modo", "agentes", "hecho", "decidido", "siguiente", "ojo", "estado"):
        p.add_argument("--" + nombre)
    args = p.parse_args()
    if args.orden == "mostrar":
        print(DOC.read_text(encoding="utf-8-sig") if DOC.is_file() else "Todavía no hay memoria del trabajo.")
        return 0
    if args.orden == "subido":
        return subido()
    args.modo = args.modo or "directo"
    return añadir(args)


if __name__ == "__main__":
    sys.exit(main())
