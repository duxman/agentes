#!/usr/bin/env python3
"""Cabecera mínima de los archivos de código: existe, es verosímil y no se inventó.

Comprueba en las primeras líneas de cada archivo: versión del archivo (MAJOR.MINOR.PATCH), fecha y hora de la
última modificación (AAAA-MM-DD HH:MM ±HH:MM) y función del archivo. Además:
  · la fecha y hora no pueden ser futuras;
  · deben coincidir con la fecha real de modificación del archivo (tolerancia: --tolerancia minutos, por defecto 15):
    una hora inventada o copiada de otra cabecera no encaja con el reloj del sistema;
  · si el archivo está en Git y su contenido cambió respecto a HEAD, la versión tiene que haber subido.

    python tools/check_cabecera.py src/a.py src/B.java      # archivos concretos
    python tools/check_cabecera.py --git                    # los modificados y nuevos según Git
    python tools/check_cabecera.py --git --estampar         # pone la fecha y hora REALES del sistema en la cabecera

El agente no escribe la hora: la estampa esta herramienta. Solo biblioteca estándar.
Códigos: 0 correcto · 1 errores · 2 uso.
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import subprocess
import sys
from pathlib import Path

EXTENSIONES = {".java", ".py", ".sql", ".pks", ".pkb", ".pls", ".plb", ".trg", ".vw", ".ino", ".c", ".h", ".cpp", ".hpp", ".js", ".ts", ".kt", ".groovy", ".cls", ".trigger"}
LINEAS = 60
RE_VERSION = re.compile(r"(?i)versi[oó]n(?:\s+del\s+archivo)?\s*[:=]?\s*v?(\d+\.\d+\.\d+)")
RE_FECHA = re.compile(r"(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2})(?:\s*(Z|[+-]\d{2}:?\d{2}))?")
RE_FUNCION = re.compile(r"(?i)(funci[oó]n|descripci[oó]n|prop[oó]sito|purpose|function)\s*(?:del archivo)?\s*[:=]")


def cabecera(texto: str) -> str:
    return "\n".join(texto.splitlines()[:LINEAS])


def fecha_de(m: re.Match) -> dt.datetime:
    base = dt.datetime.strptime(f"{m[1]} {m[2]}", "%Y-%m-%d %H:%M")
    zona = m[3]
    if not zona:
        return base.astimezone()  # sin zona: hora local
    if zona == "Z":
        return base.replace(tzinfo=dt.timezone.utc)
    zona = zona.replace(":", "")
    delta = dt.timedelta(hours=int(zona[1:3]), minutes=int(zona[3:5]))
    return base.replace(tzinfo=dt.timezone(delta if zona[0] == "+" else -delta))


def ahora_texto() -> str:
    a = dt.datetime.now().astimezone()
    z = a.strftime("%z")
    return a.strftime("%Y-%m-%d %H:%M ") + z[:3] + ":" + z[3:]


def version_en_git(ruta: Path) -> tuple[str, str] | None:
    """(versión, contenido) del archivo en HEAD, o None si no está en Git."""
    try:
        r = subprocess.run(["git", "show", f"HEAD:{ruta.as_posix()}"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    m = RE_VERSION.search(cabecera(r.stdout))
    return (m[1] if m else "", r.stdout)


def archivos_git() -> list[Path]:
    try:
        a = subprocess.run(["git", "diff", "--name-only", "HEAD"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        b = subprocess.run(["git", "ls-files", "--others", "--exclude-standard"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
    except (OSError, subprocess.SubprocessError):
        raise SystemExit("--git necesita Git instalado")
    if a.returncode != 0:
        raise SystemExit("--git: no es un repositorio de Git (o no tiene commits)")
    return sorted({Path(x) for x in (a.stdout + b.stdout).splitlines() if x.strip()})


def tupla(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in v.split("."))


def revisar(ruta: Path, tolerancia: int, estampar: bool) -> list[str]:
    try:
        texto = ruta.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return [f"{ruta}: no se puede leer como UTF-8"]
    cab = cabecera(texto)
    errores = []
    mv, mf = RE_VERSION.search(cab), RE_FECHA.search(cab)
    if not mv:
        errores.append(f"{ruta}: la cabecera no tiene «Versión: X.Y.Z»")
    if not RE_FUNCION.search(cab):
        errores.append(f"{ruta}: la cabecera no explica la función del archivo («Función: …»)")
    if not mf:
        errores.append(f"{ruta}: la cabecera no tiene fecha y hora («AAAA-MM-DD HH:MM ±HH:MM»)")
        return errores
    if estampar:
        nuevo = ahora_texto()
        texto = RE_FECHA.sub(nuevo, texto, count=1)
        ruta.write_text(texto, encoding="utf-8")
        mf = RE_FECHA.search(cabecera(texto))
    f = fecha_de(mf)
    ahora = dt.datetime.now().astimezone()
    if f > ahora + dt.timedelta(minutes=5):
        errores.append(f"{ruta}: la fecha y hora de la cabecera ({mf[1]} {mf[2]}) son futuras")
    mtime = dt.datetime.fromtimestamp(ruta.stat().st_mtime).astimezone()
    if mtime - f > dt.timedelta(minutes=tolerancia):
        errores.append(f"{ruta}: cabecera desfasada: dice {mf[1]} {mf[2]} y el archivo se modificó el "
                       f"{mtime:%Y-%m-%d %H:%M}. Estámpala con --estampar (la hora la pone el sistema, no el agente)")
    previo = version_en_git(ruta)
    if previo and mv and previo[1].strip() != texto.strip() and previo[0]:
        sin_cab = lambda t: RE_FECHA.sub("", RE_VERSION.sub("", t))
        if sin_cab(previo[1]).strip() != sin_cab(texto).strip() and tupla(mv[1]) <= tupla(previo[0]):
            errores.append(f"{ruta}: el contenido cambió y la versión sigue en {mv[1]} (en HEAD: {previo[0]}): súbela")
    return errores


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("archivos", nargs="*", type=Path)
    ap.add_argument("--git", action="store_true", help="los archivos modificados y nuevos según Git")
    ap.add_argument("--estampar", action="store_true", help="escribe la fecha y hora reales del sistema en la cabecera")
    ap.add_argument("--tolerancia", type=int, default=15, help="minutos de diferencia admitidos con la fecha del archivo")
    a = ap.parse_args()
    archivos = list(a.archivos) + (archivos_git() if a.git else [])
    # Las librerías descargadas no son código del proyecto y no se editan (.claude/rules/interfaz-librerias.md): ni se revisan ni se estampan.
    archivos = [p for p in archivos if p.suffix.lower() in EXTENSIONES and p.is_file()
                and not ({"vendor", "node_modules"} & set(p.parts)) and not p.name.endswith(".min.js")]
    if not archivos:
        print("sin archivos de código que revisar")
        return 0
    errores = []
    for p in archivos:
        errores += revisar(p, a.tolerancia, a.estampar)
    for e in errores:
        print("ERROR  " + e)
    print(f"{len(archivos)} archivo(s) · {len(errores)} error(es)")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
