#!/usr/bin/env python3
"""Contratos entre agentes: ENCARGO y ENTREGA en JSON, con su validación.

Cada encargo y cada entrega llevan un bloque ```json con un objeto que cumple su esquema. El
guardián (tools/guardia.py) valida el encargo antes de delegar y la entrega cuando el subagente
termina; si no cumple, devuelve los errores para que se rehaga.

Solo biblioteca estándar. Formato y reglas: .github/instructions/contrato.instructions.md
"""
from __future__ import annotations

import json
import re

MODOS = {
    "orquestador": set(),
    "analista-funcional": {"analizar", "incorporar respuestas", "responder"},
    "ingeniero-diseno": {"diseñar", "evaluar impacto", "responder"},
    "ingeniero-inverso": {"explorar", "profundizar", "incorporar respuestas", "actualizar", "responder"},
    "faseador": {"fasear", "refasear"},
    "comite-voz": {"voz negativista", "voz conservador", "voz optimista", "voz tecnologo", "voz operador", "voz negocio"},
    "comite-presidente": {"sintetizar"},
    "programador-java": {"plan", "implementar fase", "implementar tarea", "corregir defecto", "revisar pruebas", "responder"},
    "programador-python": {"plan", "implementar fase", "implementar tarea", "corregir defecto", "revisar pruebas", "responder"},
    "programador-arduino": {"plan", "implementar fase", "implementar tarea", "corregir defecto", "revisar pruebas", "responder"},
    "programador-oracle": {"plan", "implementar fase", "implementar tarea", "corregir defecto", "revisar pruebas", "responder"},
    "programador-frontend": {"plan", "implementar fase", "implementar tarea", "corregir defecto", "revisar pruebas", "responder"},
    "programador-power-automate": {"plan", "implementar fase", "implementar tarea", "corregir defecto", "revisar pruebas", "responder"},
    "probador-funcional": {"planificar", "pruebas unitarias", "ejecutar", "analizar", "revisar prueba"},
    "documentador": {"redactar", "actualizar"},
    "disenador-interfaz": {"especificar", "revisar", "responder"},
    "experto-bd": {"modelar", "evaluar impacto", "revisar", "responder"},
    "cuestionador-tecnico": {"cuestionar", "replicar", "verificar", "verificar documentación"},
}
NIVELES = {"trivial", "normal", "relevante"}
ESTADOS_ENTREGA = {"completada", "parcial", "bloqueada"}
# Revisión previa de las pruebas (modo «revisar pruebas»): solo objeciones técnicas de viabilidad, tipadas.
TIPOS_OBJECION = {"api-inexistente", "mock-inalcanzable", "dato-imposible", "no-compila", "aserción-ambigua", "entorno-no-disponible"}

# Desde la 1.8.6 el contrato exige lo mínimo: lo demás es opcional y el receptor lo interpreta. Un campo de más o de menos,
# o un valor fuera de lo previsto, no rechaza nada: queda como aviso en el registro.
ENCARGO = {"objetivo": (str, True)}
ENCARGO_OPCIONAL = ("tipo", "de", "para", "modo", "nivel", "entradas", "autorizado", "entrega_esperada", "canal", "referencia", "tarea")
ENTREGA = {"estado": (str, True), "resultado": (str, True)}
ENTREGA_OPCIONAL = ("tipo", "de", "archivos", "conversaciones_directas", "necesito_del_usuario", "siguiente", "acta", "referencia", "objeciones")


def extraer_json(texto: str):
    """Devuelve el objeto del último bloque ```json del texto, o None. Lanza ValueError si no es JSON válido."""
    bloques = re.findall(r"```json\s*\n(.*?)```", texto or "", re.S)
    if not bloques:
        return None
    try:
        return json.loads(bloques[-1])
    except ValueError as e:
        raise ValueError(f"el bloque JSON no es válido: {e}") from e


def _campos(obj, esquema: dict) -> list[str]:
    errores = []
    if not isinstance(obj, dict):
        return ["debe ser un objeto JSON"]
    for campo, (tipo, obligatorio) in esquema.items():
        if campo not in obj:
            if obligatorio:
                errores.append(f"falta «{campo}»")
            continue
        if not isinstance(obj[campo], tipo):
            errores.append(f"«{campo}» tiene un tipo no válido")
        elif isinstance(obj[campo], str) and obligatorio and not obj[campo].strip():
            errores.append(f"«{campo}» está vacío")
    return errores


