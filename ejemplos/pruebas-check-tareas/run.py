#!/usr/bin/env python3
"""Pruebas funcionales de tools/check_tareas.py. Plan: ejemplos/pruebas-check-tareas/plan.md"""
import hashlib
import re
import sys
import tempfile
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "tools"))
from arnes_pruebas import Suite  # noqa: E402
from valores_hostiles import archivos_hostiles, textos_hostiles  # noqa: E402

AQUI = Path(__file__).resolve().parent
VALIDADOR = [sys.executable, str(RAIZ / "tools" / "check_tareas.py")]
EJEMPLO = RAIZ / "ejemplos" / "2026-11-12-boton-modos.md"

s = Suite("Validador de documentos de tareas", plan=str(AQUI / "plan.md"), salida=str(AQUI / "resultados"))


def temporal(contenido, nombre="doc.md") -> Path:
    destino = Path(tempfile.mkdtemp()) / nombre
    if isinstance(contenido, bytes):
        destino.write_bytes(contenido)
    else:
        destino.write_text(contenido, encoding="utf-8")
    return destino


def copia(ctx, cambios):
    if not EJEMPLO.is_file():
        ctx.bloquear(f"no existe {EJEMPLO}")
    texto = EJEMPLO.read_text(encoding="utf-8")
    for patron, nuevo in cambios:
        texto, n = re.subn(patron, nuevo, texto, count=1)
        if n != 1:
            ctx.bloquear(f"el ejemplo ha cambiado: no encuentro {patron!r}")
    return temporal(texto)


def documento_en_cadena(n: int) -> str:
    """Documento válido con n tareas, cada una dependiente de la anterior."""
    filas, fichas = [], []
    for i in range(1, n + 1):
        dep = f"T-{i - 1:02d}" if i > 1 else "—"
        filas.append(f"| T-{i:02d} | F1 | Paso {i} | programador-python | normal | {dep} | pendiente |")
        fichas.append(f"### T-{i:02d} · Paso {i}\n\n- **Requisitos:** RF-1\n- **Objetivo:** paso {i}\n"
                      f"- **Archivos:** crear `src/p{i}.py`\n- **Hecho cuando:**\n  - [ ] existe\n"
                      f"- **Pruebas:** no aplica: documento generado\n- **Verificación:** unitaria · `pytest`\n- **Riesgo y autorización:** ninguno\n"
                      f"- **Notas:** —\n- **Ejecución:** —\n")
    return ("# Tareas: cadena\n\n- **Estado del documento:** aprobado\n\n## Requisitos\n\n| ID | Requisito | Origen |\n"
            "|---|---|---|\n| RF-1 | Hacer pasos | §1 |\n\n## Decisiones técnicas\n\nNinguna.\n\n## Preguntas abiertas\n\n"
            "Ninguna.\n\n## Fases\n\n| Fase | Objetivo | Entregable comprobable | Verificación de fase | Entregable | Estado |\n"
            "|---|---|---|---|---|---|\n| F1 | Pasos | Pasos hechos | PF-1 | sí | pendiente |\n\n## Tablero\n\n"
            "| ID | Fase | Tarea | Rol | Nivel | Depende de | Estado |\n|---|---|---|---|---|---|---|\n"
            + "\n".join(filas) + "\n\n## Fichas\n\n" + "\n".join(fichas) + "\n## Bitácora\n\n## Cambios\n")


@s.caso("PF-01", "Un documento correcto se acepta", requisitos=["RQ-1"])
def pf01(ctx):
    r = ctx.ejecutar(VALIDADOR + [str(EJEMPLO)])
    ctx.igual(r.returncode, 0, "código de salida")
    ctx.contiene(r.stdout, "0 errores", "la salida informa de cero errores")


@s.caso("PF-02", "Un ciclo de dependencias se rechaza", requisitos=["RQ-2"])
def pf02(ctx):
    doc = copia(ctx, [(r"(\| T-03 \| F1 \|[^\n]*\|) T-01 \|", r"\1 T-04 |")])
    r = ctx.ejecutar(VALIDADOR + [str(doc)])
    ctx.igual(r.returncode, 1, "código de salida")
    ctx.contiene(r.stdout, "Ciclo de dependencias", "se informa del ciclo")


@s.caso("PF-03", "Una tarea «hecha» sin ejecución se rechaza", requisitos=["RQ-2"])
def pf03(ctx):
    doc = copia(ctx, [(r"(\| T-03 \| F1 \|[^\n]*\| T-01 \|) pendiente \|", r"\1 hecha |")])
    r = ctx.ejecutar(VALIDADOR + [str(doc)])
    ctx.igual(r.returncode, 1, "código de salida")
    ctx.contiene(r.stdout, "criterios sin marcar", "se informa de los criterios")
    ctx.contiene(r.stdout, "sin rellenar «Ejecución»", "se informa de la ejecución vacía")


@s.caso("PF-04", "Indica la siguiente tarea ejecutable", requisitos=["RQ-3"])
def pf04(ctx):
    r = ctx.ejecutar(VALIDADOR + [str(EJEMPLO), "--siguiente"])
    ctx.contiene(r.stdout, "SIGUIENTE   T-03", "propone T-03")
    ctx.contiene(r.stdout, "BLOQUEADA   T-02", "lista T-02 como bloqueada")


