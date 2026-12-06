#!/usr/bin/env python3
"""Fija con qué agente trabaja la sesión principal: lo lanzan /orquestador y /poc.

    py -3 tools/modo.py orquestador   # equipo completo
    py -3 tools/modo.py poc           # prueba de concepto
    py -3 tools/modo.py directo <agente>   # un agente directo, sin barreras de permiso (ver DIRECTO)
    py -3 tools/modo.py ver           # qué modo hay y para qué sesión

Escribe .agentes/modo.json con el modo y sin sesión. El primer hook de la sesión (tools/guardia.py sesion) lo liga a
su session_id: otra sesión vuelve a necesitar la barra. Sin modo, el guardián solo deja leer. Solo biblioteca estándar.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
MODO = Path(os.environ.get("GUARDIA_MODO") or RAIZ / ".agentes" / "modo.json")
LEER = {
    "orquestador": ["CLAUDE.md (ya cargado)", ".github/agents/orquestador.agent.md",
                    ".github/instructions/orquestacion.instructions.md", "doc/ESTADO.md (si existe)"],
    "poc": [".github/agents/poc.agent.md", ".github/instructions/poc.instructions.md", "doc/poc/ (fichas abiertas)"],
}
FIRMA = {"orquestador": "**[Orquestador]**", "poc": "**[PoC]**"}
# Agentes que pueden ir directos: la sesión es ese agente, sin Orquestador ni comité. El guardián no pregunta por las
# órdenes permitidas por su perfil; sí para lo prohibido, lo de «siempre_preguntar_todo» y las zonas protegidas.
DIRECTO = ("documentador", "ingeniero-inverso", "programador-python", "analista-funcional")


def main() -> int:
    for flujo in (sys.stdout, sys.stderr):
        try:
            flujo.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    pedido = " ".join(sys.argv[1:]).strip().lower().lstrip("/")
    if pedido == "ver":
        try:
            datos = json.loads(MODO.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            print("Sin modo. Escribe /orquestador o /poc.")
            return 0
        rol = f" ({datos.get('rol')})" if datos.get("rol") else ""
        print(f"Modo: {datos.get('modo')}{rol} · sesión: {datos.get('sesion') or 'la próxima que trabaje'} · desde {datos.get('fecha')}")
        return 0
    partes = pedido.split()
    if partes[:1] == ["directo"] and len(partes) == 2 and partes[1] in DIRECTO:
        rol = partes[1]
        MODO.parent.mkdir(parents=True, exist_ok=True)
        tmp = MODO.with_name(MODO.name + ".tmp")
        tmp.write_text(json.dumps({"modo": "directo", "rol": rol, "sesion": None,
                                   "fecha": dt.datetime.now().isoformat(timespec="seconds")}, ensure_ascii=False, indent=2)
                       + "\n", encoding="utf-8")
        os.replace(tmp, MODO)
        print(f"MODO DIRECTO ({rol}) fijado para esta sesión.")
        print(f"Lee entero: .claude/agents/{rol}.md (tu proceso; el del equipo completo no aplica).")
        print(f"Firma cada respuesta con **[Directo · {rol}]**.")
        return 0
    if pedido not in LEER:
        print("Uso: modo.py orquestador | poc | directo <agente> | ver", file=sys.stderr)
        return 2
    MODO.parent.mkdir(parents=True, exist_ok=True)
    tmp = MODO.with_name(MODO.name + ".tmp")
    tmp.write_text(json.dumps({"modo": pedido, "sesion": None,
                               "fecha": dt.datetime.now().isoformat(timespec="seconds")}, ensure_ascii=False, indent=2)
                   + "\n", encoding="utf-8")
    os.replace(tmp, MODO)
    print(f"MODO {pedido.upper()} fijado para esta sesión.")
    print("Lee entero, en este orden: " + "; ".join(LEER[pedido]) + ".")
    print(f"Firma cada respuesta con {FIRMA[pedido]}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