def avisos_encargo(obj, de: str | None = None, para: str | None = None) -> list[str]:
    """Lo que se aparta de lo previsto sin impedir el encargo: se registra y el receptor lo interpreta."""
    if not isinstance(obj, dict):
        return []
    av = [f"campo no previsto «{c}»" for c in obj if c != "objetivo" and c not in ENCARGO_OPCIONAL]
    if obj.get("tipo") not in (None, "encargo"):
        av.append("«tipo» no es «encargo»")
    if de and obj.get("de") not in (None, de):
        av.append(f"«de» dice «{obj['de']}» pero llama «{de}»")
    if para and obj.get("para") not in (None, para):
        av.append(f"«para» dice «{obj['para']}» pero se llama a «{para}»")
    modos = MODOS.get(para or obj.get("para"))
    if "modo" in obj and modos is not None and obj["modo"] not in modos:
        av.append(f"«modo» «{obj['modo']}» no es de los previstos ({', '.join(sorted(modos))})")
    if "nivel" in obj and obj["nivel"] not in NIVELES:
        av.append(f"«nivel» no es de los previstos ({', '.join(sorted(NIVELES))})")
    if ("canal" in obj) != ("referencia" in obj):
        av.append("«canal» y «referencia» suelen ir juntos")
    return av


def avisos_entrega(obj, de: str | None = None) -> list[str]:
    if not isinstance(obj, dict):
        return []
    av = [f"campo no previsto «{c}»" for c in obj if c not in ENTREGA and c not in ENTREGA_OPCIONAL]
    if obj.get("tipo") not in (None, "entrega"):
        av.append("«tipo» no es «entrega»")
    if de and obj.get("de") not in (None, de):
        av.append(f"«de» dice «{obj['de']}» pero entrega «{de}»")
    if isinstance(obj.get("estado"), str) and obj["estado"].strip().lower() not in ESTADOS_ENTREGA:
        av.append(f"«estado» no es de los previstos ({', '.join(sorted(ESTADOS_ENTREGA))})")
    for c in ("archivos", "necesito_del_usuario", "conversaciones_directas"):
        if c in obj and not isinstance(obj[c], list):
            av.append(f"«{c}» debería ser una lista")
    return av


def validar_encargo(obj, de: str | None = None, para: str | None = None) -> list[str]:
    """Solo impide lo imprescindible: un «objetivo» y, en el modo «revisar pruebas», la tarea (el arnés registra la revisión por tarea)."""
    errores = _campos(obj, ENCARGO)
    if errores:
        return errores
    if obj.get("modo") == "revisar pruebas" and not re.fullmatch(r"T-\d+", str(obj.get("tarea", ""))):
        errores.append("el modo «revisar pruebas» necesita «tarea» con un identificador como T-03: el arnés registra la revisión por tarea")
    return errores


def validar_entrega(obj, de: str | None = None) -> list[str]:
    """Solo impide lo imprescindible: «estado» y «resultado», y que las «objeciones» (si las hay) sean utilizables."""
    errores = _campos(obj, ENTREGA)
    if errores:
        return errores
    for i, o in enumerate(obj.get("objeciones") or []):
        if not isinstance(o, dict) or not {"tipo", "prueba", "motivo", "propuesta"} <= set(o):
            errores.append(f"objeciones[{i}]: lleva tipo, prueba, motivo y propuesta")
        elif o["tipo"] not in TIPOS_OBJECION:
            errores.append(f"objeciones[{i}]: «tipo» debe ser uno de {', '.join(sorted(TIPOS_OBJECION))}")
    return errores


EJEMPLO_ENCARGO = {"tipo": "encargo", "de": "orquestador", "para": "faseador", "modo": "fasear", "nivel": "relevante",
                   "objetivo": "Fasear el análisis de totales de gastos", "entradas": ["doc/analisis/gastos.md"],
                   "autorizado": [], "entrega_esperada": "Documento de tareas cuestionado"}
EJEMPLO_ENTREGA = {"tipo": "entrega", "de": "faseador", "estado": "completada",
                   "resultado": "doc/tareas/2026-11-13-gastos.md · 2 fases · 7 tareas · cuestionado",
                   "archivos": ["doc/tareas/2026-11-13-gastos.md"], "conversaciones_directas": [],
                   "necesito_del_usuario": ["Aprobar el documento de tareas"], "siguiente": "orquestador · presentar",
                   "acta": "Acta del Cuestionador: 2 objeciones resueltas"}

if __name__ == "__main__":
    assert validar_encargo(EJEMPLO_ENCARGO, "orquestador", "faseador") == []
    assert validar_entrega(EJEMPLO_ENTREGA, "faseador") == []
    print("ejemplos válidos")
