#!/usr/bin/env python3
"""Valida un documento funcional o de diseño en lenguaje humano (doc/funcional/*.md, doc/tecnica/*.md).

    py -3 tools/check_documento.py funcional doc/funcional/funcional-pedidos.md
    py -3 tools/check_documento.py diseno doc/tecnica/diseno-pedidos.md

Comprueba: la cabecera (estado, fecha, versión documentada, fuentes, cubre); las secciones del tipo, en orden; secciones
vacías; marcas de trabajo sin hacer (TODO, «pendiente de redactar», «…»); y el lenguaje humano: frases de más de 40
palabras, media de palabras por frase y siglas que no se explican (ni en el texto ni en el glosario).
Formato y reglas: .github/instructions/documentacion-proyecto.instructions.md. Solo biblioteca estándar.
Sale con 1 si hay errores. Los avisos de lenguaje no hacen fallar.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SECCIONES = {
    "funcional": ["para qué sirve", "qué hace y qué no hace", "quién lo usa", "qué se puede hacer", "reglas de negocio explicadas",
                  "qué datos maneja", "quién puede hacer qué y cómo se protege", "casos especiales y límites", "preguntas frecuentes",
                  "limitaciones conocidas", "glosario", "trazabilidad", "cambios"],
    "diseno": ["resumen en una página", "mapa de componentes", "cómo funciona por dentro", "los datos", "interfaces y contratos",
               "seguridad", "decisiones y alternativas descartadas", "configuración y entornos",
               "cómo se construye, se prueba y se despliega", "qué mirar cuando falla", "puntos delicados y deuda conocida",
               "cómo ampliarlo", "glosario", "trazabilidad", "cambios"],
}
CABECERA = ["estado", "fecha", "versión documentada", "fuentes", "cubre"]
ESTADOS = {"borrador", "verificado", "publicado"}
MARCAS = re.compile(r"\bTODO\b|\bFIXME\b|(?i:pendiente de redactar|por completar|lorem ipsum|\bxxx\b)")
SIGLAS_COMUNES = {"API", "URL", "HTTP", "HTTPS", "SQL", "JSON", "XML", "PDF", "ID", "UI", "OK", "TLS", "CSV", "HTML", "UTF", "RGPD", "IVA",
                  "SEG", "RF", "RN", "RNF", "CU", "AT", "PF", "DEF", "DT", "PA", "SP", "RS", "ASVS", "OWASP", "CSRF", "SSRF", "XSS", "SSO",
                  "OIDC", "OTP", "REST", "CRUD", "DTO"}


def secciones(texto: str) -> tuple[list[str], dict[str, str]]:
    orden, cuerpo, actual = [], {}, "_cab"
    cuerpo[actual] = ""
    for l in texto.splitlines():
        m = re.match(r"^##\s+(?:\d+[.)]\s*)?(.+?)\s*$", l)
        if m:
            actual = m.group(1).strip().lower().rstrip(":")
            orden.append(actual)
            cuerpo[actual] = ""
        else:
            cuerpo[actual] += l + "\n"
    return orden, cuerpo


def frases(texto: str) -> list[str]:
    limpio = re.sub(r"```.*?```", " ", texto, flags=re.S)
    limpio = re.sub(r"^\s*\|.*$", " ", limpio, flags=re.M)          # tablas
    limpio = re.sub(r"`[^`]*`|\[([^\]]*)\]\([^)]*\)", r"\1", limpio)
    limpio = re.sub(r"^\s*[#>*\-\d.)]+\s*", "", limpio, flags=re.M)
    return [f.strip() for f in re.split(r"(?<=[.!?])\s+|\n{2,}", limpio) if len(f.split()) >= 3]


def main() -> int:
    if len(sys.argv) != 3 or sys.argv[1] not in SECCIONES:
        print(__doc__)
        return 2
    tipo, ruta = sys.argv[1], Path(sys.argv[2])
    if not ruta.is_file():
        print(f"No existe {ruta}", file=sys.stderr)
        return 2
    texto = ruta.read_text(encoding="utf-8-sig")
    orden, cuerpo = secciones(texto)
    errores, avisos = [], []
    cab = cuerpo.get("_cab", "")
    for c in CABECERA:
        if not re.search(rf"(?im)^\s*[-*]?\s*\**{re.escape(c)}\**\s*:\s*\S", cab):
            errores.append(f"Falta «{c.capitalize()}» en la cabecera")
    m = re.search(r"(?im)^\s*[-*]?\s*\**estado\**\s*:\s*(.+)$", cab)
    if m and m.group(1).strip(" *\t").lower() not in ESTADOS:
        errores.append("«Estado» debe ser borrador, verificado o publicado")
    esperadas = SECCIONES[tipo]
    for s in esperadas:
        if s not in orden:
            errores.append(f"Falta la sección «{s}»")
        elif not re.sub(r"[\s|\-:]", "", cuerpo[s]).strip() or re.fullmatch(r"\W*(…|\.\.\.)\W*", cuerpo[s].strip()):
            errores.append(f"La sección «{s}» está vacía")
    presentes = [s for s in orden if s in esperadas]
    if presentes != [s for s in esperadas if s in presentes]:
        avisos.append("Las secciones no siguen el orden del formato")
    for n, l in enumerate(texto.splitlines(), 1):
        if MARCAS.search(l):
            errores.append(f"Línea {n}: marca de trabajo sin hacer («{MARCAS.search(l).group(0)}»)")
    # lenguaje humano (sin cabecera, glosario ni trazabilidad)
    prosa = "\n".join(cuerpo[s] for s in orden if s not in {"glosario", "trazabilidad", "cambios"})
    fr = frases(prosa)
    largas = [f for f in fr if len(f.split()) > 40]
    for f in largas[:8]:
        avisos.append(f"Frase de {len(f.split())} palabras; pártela: «{f[:70]}…»")
    if len(largas) > 8:
        avisos.append(f"…y {len(largas) - 8} frases largas más")
    if fr:
        media = sum(len(f.split()) for f in fr) / len(fr)
        if media > 25:
            avisos.append(f"La media es de {media:.0f} palabras por frase (unas 20 es lo habitual en lenguaje humano)")
    glos = cuerpo.get("glosario", "")
    sin_explicar = set()
    for s in re.findall(r"\b[A-ZÁÉÍÓÚ]{3,8}\b", prosa):
        if s in SIGLAS_COMUNES or s in sin_explicar:
            continue
        explicada = re.search(rf"{s}\s*\(|\({s}\)|{s}\s*(es|son|significa|:)|\|\s*\**{s}\**\s*\|", prosa + glos)
        if not explicada:
            sin_explicar.add(s)
    for s in sorted(sin_explicar):
        avisos.append(f"La sigla «{s}» no se explica ni en el texto ni en el glosario")
    for e in errores:
        print("ERROR  " + e)
    for a in avisos:
        print("AVISO  " + a)
    print(f"{len(esperadas)} secciones esperadas · {len(fr)} frases · {len(errores)} errores · {len(avisos)} avisos")
    return 1 if errores else 0


if __name__ == "__main__":
    sys.exit(main())
