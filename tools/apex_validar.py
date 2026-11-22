#!/usr/bin/env python3
"""Valida una aplicación APEXlang (APEX 26.1 o posterior) con SQLcl, sin conexión a la base de datos.

    py -3 tools/apex_validar.py apex/<alias>

Versión 1.1.0 · 2026-11-22
Función: equivalente para Windows (cmd, sin bash) del script oficial
`apexlang-compile/scripts/validate-apex-app.sh` de las skills de Oracle. Arranca SQLcl con /nolog, ejecuta
`apex validate -input "<carpeta>"` y da la validación por buena solo si SQLcl escribe «Validation successful»
(SQLcl puede informar de errores de APEXlang y aun así salir con 0).
SQLcl se arranca siempre en inglés (-Duser.language=en): con Windows en español sus mensajes salen traducidos y
«Validation successful» no aparecería aunque la aplicación valide.

SQLcl: la variable de entorno SQLCL_BIN con la ruta del ejecutable o, si no está, `sql` del PATH (26.1.2 o posterior).
No conecta a ninguna base de datos ni cambia nada: por eso el perfil «oracle» de la política la autoriza.
Sale con 0 si valida, 1 si hay errores de APEXlang y 2 si falta algo (argumento, carpeta o SQLcl).
Solo biblioteca estándar.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

EXITO = "Validation successful"
INGLES = "-Duser.language=en -Duser.country=US"   # el texto de EXITO solo sale así
PROHIBIDOS = ('"', "\\", "\n", "\r")   # cerrarían la cadena o abrirían otra orden de SQLcl


def sqlcl() -> str | None:
    """Devuelve la orden de SQLcl: SQLCL_BIN si existe, si no `sql` del PATH."""
    propio = os.environ.get("SQLCL_BIN", "").strip()
    if propio:
        return propio if Path(propio).is_file() else None
    return shutil.which("sql") or shutil.which("sql.exe") or shutil.which("sql.cmd")


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__.splitlines()[2].strip(), file=sys.stderr)
        return 2
    carpeta = Path(sys.argv[1])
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
    if r.returncode != 0 or EXITO not in salida:
        print("\nAPEXlang NO valida: corrige los errores de arriba (o justifica los avisos en la ficha).", file=sys.stderr)
        return 1
    print("\nAPEXlang valida.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
