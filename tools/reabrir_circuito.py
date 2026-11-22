#!/usr/bin/env python3
"""Reabre un circuito cortado por entregas que incumplían el contrato (lo ejecuta el USUARIO).

    py -3 tools/reabrir_circuito.py --rol orquestador --destino faseador --referencia T-03

Añade al registro del guardián el evento «circuito reabierto»: la cuenta de rechazos seguidos vuelve a cero.
El arnés siempre pregunta antes de ejecutarlo. Solo biblioteca estándar.
"""
import argparse
import datetime as dt
import json
import os
from pathlib import Path
import sys

# Windows: con la salida en una tubería Python usa cp1252 y un «→» rompe el script; se fuerza UTF-8, como en guardia.py.
for _flujo in (sys.stdout, sys.stderr):
    try:
        _flujo.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError, OSError):
        pass

RAIZ = Path(__file__).resolve().parents[1]
REGISTRO = Path(os.environ.get("GUARDIA_REGISTRO") or RAIZ / ".agentes" / "registro" / "guardia.jsonl")

ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
ap.add_argument("--rol", required=True, help="rol que delegó (casi siempre orquestador)")
ap.add_argument("--destino", required=True)
ap.add_argument("--referencia", default="-")
a = ap.parse_args()
REGISTRO.parent.mkdir(parents=True, exist_ok=True)
with REGISTRO.open("a", encoding="utf-8") as f:
    f.write(json.dumps({"fecha": dt.datetime.now().isoformat(timespec="seconds"), "rol": a.rol, "evento": "post",
                        "decision": "circuito reabierto", "objetivo": a.destino, "referencia": a.referencia}, ensure_ascii=False) + "\n")
print(f"Circuito reabierto: {a.rol} → {a.destino} ({a.referencia}).")
