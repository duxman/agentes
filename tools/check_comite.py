#!/usr/bin/env python3
"""Valida los documentos del comité de decisión: cada voz y el acta del presidente.

    py -3 tools/check_comite.py voz  doc/comite/<tema>/voz-negativista.md
    py -3 tools/check_comite.py acta doc/comite/<tema>/acta-comite.md [--voces doc/comite/<tema>]

Voz: cabecera (Tema, Voz, Fecha) con la voz igual a la del nombre del archivo; las nueve secciones en orden; cada hallazgo
H-n resuelto por una propuesta P-n con coste, lo que gana y lo que pierde; «Mi propuesta principal» que existe; riesgos
sin solución (R-n) con su motivo; veredicto válido; sin elogios de relleno. AVISO si una solución es genérica.
Acta: las once secciones; las seis voces; opciones con «Incluye», «A favor» y «En contra» y una «mínima»; los tipos de
cambio; «Decide: el usuario». Con --voces, cruza el acta con los archivos: que el veredicto y la propuesta principal
coincidan, que cada cita (voz:P-1) exista, que las citas literales estén en el archivo de la voz, que cada voz con
condiciones tenga su fila y que todos los riesgos sin solución estén en el acta.
Formato y reglas: .github/instructions/comite-decision.instructions.md. Solo biblioteca estándar. Sale con 1 si hay errores.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

VOCES = ["negativista", "conservador", "optimista", "tecnologo", "operador", "negocio"]
SECCIONES_VOZ = ["postura en una frase", "supuestos del análisis que cuestiono", "lo que funciona y conviene conservar",
                 "lo que veo", "lo que propongo", "riesgos sin solución", "lo que cambiaría mi voto", "lo que no sé", "veredicto"]
SECCIONES_ACTA = ["tema y fuentes", "posturas", "condiciones y vetos", "acuerdos", "contradicciones fácticas", "choques",
                  "opciones para el usuario", "riesgos sin solución", "preguntas abiertas", "cambios para el análisis", "decisión"]
VEREDICTOS = ["a favor con condiciones", "a favor", "en contra"]
ELOGIO = re.compile(r"(?i)\b(buena decisión|decisión acertada|acertad[oa]s?|excelente|muy bien|perfecto|estupend[oa]|genial|brillante|impecable)\b")
VACIO = {"", "—", "-", "–", "…", "ninguno", "ninguna", "n/a", "na", "?", "sin solución", "no hay"}
GENERICA = re.compile(r"(?i)documentar el riesgo|a[ñn]adir (un )?(log|registro|traza)s?\b|prueba manual|tener cuidado|estar atent|vigilar el|monitorizar\b|revisar manualmente|concienciar|formar al equipo")
CITA = re.compile(r"\b(negativista|conservador|optimista|tecn[oó]logo|operador|negocio):\s?([HPRS]-\d+)\b", re.I)
CITA_LITERAL = re.compile(r"[«\"“]([^»\"”]{6,})[»\"”]")


def sin_acentos(t: str) -> str:
    return t.translate(str.maketrans("áéíóúü", "aeiouu"))


def norm(t: str) -> str:
    return re.sub(r"\s+", " ", t).strip().lower()


def secciones(texto: str) -> tuple[list[str], dict[str, str]]:
    orden, cuerpo, actual = [], {"_cab": ""}, "_cab"
    for l in texto.splitlines():
        m = re.match(r"^##\s+(?:\d+[.)]\s*)?(.+?)\s*$", l)
        if m:
            actual = m.group(1).strip().lower().rstrip(":")
            orden.append(actual)
            cuerpo[actual] = ""
        else:
            cuerpo[actual] += l + "\n"
    return orden, cuerpo


def filas(cuerpo: str) -> list[list[str]]:
    out = []
    for l in cuerpo.splitlines():
        if l.strip().startswith("|") and not re.match(r"^\s*\|[\s:|-]+\|\s*$", l):
            out.append([c.strip() for c in l.strip().strip("|").split("|")])
    return out[1:] if out else []        # sin la fila de títulos


def campo(cab: str, nombre: str) -> str:
    m = re.search(rf"(?im)^\s*[-*]?\s*\**{nombre}\**\s*:\s*\**\s*(.+?)\s*$", cab)
    return m.group(1).strip(" *") if m else ""


def veredicto_de(texto: str) -> str | None:
    m = re.search(r"(?im)^\s*[-*]?\s*\**veredicto\**\s*:\s*\**\s*(.+)$", texto)
    if not m:
        return None
    v = sin_acentos(m.group(1).lower()).strip(" *")
    for x in VEREDICTOS:
        if v.startswith(x):
            return x
    return ""


def vacia(cuerpo: str) -> bool:
    return not re.sub(r"[\s|\-:*]", "", cuerpo)


class Voz:
    """Lo que una voz declara: identificadores, veredicto y texto, para cruzarlo con el acta."""

    def __init__(self, nombre: str, texto: str):
        self.nombre, self.texto = nombre, texto
        _, c = secciones(texto)
        self.hallazgos = {f[0].upper() for f in filas(c.get("lo que veo", "")) if re.match(r"(?i)H-\d+", f[0])}
        self.propuestas = {f[0].upper() for f in filas(c.get("lo que propongo", "")) if re.match(r"(?i)P-\d+", f[0])}
        self.riesgos = {f[0].upper() for f in filas(c.get("riesgos sin solución", "")) if re.match(r"(?i)R-\d+", f[0])}
        self.supuestos = {f[0].upper() for f in filas(c.get("supuestos del análisis que cuestiono", "")) if re.match(r"(?i)S-\d+", f[0])}
        m = re.search(r"(?im)^\s*[-*]?\s*\**mi propuesta principal\**\s*:\s*\**\s*(P-\d+)", texto)
        self.principal = m.group(1).upper() if m else ""
        self.veredicto = veredicto_de(texto)

    def tiene(self, ident: str) -> bool:
        return ident.upper() in self.hallazgos | self.propuestas | self.riesgos | self.supuestos


def revisar_voz(ruta: Path, errores: list[str], avisos: list[str]) -> None:
    texto = ruta.read_text(encoding="utf-8-sig")
    orden, cuerpo = secciones(texto)
    cab = cuerpo["_cab"]
    for c in ("Tema", "Voz", "Fecha"):
        if not campo(cab, c):
            errores.append(f"Falta «{c}» en la cabecera")
    voz = sin_acentos(campo(cab, "Voz").lower())
    if voz and voz not in VOCES:
        errores.append(f"La voz «{voz}» no es de las seis ({', '.join(VOCES)})")
    m = re.match(r"voz-(\w+)\.md$", ruta.name)
    if voz and m and m.group(1) != voz:
        errores.append(f"El archivo es de «{m.group(1)}» pero la cabecera dice «{voz}»")
    for s in SECCIONES_VOZ:
        if s not in orden:
            errores.append(f"Falta la sección «{s}»")
        elif vacia(cuerpo[s]):
            errores.append(f"La sección «{s}» está vacía")
    presentes = [s for s in orden if s in SECCIONES_VOZ]
    if presentes != [s for s in SECCIONES_VOZ if s in presentes]:
        avisos.append("Las secciones no siguen el orden del formato")
    v = Voz(voz, texto)
    if not v.hallazgos and "lo que veo" in orden and not re.search(r"(?i)no encuentro|nada que|comprob", cuerpo.get("lo que veo", "")):
        errores.append("«Lo que veo» no tiene hallazgos (H-n) ni explica qué se comprobó para no encontrar ninguno")
    resueltos: set[str] = set()
    for p in filas(cuerpo.get("lo que propongo", "")):
        if not re.match(r"(?i)P-\d+", p[0]):
            continue
        pid = p[0].upper()
        if len(p) < 6:
            errores.append(f"{pid}: faltan columnas (Resuelve, Propuesta, Coste, Gana, Pierde)")
            continue
        resueltos |= {h.upper() for h in re.findall(r"(?i)H-\d+", p[1])}
        for nombre, valor in (("Propuesta", p[2]), ("Coste", p[3]), ("Gana", p[4]), ("Pierde", p[5])):
            if valor.strip().lower() in VACIO:
                errores.append(f"{pid}: «{nombre}» está vacío")
        if GENERICA.search(p[2]) and len(p[2].split()) <= 12:
            avisos.append(f"{pid}: solución genérica («{p[2][:50]}»); concreta qué cambia o llévala a «Riesgos sin solución»")
    for h in v.hallazgos:
        if h not in resueltos:
            errores.append(f"{h}: hallazgo sin solución; propón una P-n que lo resuelva o muévelo a «Riesgos sin solución» (R-n)")
    for h in resueltos - v.hallazgos:
        errores.append(f"Una propuesta resuelve {h}, que no existe en «Lo que veo»")
    if v.propuestas and not v.principal:
        errores.append("Falta «Mi propuesta principal: P-n»")
    elif v.principal and v.principal not in v.propuestas:
        errores.append(f"La propuesta principal {v.principal} no existe en «Lo que propongo»")
    for r in filas(cuerpo.get("riesgos sin solución", "")):
        if re.match(r"(?i)R-\d+", r[0]) and (len(r) < 4 or r[3].strip().lower() in VACIO):
            errores.append(f"{r[0].upper()}: falta por qué no se conoce solución")
    if v.veredicto is None:
        errores.append("Falta «Veredicto:»")
    elif v.veredicto == "":
        errores.append("El veredicto debe ser «a favor», «a favor con condiciones» o «en contra»")
    for n, l in enumerate(texto.splitlines(), 1):
        if ELOGIO.search(l):
            errores.append(f"Línea {n}: elogio de relleno («{ELOGIO.search(l).group(0)}»)")
    if v.veredicto == "en contra" and not v.propuestas:
        errores.append("Un «en contra» sin ninguna propuesta alternativa no cuenta")


def citas(texto: str) -> list[tuple[str, str]]:
    return [(sin_acentos(a.lower()), b.upper()) for a, b in CITA.findall(texto)]


def revisar_acta(ruta: Path, carpeta: Path | None, errores: list[str], avisos: list[str]) -> None:
    texto = ruta.read_text(encoding="utf-8-sig")
    orden, cuerpo = secciones(texto)
    for s in SECCIONES_ACTA:
        if s not in orden:
            errores.append(f"Falta la sección «{s}»")
        elif vacia(cuerpo[s]):
            errores.append(f"La sección «{s}» está vacía")
    if "generador de ángulos" not in sin_acentos(texto).replace("angulos", "ángulos"):
        errores.append("Falta la frase fija: «Esto es un generador de ángulos y compromisos, no un tribunal…»")
    voces: dict[str, Voz] = {}
    if carpeta is not None:
        for v in VOCES:
            f = carpeta / f"voz-{v}.md"
            if f.is_file():
                voces[v] = Voz(v, f.read_text(encoding="utf-8-sig"))
            else:
                avisos.append(f"No hay archivo de la voz «{v}» en {carpeta}; el acta debe decir que el comité siguió sin ella")
    # Posturas
    vistas: dict[str, tuple[str, str]] = {}
    for f in filas(cuerpo.get("posturas", "")):
        nombre = sin_acentos(f[0].lower().strip(" *"))
        for v in VOCES:
            if v in nombre and len(f) > 2:
                m = re.search(r"P-\d+", f[2])
                vistas[v] = (veredicto_de("Veredicto: " + f[1]) or "", m.group(0).upper() if m else "")
    for v in VOCES:
        if v not in vistas:
            errores.append(f"Falta la voz «{v}» en la tabla de posturas")
            continue
        ver, prin = vistas[v]
        if ver == "":
            errores.append(f"El veredicto de «{v}» en el acta no es válido")
        if not prin:
            errores.append(f"La propuesta principal de «{v}» en el acta debe citar su P-n")
        if v in voces:
            if voces[v].veredicto and ver and voces[v].veredicto != ver:
                errores.append(f"El acta dice que «{v}» está «{ver}» pero su archivo dice «{voces[v].veredicto}»")
            if prin and voces[v].principal and prin != voces[v].principal:
                errores.append(f"El acta da a «{v}» la propuesta principal {prin}, pero ella marcó {voces[v].principal}")
    # Condiciones y vetos
    cond = {}
    for f in filas(cuerpo.get("condiciones y vetos", "")):
        nombre = sin_acentos(f[0].lower().strip(" *"))
        for v in VOCES:
            if v in nombre:
                cond[v] = f
    for v, (ver, _) in vistas.items():
        if ver in ("a favor con condiciones", "en contra") and v not in cond:
            errores.append(f"«{v}» está «{ver}» y no tiene fila en «Condiciones y vetos»")
    for v, f in cond.items():
        lit = CITA_LITERAL.search(f[2]) if len(f) > 2 else None
        if not lit:
            errores.append(f"Condiciones de «{v}»: falta la cita literal entre «»")
        elif v in voces and norm(lit.group(1)) not in norm(voces[v].texto):
            errores.append(f"Condiciones de «{v}»: la cita «{lit.group(1)[:50]}…» no está tal cual en su archivo")
    # Citas: existencia
    for sec in ("acuerdos", "contradicciones fácticas", "choques", "opciones para el usuario", "riesgos sin solución", "cambios para el análisis"):
        for voz, ident in citas(cuerpo.get(sec, "")):
            if voz in voces and not voces[voz].tiene(ident):
                errores.append(f"«{sec}» cita {voz}:{ident}, que no existe en el archivo de esa voz")
    ch = cuerpo.get("choques", "")
    if not re.search(r"(?i)\bning[uú]n\b|no hay choques", ch) and len(citas(ch)) < 2:
        errores.append("«Choques» debe citar las dos voces de cada choque (por ejemplo conservador:P-1 y optimista:P-1)")
    # Opciones
    ops = cuerpo.get("opciones para el usuario", "")
    partes = re.split(r"(?im)^(?=\s*#{3,4}\s*opci[oó]n\s+[A-C0-9])", ops)
    bloques = [p for p in partes if re.match(r"(?i)\s*#{3,4}\s*opci[oó]n", p)]
    if not bloques:
        errores.append("«Opciones para el usuario» no tiene opciones (### Opción A · …)")
    elif len(bloques) > 3:
        errores.append("Hay más de tres opciones; el usuario necesita dos o tres")
    elif len(bloques) == 1 and not re.search(r"(?i)coinciden|unanimidad|las seis", ops):
        errores.append("Una sola opción solo vale si las seis voces coinciden, y el acta debe decirlo")
    for i, b in enumerate(bloques, 1):
        for etiqueta in ("Incluye", "A favor", "En contra"):
            if not re.search(rf"(?i){etiqueta}\s*:", b):
                errores.append(f"La opción {i} no tiene «{etiqueta}:»")
        if re.search(r"(?i)incluye\s*:", b) and not citas(b):
            errores.append(f"La opción {i}: «Incluye» debe citar las propuestas (voz:P-n)")
    if bloques and not any(re.match(r"(?i)\s*#{3,4}[^\n]*m[ií]nima", b) for b in bloques) and len(bloques) > 1:
        errores.append("Una de las opciones debe ser la «mínima» o de menor riesgo (### Opción B · mínima)")
    # Riesgos sin solución: todos en el acta
    rs = cuerpo.get("riesgos sin solución", "")
    citados = set(citas(rs))
    for v, vz in voces.items():
        for r in vz.riesgos:
            if (v, r) not in citados:
                errores.append(f"El riesgo sin solución {v}:{r} no aparece en el acta; debe llegar siempre al usuario")
    if citados and not re.search(r"(?i)aceptar|replantear", rs):
        errores.append("«Riesgos sin solución» debe pedir al usuario aceptar el riesgo o replantear")
    # Cambios
    for f in filas(cuerpo.get("cambios para el análisis", "")):
        if len(f) < 2 or sin_acentos(f[1].lower().strip(" *")) not in ("ampliacion", "reapertura"):
            errores.append(f"Cambio «{f[0][:40]}»: el tipo debe ser «ampliación» o «reapertura»")
    if not re.search(r"(?im)^\s*[-*]?\s*\**decide\**\s*:\s*\**\s*el usuario", texto):
        errores.append("Falta «Decide: el usuario»")
    if re.search(r"(?i)\brecomiendo\b|\bmi recomendación\b", texto):
        avisos.append("El presidente sintetiza y no recomienda: quita «recomiendo»")
    for n, l in enumerate(texto.splitlines(), 1):
        if ELOGIO.search(l):
            errores.append(f"Línea {n}: elogio de relleno («{ELOGIO.search(l).group(0)}»)")


def main() -> int:
    args = sys.argv[1:]
    carpeta = None
    if "--voces" in args:
        i = args.index("--voces")
        carpeta = Path(args[i + 1]) if i + 1 < len(args) else None
        args = args[:i] + args[i + 2:]
    if len(args) != 2 or args[0] not in ("voz", "acta"):
        print(__doc__)
        return 2
    ruta = Path(args[1])
    if not ruta.is_file():
        print(f"No existe {ruta}", file=sys.stderr)
        return 2
    errores: list[str] = []
    avisos: list[str] = []
    if args[0] == "voz":
        revisar_voz(ruta, errores, avisos)
    else:
        revisar_acta(ruta, carpeta, errores, avisos)
    for e in errores:
        print("ERROR  " + e)
    for a in avisos:
        print("AVISO  " + a)
    print(f"{ruta.name} · {len(errores)} errores · {len(avisos)} avisos")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
