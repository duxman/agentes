#!/usr/bin/env python3
"""Mide los hooks del guardián en esta máquina: latencia por llamada y escrituras concurrentes del registro.

    py -3 tools/medir_hooks.py                    # 30 llamadas en serie y 8 procesos a la vez
    py -3 tools/medir_hooks.py --llamadas 100 --paralelo 16

Latencia: lanza `guardia.py <rol>` con una llamada de lectura y otra de orden, y da mediana, p95 y máximo en ms
(incluye el arranque de Python, que es lo que paga cada llamada de herramienta). Concurrencia: lanza varios
guardianes a la vez y comprueba que el registro queda con una línea JSON válida por llamada (sin mezclas ni pérdidas).
Usa un registro temporal: no toca el real. Solo biblioteca estándar.
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# Windows: con la salida en una tubería Python usa cp1252 y un «→» rompe el script; se fuerza UTF-8, como en guardia.py.
for _flujo in (sys.stdout, sys.stderr):
    try:
        _flujo.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError, OSError):
        pass

RAIZ = Path(__file__).resolve().parents[1]
GUARDIA = RAIZ / "tools" / "guardia.py"
LECTURA = {"tool_name": "Read", "tool_input": {"file_path": "README.md"}}
ORDEN = {"tool_name": "Bash", "tool_input": {"command": "py -3 tools/check_tareas.py doc/tareas/x.md"}}


def lanzar(rol: str, llamada: dict, env: dict) -> tuple[float, int]:
    t = time.perf_counter()
    r = subprocess.run([sys.executable, str(GUARDIA), rol], input=json.dumps(llamada), capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=60)
    return (time.perf_counter() - t) * 1000, r.returncode


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--llamadas", type=int, default=30)
    ap.add_argument("--paralelo", type=int, default=8)
    ap.add_argument("--rol", default="programador-python")
    a = ap.parse_args()
    reg = Path(tempfile.mkdtemp(prefix="medir-hooks-")) / "guardia.jsonl"
    env = {**os.environ, "GUARDIA_REGISTRO": str(reg)}

    tiempos = {"lectura": [], "orden": []}
    for _ in range(a.llamadas):
        for nombre, llamada in (("lectura", LECTURA), ("orden", ORDEN)):
            ms, _ = lanzar(a.rol, llamada, env)
            tiempos[nombre].append(ms)
    print(f"Latencia por llamada del guardián ({a.llamadas} de cada, Python {sys.version.split()[0]}):")
    for nombre, v in tiempos.items():
        v = sorted(v)
        print(f"  {nombre:8} mediana {statistics.median(v):6.0f} ms · p95 {v[int(len(v) * 0.95) - 1]:6.0f} ms · máximo {v[-1]:6.0f} ms")

    reg.unlink(missing_ok=True)
    with ThreadPoolExecutor(max_workers=a.paralelo) as ex:
        resultados = list(ex.map(lambda i: lanzar(a.rol, LECTURA if i % 2 else ORDEN, env), range(a.paralelo * 4)))
    lineas = reg.read_text(encoding="utf-8").splitlines() if reg.is_file() else []
    invalidas = 0
    for l in lineas:
        try:
            json.loads(l)
        except ValueError:
            invalidas += 1
    esperadas = len(resultados)
    print(f"\nConcurrencia: {esperadas} guardianes a la vez ({a.paralelo} simultáneos) → {len(lineas)} líneas en el registro, {invalidas} inválidas.")
    ok = len(lineas) == esperadas and invalidas == 0
    print("  OK: una línea válida por llamada." if ok else "  FALLO: el registro perdió o mezcló líneas; no uses subagentes en paralelo hasta resolverlo.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
