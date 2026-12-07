#!/usr/bin/env python3
"""Empaqueta una aplicación APEXlang en un zip listo para App Builder > Import.

    python tools/apex_empaquetar.py apex/<alias> [--sql db/poc/a.sql db/poc/b.sql ...]

Versión 1.0.0 · 2026-11-23
Función: deja `dist/<alias>-app.zip` con la aplicación en la raíz del zip (como la espera el importador) y los
.apx en LF, y comprueba que están `application.apx`, `supporting-objects/` y `deployments/default.json`: sin los
dos últimos, el importador de App Builder 26.2 falla con «Error processing computation» aunque `apex validate`
la dé por buena (aprendido en la PoC de APEX, 2026-11-22). Con --sql, añade además `dist/<alias>-sql.zip` con
esos scripts, para SQL Workshop > SQL Scripts.

Solo lee la carpeta de la aplicación y los scripts, y solo escribe en dist/: por eso el perfil «oracle» de la
política la autoriza. No conecta a ninguna base de datos ni importa nada: importar es desplegar y lo hace el usuario.
Sale con 0 si deja los zips, 1 si falta algo para importar y 2 si los argumentos o rutas no valen.
Solo biblioteca estándar.
"""
from __future__ import annotations

import sys
import zipfile
from pathlib import Path

NECESARIOS = ("application.apx", "supporting-objects", "deployments/default.json")
TEXTO = {".apx", ".json", ".sql", ".js", ".css", ".html", ".txt", ".md"}


def dentro(p: Path, raiz: Path) -> bool:
    try:
        p.resolve().relative_to(raiz.resolve())
        return True
    except ValueError:
        return False


def contenido(p: Path) -> bytes:
    datos = p.read_bytes()
    return datos.replace(b"\r\n", b"\n") if p.suffix.lower() in TEXTO else datos


def main() -> int:
    args = sys.argv[1:]
    sqls: list[str] = []
    if "--sql" in args:
        i = args.index("--sql")
        args, sqls = args[:i], args[i + 1:]
    if len(args) != 1:
        print(__doc__.splitlines()[2].strip(), file=sys.stderr)
        return 2
    raiz = Path.cwd()
    app = Path(args[0])
    if not app.is_dir() or not dentro(app, raiz):
        print(f"No existe la carpeta de la aplicación dentro del repositorio: {app}", file=sys.stderr)
        return 2
    scripts = [Path(s) for s in sqls]
    malos = [s for s in scripts if not s.is_file() or not dentro(s, raiz) or s.suffix.lower() != ".sql"]
    if malos:
        print(f"Scripts que no existen, no son .sql o están fuera del repositorio: {', '.join(map(str, malos))}",
              file=sys.stderr)
        return 2
    faltan = [f for f in NECESARIOS if not (app / f).exists()]
    if faltan:
        print(f"Falta {', '.join(faltan)}: el importador de App Builder fallará («Error processing computation»). "
              "Cópialos de la aplicación de ejemplo de las skills de la misma versión de APEX.", file=sys.stderr)
        return 1
    dist = raiz / "dist"
    dist.mkdir(exist_ok=True)
    salida = dist / f"{app.name}-app.zip"
    archivos = [p for p in sorted(app.rglob("*")) if p.is_file()]
    with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as z:
        for p in archivos:
            z.writestr(p.relative_to(app).as_posix(), contenido(p))
    print(f"{salida.relative_to(raiz).as_posix()}: {len(archivos)} archivos, aplicación en la raíz y .apx en LF.")
    if scripts:
        salida_sql = dist / f"{app.name}-sql.zip"
        with zipfile.ZipFile(salida_sql, "w", zipfile.ZIP_DEFLATED) as z:
            for s in scripts:
                z.writestr(s.name, contenido(s))
        print(f"{salida_sql.relative_to(raiz).as_posix()}: {len(scripts)} scripts, en el orden en que se dieron.")
    print("Importar es desplegar: lo hace el usuario en un espacio de trabajo de desarrollo.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
