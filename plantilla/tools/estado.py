#!/usr/bin/env python3
"""Genera doc/ESTADO.md: en una página, dónde está el trabajo y por dónde seguir.

Lee los documentos de tareas (doc/tareas/), los manuales (doc/usuario/), los documentos de
diseño (doc/diseno/) y los informes de pruebas (doc/pruebas/). No guarda nada propio: todo
sale de esos documentos, así que se puede regenerar siempre.

    python tools/estado.py                 # escribe doc/ESTADO.md
    python tools/estado.py --doc otra/doc  # otra carpeta de documentación
    python tools/estado.py --mostrar       # además lo imprime
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_tareas as ct  # noqa: E402

# Windows: con la salida en una tubería Python usa cp1252 y un «→» rompe el script; se fuerza UTF-8, como en el resto de herramientas.
for _flujo in (sys.stdout, sys.stderr):
    try:
        _flujo.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError, OSError):
        pass


def campo(cabecera: str, nombre: str) -> str:
    m = re.search(rf"\*\*{re.escape(nombre)}:\*\*\s*(.*)", cabecera)
    return m.group(1).strip() if m else ""


def titulo(texto: str) -> str:
    m = re.search(r"^#\s+(.+)$", texto, re.M)
    return m.group(1).strip() if m else "?"


def ultimo_hito(sec: dict) -> tuple[str, str]:
    lineas = sec.get("bitácora", [])
    idx = [i for i, l in enumerate(lineas) if l.startswith("### ")]
    if not idx:
        return "", ""
    i = idx[-1]
    cuerpo = lineas[i + 1:]
    sig = next((re.sub(r"^- \*\*Siguiente:\*\*\s*", "", l).strip() for l in cuerpo
                if l.startswith("- **Siguiente:**")), "")
    return lineas[i][4:].strip(), sig


def resumen_tareas(ruta: Path, base: Path) -> dict:
    try:
        texto = ruta.read_text(encoding="utf-8-sig")
    except (UnicodeDecodeError, OSError) as e:
        return {"ruta": ruta.relative_to(base).as_posix(), "titulo": ruta.name, "estado": "ilegible",
                "fases": [], "actual": None, "marcha": [], "siguiente": [], "bloqueadas": [], "hito": "",
                "hito_siguiente": "", "errores": 1, "proxima_entrega": None, "ilegible": str(e)[:120]}
    sec = ct.secciones(texto)
    inf = ct.Informe()
    tareas, orden = ct.validar(texto, inf)
    fases = [f for f in ct.tabla(sec.get("fases", [])) if f.get("Fase")]
    marcha, listas, bloqueadas = ct.ejecutables(tareas, orden)
    filas = []
    actual = None
    for f in fases:
        nombre = f["Fase"]
        de_fase = [t for t in tareas.values() if t["fase"] == nombre and t["estado"] != "descartada"]
        hechas = sum(1 for t in de_fase if t["estado"] == "hecha")
        estado = f.get("Estado", "").strip().lower()
        ent = "sí" if f.get("Entregable", "").strip().lower() in {"sí", "si"} else "no"
        filas.append((nombre, f.get("Objetivo", ""), f"{hechas}/{len(de_fase)}", ent, estado))
        if actual is None and estado != "cerrada":
            actual = (nombre, f.get("Objetivo", ""), hechas, len(de_fase))
    hito, sig = ultimo_hito(sec)
    abiertas = [f for f in filas if f[4] != "cerrada"]
    proxima = next(((i, f) for i, f in enumerate(abiertas) if f[3] == "sí"), None)
    return {"ruta": ruta.relative_to(base).as_posix(), "titulo": titulo(texto),
            "estado": campo("\n".join(sec["_cabecera"]), "Estado del documento"),
            "fases": filas, "actual": actual, "marcha": [(t, tareas[t]) for t in marcha],
            "siguiente": [(t, tareas[t]) for t in listas[:1]], "bloqueadas": [(t, tareas[t]) for t in bloqueadas],
            "hito": hito, "hito_siguiente": sig, "errores": len(inf.errores),
            "proxima_entrega": (proxima[1][0], proxima[0]) if proxima else None}


def ultimo_informe(doc: Path) -> dict | None:
    mejores = []
    for ruta in (doc / "pruebas").rglob("resultados-*.json"):
        if "original" in ruta.parts:  # un resultado de antes no cuenta como ejecutado hoy (.claude/formatos/adoptar.md)
            continue
        try:
            m = json.loads(ruta.read_text(encoding="utf-8")).get("meta", {})
        except (OSError, ValueError):
            continue
        mejores.append((m.get("fecha", ""), ruta, m))
    if not mejores:
        return None
    fecha, ruta, m = max(mejores, key=lambda x: x[0])
    return {"fecha": fecha, "ruta": ruta, "meta": m}


def generar(doc: Path) -> str:
    base = doc.parent
    ahora = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    l = [f"<!-- GENERADO por tools/estado.py el {ahora}. No editar: se regenera desde los documentos. -->", "",
         "# Estado del proyecto", ""]
    docs = sorted((doc / "tareas").glob("*.md")) if (doc / "tareas").is_dir() else []
    resumenes = [resumen_tareas(p, base) for p in docs]
    abiertos = [r for r in resumenes if r["estado"].lower() != "cerrado"]
    cerrados = [r for r in resumenes if r["estado"].lower() == "cerrado"]

    l += ["## Dónde estamos", ""]
    if not abiertos:
        l += ["No hay ningún documento de tareas en curso.", ""]
    for r in abiertos:
        l += [f"### {r['titulo']}", "", f"- **Documento:** `{r['ruta']}` · {r['estado'] or '?'}"]
        if r["actual"]:
            n, obj, h, tot = r["actual"]
            l.append(f"- **Fase actual:** {n} · {obj} ({h} de {tot} tareas hechas)")
        else:
            l.append("- **Fase actual:** todas las fases cerradas")
        if r["proxima_entrega"]:
            fase, faltan = r["proxima_entrega"]
            l.append(f"- **Próxima entrega (UAT):** al cerrar {fase}" + (" — es la fase actual" if faltan == 0 else (" — antes falta 1 fase" if faltan == 1 else f" — antes faltan {faltan} fases")))
        for t, d in r["marcha"]:
            l.append(f"- **En marcha:** {t} · {d['titulo']} · {d['estado']}")
        if r["siguiente"]:
            t, d = r["siguiente"][0]
            l.append(f"- **Siguiente tarea:** {t} · {d['titulo']} · {d['rol']} · {d['nivel']}")
        elif not r["marcha"] and r["actual"]:
            l.append("- **Siguiente tarea:** ninguna ejecutable; revisa bloqueos o cierra la fase")
        for t, d in r["bloqueadas"]:
            l.append(f"- **Bloqueada:** {t} · {d['motivo']}")
        if r["hito"]:
            l.append(f"- **Último hito:** {r['hito']}" + (f" → siguiente: {r['hito_siguiente']}" if r["hito_siguiente"] else ""))
        if r.get("ilegible"):
            l.append(f"- **Atención:** no se puede leer el documento ({r['ilegible']}); guárdalo en UTF-8")
        elif r["errores"]:
            l.append(f"- **Atención:** el documento tiene {r['errores']} error(es); ejecuta `python tools/check_tareas.py {r['ruta']}`")
        l += ["", "| Fase | Objetivo | Tareas hechas | Entregable | Estado |", "|---|---|---|---|---|"]
        l += [f"| {n} | {o} | {h} | {ent} | {e} |" for n, o, h, ent, e in r["fases"]] + [""]

    inf = ultimo_informe(doc)
    l += ["## Última prueba funcional", ""]
    if inf:
        m = inf["meta"]
        ambito = (f"hasta {m['hasta_fase']}" if m.get("hasta_fase") else "plan completo") + f" · nivel {m.get('nivel', 'entrega')}"
        l += [f"{m.get('suite', '?')} · {inf['fecha']} · {ambito} · **{m.get('veredicto', '?')}** · "
              f"`{inf['ruta'].relative_to(base).as_posix()}`", ""]
    else:
        l += ["Ninguna todavía.", ""]

    # original/: documentos de antes, guardados tal como llegaron (.claude/formatos/adoptar.md); no cuentan como estado
    manuales = sorted(p for p in (doc / "usuario").rglob("*.md") if "original" not in p.parts) if (doc / "usuario").is_dir() else []
    if manuales:
        l += ["## Manuales de usuario", "", "| Manual | Cubre | Versión | Estado |", "|---|---|---|---|"]
        for p in manuales:
            t = p.read_text(encoding="utf-8-sig", errors="replace")
            l.append(f"| `{p.relative_to(base).as_posix()}` | {campo(t, 'Cubre') or '—'} | "
                     f"{campo(t, 'Versión documentada') or '—'} | {campo(t, 'Estado') or '—'} |")
        l.append("")

    disenos = sorted(p for p in (doc / "diseno").rglob("*.md") if "original" not in p.parts) if (doc / "diseno").is_dir() else []
    if disenos:
        l += ["## Diseño de código existente", "", "| Documento | Estado | Módulos entendidos | Preguntas sin responder |",
              "|---|---|---|---|"]
        for p in disenos:
            t = p.read_text(encoding="utf-8-sig", errors="replace")
            sec = ct.secciones(t)
            mods = ct.tabla(sec.get("módulos", []))
            ok = sum(1 for m in mods if m.get("Cobertura", "").strip("` ").lower() in {"entendido", "confirmado"})
            preg = sum(1 for q in ct.tabla(sec.get("preguntas abiertas", [])) if q.get("Respuesta", "").strip() in {"", "—", "-"})
            l.append(f"| `{p.relative_to(base).as_posix()}` | {campo(t, 'Estado') or '—'} | {ok} de {len(mods)} | {preg} |")
        l.append("")

    if cerrados:
        l += ["## Cerrados", ""] + [f"- {r['titulo']} · `{r['ruta']}`" + (f" · {r['hito']}" if r["hito"] else "") for r in cerrados] + [""]
    return "\n".join(l)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--doc", type=Path, default=Path("doc"), help="carpeta de documentación (por defecto, doc)")
    ap.add_argument("--mostrar", action="store_true")
    a = ap.parse_args()
    if not a.doc.is_dir():
        print(f"No existe la carpeta {a.doc}", file=sys.stderr)
        return 2
    texto = generar(a.doc)
    destino = a.doc / "ESTADO.md"
    destino.write_text(texto, encoding="utf-8")
    if a.mostrar:
        print(texto)
    print(f"escrito  {destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