s.manual("PF-05", "Los mensajes de error se entienden sin leer el código", requisitos=["RQ-4"],
         pasos=["Mira los mensajes «ERROR» que aparecieron en PF-02 (están en el informe anterior o vuelve a lanzar PF-02)"],
         esperado=["¿Cada mensaje dice qué tarea, qué falla y qué se esperaba?"])


@s.caso("PF-06", "Una ruta que no existe se rechaza con mensaje y código 2", requisitos=["RQ-5"])
def pf06(ctx):
    ctx.controlado(ctx.ejecutar(VALIDADOR + [str(Path(tempfile.mkdtemp()) / "no-existe.md")]), codigos=(2,), mensaje="No existe")


@s.caso("PF-07", "Una carpeta en lugar de un archivo", requisitos=["RQ-5"])
def pf07(ctx):
    ctx.controlado(ctx.ejecutar(VALIDADOR + [tempfile.mkdtemp()]))


@s.variantes("PF-08", "Contenidos de archivo hostiles", archivos_hostiles(), requisitos=["RQ-5"])
def pf08(ctx, contenido):
    ctx.controlado(ctx.ejecutar(VALIDADOR + [str(temporal(contenido))], timeout=30))


@s.variantes("PF-09", "Tamaño del documento", [("1 tarea", 1), ("300 tareas", 300), ("2000 tareas", 2000)], requisitos=["RQ-1", "RQ-5"])
def pf09(ctx, n):
    t0 = time.monotonic()
    r = ctx.ejecutar(VALIDADOR + [str(temporal(documento_en_cadena(n)))], timeout=60)
    ctx.sin_fallo_interno(r.stdout + r.stderr)
    ctx.igual(r.returncode, 0, f"{n} tareas válidas se aceptan")
    ctx.comprobar(time.monotonic() - t0 < 20, f"{n} tareas en menos de 20 s", round(time.monotonic() - t0, 1))


@s.variantes("PF-10", "Títulos hostiles", textos_hostiles(), requisitos=["RQ-5"])
def pf10(ctx, titulo):
    texto = EJEMPLO.read_text(encoding="utf-8").replace("Clasificar la duración de cada pulsación sin bloqueo", str(titulo))
    r = ctx.ejecutar(VALIDADOR + [str(temporal(texto))], timeout=30)
    ctx.sin_fallo_interno(r.stdout + r.stderr)
    ctx.comprobar(r.returncode in (0, 1), "termina con 0 o 1", r.returncode)


@s.caso("PF-11", "Dos ejecuciones dan el mismo resultado y no modifican el documento", requisitos=["RQ-5"])
def pf11(ctx):
    doc = temporal(EJEMPLO.read_bytes())
    antes = hashlib.sha256(doc.read_bytes()).hexdigest()
    r1, r2 = ctx.ejecutar(VALIDADOR + [str(doc)]), ctx.ejecutar(VALIDADOR + [str(doc)])
    ctx.igual(r1.stdout, r2.stdout, "la misma salida en las dos ejecuciones")
    ctx.igual(hashlib.sha256(doc.read_bytes()).hexdigest(), antes, "el documento no cambia")


def mutacion(rng):
    lineas = EJEMPLO.read_text(encoding="utf-8").splitlines()
    for _ in range(rng.randint(1, 6)):
        i = rng.randrange(len(lineas))
        op = rng.choice(["borrar", "duplicar", "mover", "caracter"])
        if op == "borrar":
            del lineas[i]
        elif op == "duplicar":
            lineas.insert(i, lineas[i])
        elif op == "mover":
            lineas.insert(rng.randrange(len(lineas)), lineas.pop(i))
        elif lineas[i]:
            j = rng.randrange(len(lineas[i]))
            lineas[i] = lineas[i][:j] + rng.choice("|#-*`T0:·\t ") + lineas[i][j + 1:]
    return "\n".join(lineas)


@s.fuzz("PF-12", "Fuzzing del documento", mutacion, iteraciones=150, semilla=7, requisitos=["RQ-5"])
def pf12(ctx, texto):
    r = ctx.ejecutar(VALIDADOR + [str(temporal(texto))], timeout=10)
    ctx.sin_fallo_interno(r.stdout + r.stderr)
    ctx.comprobar(r.returncode in (0, 1), "termina con 0 o 1", r.returncode)


@s.variantes("PF-13", "Opciones desconocidas o mal escritas",
             [("opción mal escrita", ["--sigiente"]), ("opción con valor", ["--siguiente=1"]), ("dos rutas", ["otra.md"])],
             requisitos=["RQ-5"])
def pf13(ctx, extra):
    ctx.controlado(ctx.ejecutar(VALIDADOR + [str(EJEMPLO)] + extra))


@s.caso("PF-14", "Título vacío en el tablero y en la ficha", requisitos=["RQ-2"])
def pf14(ctx):
    texto = EJEMPLO.read_text(encoding="utf-8").replace("Clasificar la duración de cada pulsación sin bloqueo", " ")
    r = ctx.ejecutar(VALIDADOR + [str(temporal(texto))])
    ctx.sin_fallo_interno(r.stdout + r.stderr)
    ctx.igual(r.returncode, 1, "una tarea sin título se rechaza")


if __name__ == "__main__":
    raise SystemExit(s.ejecutar())
