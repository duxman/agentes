#!/usr/bin/env python3
"""Puerta de TDD: rojo antes de implementar, verde después, con las pruebas intactas entre medias.

    py -3 tools/tdd.py rojo  <documento-de-tareas> T-03 --revision hecha --pruebas tests/test_x.py [más…] -- <orden de pruebas>
    py -3 tools/tdd.py verde <documento-de-tareas> T-03 -- <orden de pruebas>
    py -3 tools/tdd.py estado <documento-de-tareas> T-03

rojo  → lo ejecuta el Probador tras escribir las pruebas y tras la revisión previa del programador (--revision hecha, que se COMPRUEBA en el
        registro del arnés, o «no-aplica:<motivo>»; sin ella no se registra). Avisa si el fallo parece de compilación y no de aserción.
        Lo ejecuta el Probador tras escribir las pruebas. La orden debe FALLAR (las pruebas existen y la
        implementación aún no). Guarda la huella SHA-256 de cada archivo de prueba.
verde → lo ejecuta el programador tras implementar. Las pruebas deben ser las mismas que en el rojo (misma
        huella) y la orden debe PASAR.
El registro queda en doc/pruebas/unitarias/<documento>/T-03.json, junto al documento de tareas, y
check_tareas.py lo exige para dar una tarea con «Pruebas: tdd» por «hecha».
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

# Windows: con la salida en una tubería Python usa cp1252 y un «→» rompe el script; se fuerza UTF-8, como en guardia.py.
for _flujo in (sys.stdout, sys.stderr):
    try:
        _flujo.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError, OSError):
        pass

COMPILACION = re.compile(r"ModuleNotFoundError|ImportError|SyntaxError|cannot find symbol|COMPILATION ERROR|undefined reference|"
                         r"was not declared|PLS-00\d+|ORA-00942|error C\d{4}", re.I)
SIN_PRUEBAS = re.compile(r"collected 0 items|no tests ran|No tests found|Tests run: 0,|0 test cases|no tests to run", re.I)


def revision_registrada(documento: Path, tarea: str) -> bool:
    """¿Consta en el registro del guardián (que los agentes no pueden escribir) una entrega aceptada del modo
    «revisar pruebas» para esta tarea?"""
    ruta = Path(os.environ.get("GUARDIA_REGISTRO") or documento.resolve().parents[2] / ".agentes" / "registro" / "guardia.jsonl")
    try:
        lineas = ruta.read_text(encoding="utf-8").splitlines()
    except OSError:
        return False
    for linea in lineas:
        try:
            d = json.loads(linea)
        except ValueError:
            continue
        if d.get("decision") == "entrega aceptada" and d.get("modo") == "revisar pruebas" and d.get("tarea") == tarea:
            return True
    return False


def registro(documento: Path, tarea: str) -> Path:
    raiz_doc = documento.resolve().parent.parent  # doc/tareas/x.md → doc/
    return raiz_doc / "pruebas" / "unitarias" / documento.stem / f"{tarea}.json"


def huella(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def ejecutar(orden: list[str]) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(orden, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=1800)
    except FileNotFoundError as e:
        print(f"No se encuentra el programa de la orden: {e}", file=sys.stderr)
        raise SystemExit(2)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("paso", choices=["rojo", "verde", "estado"])
    ap.add_argument("documento", type=Path)
    ap.add_argument("tarea")
    ap.add_argument("--revision", default="", help="solo en rojo: «hecha» (revisión previa del programador) o «no-aplica:<motivo>»")
    ap.add_argument("--pruebas", nargs="+", type=Path, default=[], help="archivos de prueba de la tarea (solo en rojo)")
    if "--" in sys.argv:
        i = sys.argv.index("--")
        a, orden = ap.parse_args(sys.argv[1:i]), sys.argv[i + 1:]
    else:
        a, orden = ap.parse_args(), []
    if not re.fullmatch(r"T-\d+", a.tarea):
        ap.error("la tarea debe ser T-n")
    if not a.documento.is_file():
        ap.error(f"no existe el documento {a.documento}")
    reg = registro(a.documento, a.tarea)
    datos = json.loads(reg.read_text(encoding="utf-8")) if reg.is_file() else {"tarea": a.tarea, "documento": a.documento.as_posix()}
    ahora = dt.datetime.now().isoformat(timespec="seconds")

    if a.paso == "estado":
        print(json.dumps(datos, ensure_ascii=False, indent=2))
        return 0
    if not orden:
        ap.error("falta la orden de pruebas tras «--»")

    if a.paso == "rojo":
        if not a.pruebas:
            ap.error("en rojo hay que indicar los archivos de prueba con --pruebas")
        if not (a.revision == "hecha" or (a.revision.startswith("no-aplica:") and a.revision[10:].strip())):
            print("ROJO NO VÁLIDO: falta la revisión previa de las pruebas por el programador (modo «revisar pruebas»). "
                  "Pasa --revision hecha, o --revision \"no-aplica:<motivo>\".")
            return 1
        if a.revision == "hecha" and not revision_registrada(a.documento, a.tarea):
            print(f"ROJO NO VÁLIDO: en el registro del arnés no consta la revisión previa de {a.tarea} (entrega aceptada en modo "
                  "«revisar pruebas» con «tarea»: \"" + a.tarea + "\"). El Orquestador debe encargarla; no basta con declararla.")
            return 1
        faltan = [p for p in a.pruebas if not p.is_file()]
        if faltan:
            print("No existen: " + ", ".join(map(str, faltan)), file=sys.stderr)
            return 1
        r = ejecutar(orden)
        salida = r.stdout + r.stderr
        if r.returncode == 0:
            print("ROJO NO VÁLIDO: las pruebas pasan antes de implementar. O no prueban lo nuevo, o la tarea ya estaba hecha.")
            return 1
        if SIN_PRUEBAS.search(salida):
            print("ROJO NO VÁLIDO: la orden no ejecutó ninguna prueba.")
            return 1
        if COMPILACION.search(salida):
            print("AVISO: el rojo parece un fallo de compilación o importación, no de aserción. Si las firmas no existen aún, "
                  "falta el contrato de interfaz (esqueleto que compila) antes de las pruebas.")
        datos["rojo"] = {"fecha": ahora, "orden": orden, "codigo": r.returncode, "revision": a.revision,
                         "pruebas": [{"ruta": p.as_posix(), "sha256": huella(p)} for p in a.pruebas],
                         "salida": salida[-1500:]}
        datos.pop("verde", None)
        reg.parent.mkdir(parents=True, exist_ok=True)
        reg.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"ROJO registrado para {a.tarea}: las pruebas fallan (código {r.returncode}). Registro: {reg}")
        return 0

    # verde
    if "rojo" not in datos:
        print(f"No hay rojo registrado para {a.tarea}: primero el Probador escribe las pruebas y registra el rojo.")
        return 1
    cambiadas = [p["ruta"] for p in datos["rojo"]["pruebas"]
                 if not Path(p["ruta"]).is_file() or huella(Path(p["ruta"])) != p["sha256"]]
    if cambiadas:
        print("VERDE NO VÁLIDO: estas pruebas han cambiado desde el rojo: " + ", ".join(cambiadas)
              + ". Las pruebas no se tocan; si alguna es incorrecta, usa el canal «prueba».")
        return 1
    r = ejecutar(orden)
    if r.returncode != 0:
        print(f"Aún en rojo (código {r.returncode}). Sigue implementando.\n" + (r.stdout + r.stderr)[-1500:])
        return 1
    datos["verde"] = {"fecha": ahora, "orden": orden, "codigo": 0, "pruebas_intactas": True}
    reg.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"VERDE registrado para {a.tarea}: pasan las mismas pruebas del rojo. Registro: {reg}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
