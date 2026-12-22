#!/usr/bin/env python3
"""Valida un documento de análisis funcional (doc/analisis/*.md).

    python tools/check_analisis.py doc/analisis/<…>.md
    python tools/check_analisis.py doc/analisis/<…>.md --cerrado   # además exige que esté aprobado

Comprueba: tamaño (XS, S, M, L) y las secciones que exige; requisitos funcionales con criterio de aceptación, prioridad y origen; reglas
de negocio con valor exacto; requisitos no funcionales medibles (con número); actores de los casos de
uso que existen; palabras vagas sin dato; y que un análisis «aprobado» no tenga preguntas abiertas
ni supuestos sin confirmar. En M y L: UAT por requisito; con más de 10 RF: trazabilidad completa. Y la seguridad: nivel
(L1, L2, L3 o «no aplica (firmware)») y una fila SEG-n por área, con requisito verificable y origen confirmado por el usuario.

Con --cerrado falla si el análisis no está «aprobado» (en «Modo: express» basta «cuestionado» con sus supuestos
registrados en doc/preguntas/, y avisa de lo que el usuario no ha confirmado) (sin preguntas abiertas ni supuestos sin confirmar): es lo que
comprueba el orquestador antes de pasar a diseñar o programar.

Formato y reglas: .claude/formatos/analisis.md
Sale con 1 si hay errores. Los avisos no hacen fallar.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SECCIONES = ["objetivo", "actores", "casos de uso", "requisitos funcionales", "reglas de negocio", "entradas y datos",
             "requisitos no funcionales", "seguridad", "restricciones", "fuera de alcance", "preguntas abiertas", "supuestos",
             "glosario", "cambios"]
SECCIONES_M = ["as-is y to-be", "uat", "riesgos y dependencias"]
SECCIONES_XS = ["objetivo", "requisitos funcionales", "fuera de alcance"]
TAMANOS = {"XS", "S", "M", "L"}
OBLIGATORIAS_CON_CONTENIDO = ["objetivo", "actores", "casos de uso", "requisitos funcionales", "fuera de alcance"]
ESTADOS = {"borrador", "en revisión", "cuestionado", "aprobado"}
PRIORIDADES = {"imprescindible", "importante", "deseable"}
VAGAS = r"\b(rápid[oa]s?|fácil(es)?|intuitiv[oa]s?|robust[oa]s?|suficientes?|adecuad[oa]s?|óptim[oa]s?|amigable|flexible|" \
        r"escalable|eficiente|moderno|user[- ]friendly|lo antes posible|en tiempo real|etc\.?)\b"
VACIO = {"", "—", "-", "–", "…"}
NIVELES = ("l1", "l2", "l3")
AREAS_SEGURIDAD = ["nivel", "usuarios", "autenticación", "autorización", "sesiones", "datos", "secretos", "registro",
                   "archivos", "integraciones", "límites", "entornos"]
ORIGEN_NO_VALE = re.compile(r"^(por )?defecto$|^analista$|^asumido$|^supuesto$", re.I)


def revisar_seguridad(sec: dict[str, list[str]], nivel: str, errores: list[str], empresa: bool = False) -> int:
    """Nivel de seguridad y sección «Seguridad» (seguridad-minimos.md). Devuelve cuántos SEG hay."""
    if nivel.startswith("no aplica"):
        if "firmware" not in nivel:
            errores.append("«Nivel de seguridad: no aplica» solo vale para firmware: escribe «no aplica (firmware)»")
        return 0
    if nivel[:2] not in NIVELES:
        errores.append("La cabecera no indica «Nivel de seguridad» (L1, L2, L3 o no aplica (firmware))")
        return 0
    filas = tabla(sec.get("seguridad", []))
    if not filas:
        errores.append("«Seguridad» no tiene filas SEG-n: el nivel se pregunta siempre (seguridad-minimos.md)")
        return 0
    # «Aislamiento de datos» solo con «Acceso de empresa: sí» (acceso-empresa.md, solo bajo petición)
    for a in AREAS_SEGURIDAD + (["aislamiento"] if empresa else []):
        if not any(f.get("Área", "").strip().lower().startswith(a) for f in filas):
            errores.append(f"«Seguridad» no cubre el área «{a}»")
    for f in filas:
        sid = f.get("ID", "?")
        if not re.fullmatch(r"SEG-\d+", sid):
            errores.append(f"Fila de seguridad con ID no válido «{sid}» (se espera SEG-n)")
        decision = f.get("Decisión", "").strip()
        origen = f.get("Origen", "").strip()
        if decision in VACIO:
            errores.append(f"{sid}: sin decisión")
        if f.get("Requisito verificable", "").strip() in VACIO:
            errores.append(f"{sid}: sin requisito verificable")
        if origen in VACIO or ORIGEN_NO_VALE.match(origen):
            errores.append(f"{sid}: el origen «{origen or '—'}» no vale: lo confirma el usuario o es una pregunta abierta")
        if decision.lower().startswith("no aplica") and "usuario" not in origen.lower():
            errores.append(f"{sid}: un «no aplica» solo vale si lo dice el usuario")
        if f.get("Área", "").strip().lower().startswith("nivel") and not decision.lower().startswith(nivel[:2]):
            errores.append(f"{sid}: el nivel de la fila ({decision}) no coincide con la cabecera ({nivel[:2].upper()})")
    return len(filas)


def leer_texto(ruta: Path) -> str:
    try:
        return ruta.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as e:
        print(f"{ruta} no es texto UTF-8 (byte no válido en la posición {e.start}). Guárdalo en UTF-8.", file=sys.stderr)
        raise SystemExit(2)
    except OSError as e:
        print(f"No se puede leer {ruta}: {e.strerror or e}", file=sys.stderr)
        raise SystemExit(2)


def secciones(texto: str) -> dict[str, list[str]]:
    out, actual = {"_cabecera": []}, "_cabecera"
    for linea in texto.splitlines():
        if linea.startswith("## "):
            actual = linea[3:].strip().lower()
            out[actual] = []
        else:
            out[actual].append(linea)
    return out


def tabla(lineas: list[str]) -> list[dict[str, str]]:
    filas = [l.strip() for l in lineas if l.strip().startswith("|")]
    if len(filas) < 2:
        return []
    celdas = lambda l: [c.strip() for c in l.strip().strip("|").split("|")]
    cab = celdas(filas[0])
    out = []
    for f in filas[1:]:
        c = celdas(f)
        if all(re.fullmatch(r":?-{2,}:?", x) for x in c if x):
            continue
        out.append(dict(zip(cab, c + [""] * (len(cab) - len(c)))))
    return out


def preguntas_express(ruta: Path) -> list[dict[str, str]]:
    """Filas del documento de preguntas de este análisis (doc/preguntas/<mismo nombre>.md), si existe."""
    destino = ruta.resolve().parent.parent / "preguntas" / ruta.name
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import check_preguntas
        return check_preguntas.leer(destino)
    except (ImportError, OSError):
        return []


def main() -> int:
    cerrado = "--cerrado" in sys.argv[1:]
    argumentos = [a for a in sys.argv[1:] if a != "--cerrado"]
    if len(argumentos) != 1:
        print(__doc__)
        return 2
    ruta = Path(argumentos[0])
    if not ruta.is_file():
        print(f"No existe {ruta}", file=sys.stderr)
        return 2
    sec = secciones(leer_texto(ruta))
    errores, avisos = [], []
    cab = "\n".join(sec["_cabecera"])
    mt = re.search(r"\*\*Tamaño:\*\*\s*(\w+)", cab)
    tamano = mt.group(1).strip().upper() if mt else ""
    if tamano not in TAMANOS:
        avisos.append("La cabecera no indica «Tamaño» (XS, S, M o L): se trata como S" if not tamano
                      else f"Tamaño «{tamano}» no válido (XS, S, M o L): se trata como S")
        tamano = "S"
    requeridas = SECCIONES_XS if tamano == "XS" else SECCIONES + (SECCIONES_M if tamano in {"M", "L"} else [])
    for s in requeridas:
        if s not in sec:
            errores.append(f"Falta la sección «## {s[0].upper() + s[1:]}» (tamaño {tamano})")
        elif s in OBLIGATORIAS_CON_CONTENIDO and not "".join(sec[s]).strip():
            errores.append(f"«{s}» está vacía")
    m = re.search(r"\*\*Estado:\*\*\s*(.+)", cab)
    estado = m.group(1).strip().lower() if m else ""
    if estado not in ESTADOS:
        errores.append("La cabecera no indica un «Estado» válido (" + ", ".join(sorted(ESTADOS)) + ")")

    mn = re.search(r"\*\*Nivel de seguridad:\*\*\s*(.+)", "\n".join(sec["_cabecera"]))
    me = re.search(r"\*\*Acceso de empresa:\*\*\s*(\S+)", "\n".join(sec["_cabecera"]))
    empresa = bool(me) and me.group(1).strip().lower().startswith(("sí", "si"))
    nseg = revisar_seguridad(sec, mn.group(1).strip().lower() if mn else "", errores, empresa)

    actores = {a.get("ID", "") for a in tabla(sec.get("actores", []))}
    for c in tabla(sec.get("casos de uso", [])):
        for a in re.findall(r"AT-\d+", c.get("Actor", "")):
            if a not in actores:
                errores.append(f"{c.get('ID', '?')}: el actor {a} no está en «Actores»")
        if c.get("Flujo principal", "").strip() in VACIO:
            errores.append(f"{c.get('ID', '?')}: sin flujo principal")

    rfs = tabla(sec.get("requisitos funcionales", []))
    if not rfs:
        errores.append("No hay requisitos funcionales")
    for r in rfs:
        rid = r.get("ID", "?")
        if not re.fullmatch(r"RF-\d+", rid):
            errores.append(f"Requisito con ID no válido «{rid}» (se espera RF-n)")
        if r.get("Criterio de aceptación", "").strip() in VACIO:
            errores.append(f"{rid}: sin criterio de aceptación comprobable")
        if r.get("Prioridad", "").strip().lower() not in PRIORIDADES:
            errores.append(f"{rid}: prioridad no válida ({', '.join(sorted(PRIORIDADES))})")
        if r.get("Origen", "").strip() in VACIO:
            errores.append(f"{rid}: sin origen (no se inventan requisitos)")

    ids_rf = {r.get("ID", "") for r in rfs}
    uats = tabla(sec.get("uat", []))
    for u in uats:
        if u.get("RF", "").strip() not in ids_rf:
            errores.append(f"{u.get('ID', '?')}: el RF «{u.get('RF', '')}» no existe")
        if u.get("Resultado en fallo", "").strip() in VACIO:
            avisos.append(f"{u.get('ID', '?')}: sin «Resultado en fallo» (el Probador lo usa para los casos negativos)")
    if tamano in {"M", "L"}:
        con_uat = {u.get("RF", "").strip() for u in uats}
        for r in rfs:
            if r.get("Prioridad", "").strip().lower() in {"imprescindible", "importante"} and r.get("ID", "") not in con_uat:
                errores.append(f"{r.get('ID', '?')}: sin UAT (tamaño {tamano})")
    if len(rfs) > 10:
        trazados = {t.get("RF", "").strip() for t in tabla(sec.get("trazabilidad", []))}
        for rid in sorted(ids_rf - trazados):
            errores.append(f"{rid}: falta en «Trazabilidad» (más de 10 RF)")
        if tamano in {"XS", "S"}:
            avisos.append(f"{len(rfs)} RF son demasiados para tamaño {tamano}: sube a M")
    elif tamano == "XS" and len(rfs) > 3:
        avisos.append(f"{len(rfs)} RF son demasiados para tamaño XS: sube a S")
    elif tamano == "M" and len(rfs) < 11 and rfs:
        avisos.append(f"{len(rfs)} RF son pocos para tamaño M (11 a 25): ¿S?")

    for r in tabla(sec.get("reglas de negocio", [])):
        for rf in re.findall(r"RF-\d+", r.get("RF asociados", "")):
            if rf not in ids_rf:
                errores.append(f"{r.get('ID', '?')}: el RF asociado {rf} no existe")
        if r.get("Valor exacto y límite", "").strip() in VACIO:
            errores.append(f"{r.get('ID', '?')}: sin valor exacto ni límite")
        if r.get("Origen", "").strip() in VACIO:
            errores.append(f"{r.get('ID', '?')}: sin origen")

    for r in tabla(sec.get("requisitos no funcionales", [])):
        if not re.search(r"\d", r.get("Requisito medible", "")):
            errores.append(f"{r.get('ID', '?')}: no es medible (le falta un número con su unidad)")
        if r.get("Origen", "").strip() in VACIO:
            errores.append(f"{r.get('ID', '?')}: sin origen")

    for d in tabla(sec.get("entradas y datos", [])):
        if d.get("Válido", "").strip() in VACIO:
            errores.append(f"{d.get('ID', '?')}: no dice qué es un valor válido")

    vagas = set()
    for s in ["objetivo", "requisitos funcionales", "reglas de negocio", "requisitos no funcionales", "casos de uso", "seguridad"]:
        for linea in sec.get(s, []):
            for m2 in re.finditer(VAGAS, linea, re.I):
                vagas.add(m2.group(0).lower())
    for v in sorted(vagas):
        avisos.append(f"Palabra vaga «{v}»: sustitúyela por un dato o conviértela en pregunta")

    abiertas = [p for p in tabla(sec.get("preguntas abiertas", [])) if p.get("ID", "").startswith("PA-")]
    express = bool(re.search(r"\*\*Modo:\*\*\s*express", cab, re.I))
    if not express and re.search(r"express\s+PE-\d+", "\n".join(sec.get("supuestos", [])) + "\n".join(sec.get("preguntas abiertas", [])), re.I):
        errores.append("Hay referencias «express PE-n» pero la cabecera no dice «Modo: express»")
    sin_confirmar = [p for p in tabla(sec.get("supuestos", [])) if p.get("Confirmado", "").strip().lower() not in {"sí", "si"}]
    if estado == "aprobado":
        if abiertas:
            errores.append(f"Está «aprobado» con {len(abiertas)} pregunta(s) abierta(s)")
        if sin_confirmar:
            errores.append(f"Está «aprobado» con {len(sin_confirmar)} supuesto(s) sin confirmar")
    else:
        if abiertas:
            avisos.append(f"{len(abiertas)} pregunta(s) abierta(s): bloquean la aprobación")
        if sin_confirmar:
            avisos.append(f"{len(sin_confirmar)} supuesto(s) sin confirmar: bloquean la aprobación")
        if cerrado and express:
            # Modo express: vale como cerrado si no quedan preguntas abiertas, pasó por el cuestionador y cada
            # supuesto sin confirmar es una propuesta registrada en doc/preguntas/. No sustituye a la aprobación.
            if abiertas or estado != "cuestionado":
                errores.append(f"No está cerrado en express: estado «{estado or '—'}» (debe ser «cuestionado») y "
                               f"{len(abiertas)} pregunta(s) abierta(s) (debe haber 0: las dudas van a doc/preguntas/)")
            ids = {f.get("ID", "") for f in preguntas_express(ruta)}
            for s in sin_confirmar:
                ref = re.search(r"express\s+(PE-\d+)", s.get("Confirmado", ""), re.I)
                if not ref or ref.group(1).upper() not in ids:
                    errores.append(f"{s.get('ID', '?')}: sin confirmar y no es una propuesta de doc/preguntas/{ruta.name} "
                                   "(«Confirmado» debe decir «express PE-n» con ese PE-n en el documento)")
            if not errores:
                avisos.append(f"Cerrado en express: {len(sin_confirmar)} supuesto(s) sin confirmar por el usuario; "
                              "el análisis sigue sin estar «aprobado»")
        elif cerrado:
            errores.append(f"No está cerrado: estado «{estado or '—'}», {len(abiertas)} pregunta(s) abierta(s) y "
                           f"{len(sin_confirmar)} supuesto(s) sin confirmar. Antes de diseñar o programar, se le preguntan "
                           "al usuario y él aprueba el análisis")

    for e in errores:
        print("ERROR  " + e)
    for a in avisos:
        print("AVISO  " + a)
    print(f"{len(rfs)} requisitos · {nseg} de seguridad · {len(abiertas)} preguntas abiertas · {len(errores)} errores · {len(avisos)} avisos")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
