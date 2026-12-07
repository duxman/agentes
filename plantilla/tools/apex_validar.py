#!/usr/bin/env python3
"""Valida una aplicación APEXlang (APEX 26.1 o posterior) con SQLcl, sin conexión a la base de datos.

    python tools/apex_validar.py apex/<alias> [--lf]

Versión 1.2.0 · 2026-11-23
Función: equivalente para Windows (cmd, sin bash) del script oficial
`apexlang-compile/scripts/validate-apex-app.sh` de las skills de Oracle. Arranca SQLcl con /nolog, ejecuta
`apex validate -input "<carpeta>"` y da la validación por buena solo si SQLcl escribe «Validation successful»
(SQLcl puede informar de errores de APEXlang y aun así salir con 0).
SQLcl se arranca siempre en inglés (-Duser.language=en): con Windows en español sus mensajes salen traducidos y
«Validation successful» no aparecería aunque la aplicación valide. Por si acaso, «Validación correcta» también vale.
Antes de llamar a SQLcl comprueba dos cosas aprendidas en la PoC de APEX (2026-11-22):
- Saltos de línea: SQLcl rechaza los .apx con CRLF (los ejemplos de las skills salen así de git en Windows).
  Si encuentra alguno, dice cuáles y falla; con --lf los pasa a LF antes de validar.
- Importación: el importador de App Builder (26.2) falla con «Error processing computation» si faltan
  supporting-objects/ o deployments/default.json, aunque `apex validate` lo dé por bueno. Se avisa, sin fallar.

SQLcl: la variable de entorno SQLCL_BIN con la ruta del ejecutable o, si no está, `sql` del PATH (26.1.2 o posterior).
No conecta a ninguna base de datos. Sin --lf no cambia nada; con --lf solo cambia los saltos de línea de los
.apx de esa carpeta. Por eso el perfil «oracle» de la política la autoriza.
Sale con 0 si valida, 1 si hay errores de APEXlang y 2 si falta algo (argumento, carpeta o SQLcl).
Solo biblioteca estándar.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

EXITO = ("Validation successful", "Validación correcta")
PARA_IMPORTAR = ("supporting-objects", "deployments/default.json")
INGLES = "-Duser.language=en -Duser.country=US"   # mensajes de SQLcl en inglés, con Windows en español
PROHIBIDOS = ('"', "\\", "\n", "\r")   # cerrarían la cadena o abrirían otra orden de SQLcl


def sqlcl() -> str | None:
    """Devuelve la orden de SQLcl: SQLCL_BIN si existe, si no `sql` del PATH."""
    propio = os.environ.get("SQLCL_BIN", "").strip()
    if propio:
        return propio if Path(propio).is_file() else None
    return shutil.which("sql") or shutil.which("sql.exe") or shutil.which("sql.cmd")


def con_crlf(carpeta: Path) -> list[Path]:
    return [p for p in sorted(carpeta.rglob("*.apx")) if b"\r\n" in p.read_bytes()]


def main() -> int:
    args = [a for a in sys.argv[1:] if a != "--lf"]
    pasar_a_lf = "--lf" in sys.argv[1:]
    if len(args) != 1:
        print(__doc__.splitlines()[2].strip(), file=sys.stderr)
        return 2
    carpeta = Path(args[0])
    if not carpeta.is_dir():
        print(f"No existe la carpeta de la aplicación: {carpeta}", file=sys.stderr)
        return 2
    if not (carpeta / "application.apx").is_file():
        print(f"{carpeta} no parece una aplicación APEXlang: falta application.apx", file=sys.stderr)
        return 2
    ruta = carpeta.resolve().as_posix()   # SQLcl acepta / también en Windows; así no hay barras invertidas
    if any(c in ruta for c in PROHIBIDOS):
        print("La ruta tiene caracteres que SQLcl no admite en la orden (comillas o saltos de línea).", file=sys.stderr)
        return 2
    orden = sqlcl()
    if not orden:
        print("No encuentro SQLcl: define SQLCL_BIN con la ruta del ejecutable o añade `sql` al PATH (26.1.2 o posterior).",
              file=sys.stderr)
        return 2
    crlf = con_crlf(carpeta)
    if crlf and pasar_a_lf:
        for p in crlf:
            p.write_bytes(p.read_bytes().replace(b"\r\n", b"\n"))
        print(f"Pasados a LF: {len(crlf)} archivo(s) .apx.")
    elif crlf:
        print("SQLcl rechaza los .apx con saltos CRLF. Tienen CRLF:", file=sys.stderr)
        for p in crlf[:20]:
            print(f"  {p.relative_to(carpeta).as_posix()}", file=sys.stderr)
        print("Vuelve a lanzar con --lf para pasarlos a LF.", file=sys.stderr)
        return 1
    faltan = [f for f in PARA_IMPORTAR if not (carpeta / f).exists()]
    if faltan:
        print(f"Aviso: faltan {', '.join(faltan)}. Valida, pero el importador de App Builder fallará "
              "(«Error processing computation»): cópialos de la aplicación de ejemplo de las skills.", file=sys.stderr)
    entrada = f'apex validate -input "{ruta}"\nexit\n'
    try:
        entorno = dict(os.environ)
        entorno["JAVA_TOOL_OPTIONS"] = (entorno.get("JAVA_TOOL_OPTIONS", "") + " " + INGLES).strip()
        r = subprocess.run([orden, "/nolog"], input=entrada, capture_output=True, text=True, env=entorno,
                           encoding="utf-8", errors="replace", timeout=600)
    except (OSError, subprocess.TimeoutExpired) as e:
        print(f"No se pudo ejecutar SQLcl: {e}", file=sys.stderr)
        return 2
    salida = (r.stdout or "") + (r.stderr or "")
    print(salida.rstrip())
    if r.returncode != 0 or not any(t in salida for t in EXITO):
        print("\nAPEXlang NO valida: corrige los errores de arriba (o justifica los avisos en la ficha).", file=sys.stderr)
        return 1
    print("\nAPEXlang valida.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
