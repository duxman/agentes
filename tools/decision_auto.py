#!/usr/bin/env python3
"""Registro de las decisiones que el equipo resuelve solo con la escalera de desacuerdos.

Dos carriles según lo que se decide:
  · SÍNCRONO (arquitectura, dependencias, seguridad, irreversible): queda «pendiente-ratificacion» y NO se
    aplica hasta que el usuario la ratifica.
  · ASÍNCRONO (implementación, estilo, pruebas, otra): se aplica, queda «automatica» y se presenta al usuario
    al cerrar la fase, para que ratifique o vete.
El registro es doc/decisiones-auto.jsonl: solo se añade (cada cambio es un evento nuevo). Cerrar una fase
(tools/gestor_tareas.py fase … --estado cerrada) se rechaza mientras haya decisiones sin presentar o sin ratificar.

    py -3 tools/decision_auto.py registrar --rol orquestador --fase F1 --categoria arquitectura \\
        --conflicto "…" --regla "criterio que decidió" --decision "…" --alternativa "…" [--sustituye D-003]
    py -3 tools/decision_auto.py resumen   --rol orquestador --fase F1      # presenta y marca las asíncronas
    py -3 tools/decision_auto.py ratificar --rol orquestador D-004          # solo tras decirlo el usuario
    py -3 tools/decision_auto.py vetar     --rol orquestador D-004 --motivo "…"
    py -3 tools/decision_auto.py listar [--fase F1]

Solo biblioteca estándar. Códigos: 0 hecho · 1 rechazado · 2 uso.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

SINCRONAS = {"arquitectura", "dependencias", "seguridad", "irreversible"}
ASINCRONAS = {"implementacion", "estilo", "pruebas", "otra"}
ARCHIVO = Path("doc") / "decisiones-auto.jsonl"
PENDIENTES = {"pendiente-ratificacion", "automatica", "vetada"}  # impiden cerrar la fase


def leer(ruta: Path) -> list[dict]:
    if not ruta.is_file():
        return []
    out = []
    for n, linea in enumerate(ruta.read_text(encoding="utf-8").splitlines(), 1):
        if linea.strip():
            try:
                out.append(json.loads(linea))
            except ValueError as e:
                raise SystemExit(f"{ruta}:{n} no es JSON ({e})")
    return out


def estado_actual(eventos: list[dict]) -> dict[str, dict]:
    """Pliega los eventos: devuelve cada decisión con su estado vigente."""
    decisiones: dict[str, dict] = {}
    for e in eventos:
        if "evento" not in e:
            decisiones[e["id"]] = dict(e)
        elif e["id"] in decisiones:
            d = decisiones[e["id"]]
            d["estado"] = {"ratificada": "ratificada", "vetada": "vetada", "presentada": "presentada",
                           "sustituida": "sustituida"}[e["evento"]]
            if e.get("motivo"):
                d["motivo"] = e["motivo"]
    return decisiones


def pendientes_de_fase(ruta: Path, fase: str) -> list[dict]:
    return [d for d in estado_actual(leer(ruta)).values() if d.get("fase") == fase and d.get("estado") in PENDIENTES]


def anadir(ruta: Path, registro: dict) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("a", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")


def ahora() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="minutes")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--archivo", type=Path, default=ARCHIVO)
    sub = ap.add_subparsers(dest="orden", required=True)
    r = sub.add_parser("registrar")
    for k in ("fase", "categoria", "conflicto", "regla", "decision", "alternativa"):
        r.add_argument(f"--{k}", required=True)
    r.add_argument("--sustituye", default="")
    for nombre in ("registrar", "resumen", "ratificar", "vetar"):
        p = sub.choices[nombre] if nombre in sub.choices else sub.add_parser(nombre)
        p.add_argument("--rol", required=True)
    sub.choices["resumen"].add_argument("--fase", required=True)
    for nombre in ("ratificar", "vetar"):
        sub.choices[nombre].add_argument("id")
    sub.choices["vetar"].add_argument("--motivo", required=True)
    li = sub.add_parser("listar")
    li.add_argument("--fase", default="")
    a = ap.parse_args()

    def rechazar(msg: str) -> int:
        print(f"RECHAZADO: {msg}", file=sys.stderr)
        return 1

    if a.orden != "listar" and a.rol != "orquestador":
        return rechazar("las decisiones automáticas las gestiona el Orquestador")
    eventos = leer(a.archivo)
    decisiones = estado_actual(eventos)

    if a.orden == "listar":
        for d in decisiones.values():
            if not a.fase or d.get("fase") == a.fase:
                print(f"{d['id']} · {d['fase']} · {d['categoria']} · {d['estado']} · {d['decision']}")
        return 0

    if a.orden == "registrar":
        cat = a.categoria.lower()
        if cat not in SINCRONAS | ASINCRONAS:
            return rechazar(f"categoría «{a.categoria}» no válida ({', '.join(sorted(SINCRONAS | ASINCRONAS))})")
        if a.sustituye and a.sustituye not in decisiones:
            return rechazar(f"no existe {a.sustituye}")
        nuevo_id = f"D-{len(decisiones) + 1:03d}"
        sincrona = cat in SINCRONAS
        anadir(a.archivo, {"id": nuevo_id, "fecha": ahora(), "fase": a.fase, "categoria": cat, "conflicto": a.conflicto,
                           "regla": a.regla, "decision": a.decision, "alternativa": a.alternativa,
                           "carril": "sincrono" if sincrona else "asincrono",
                           "estado": "pendiente-ratificacion" if sincrona else "automatica",
                           **({"sustituye": a.sustituye} if a.sustituye else {})})
        if a.sustituye:
            anadir(a.archivo, {"id": a.sustituye, "evento": "sustituida", "fecha": ahora()})
        if sincrona:
            print(f"{nuevo_id} registrada en carril SÍNCRONO ({cat}): NO la apliques. Presenta la decisión al usuario y, "
                  f"si la ratifica, ejecuta «ratificar {nuevo_id}».")
        else:
            print(f"{nuevo_id} registrada en carril asíncrono ({cat}): se aplica y se presenta al cerrar la fase.")
        return 0

    if a.orden in {"ratificar", "vetar"}:
        d = decisiones.get(a.id)
        if not d:
            return rechazar(f"no existe {a.id}")
        anadir(a.archivo, {"id": a.id, "evento": "ratificada" if a.orden == "ratificar" else "vetada", "fecha": ahora(),
                           **({"motivo": a.motivo} if a.orden == "vetar" else {})})
        if a.orden == "vetar":
            print(f"{a.id} vetada: deshaz lo aplicado y vuelve a resolver con «registrar --sustituye {a.id}». La fase no se cierra hasta entonces.")
        else:
            print(f"{a.id} ratificada.")
        return 0

    # resumen
    de_fase = [d for d in decisiones.values() if d.get("fase") == a.fase]
    auto = [d for d in de_fase if d["estado"] == "automatica"]
    por_ratificar = [d for d in de_fase if d["estado"] == "pendiente-ratificacion"]
    vetadas = [d for d in de_fase if d["estado"] == "vetada"]
    if not (auto or por_ratificar or vetadas):
        print(f"Fase {a.fase}: sin decisiones automáticas pendientes.")
        return 0
    print(f"Fase {a.fase}: el sistema resolvió {len(de_fase)} desacuerdo(s) con la escalera. ¿Ratificas o vetas alguno?\n")
    for d in por_ratificar + auto + vetadas:
        print(f"- {d['id']} [{d['categoria']} · {d['estado']}] {d['decision']} (regla: {d['regla']}; descartada: {d['alternativa']})")
    for d in auto:
        anadir(a.archivo, {"id": d["id"], "evento": "presentada", "fecha": ahora()})
    if por_ratificar or vetadas:
        print("\nLas pendientes de ratificación y las vetadas impiden cerrar la fase.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
