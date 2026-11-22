#!/usr/bin/env python3
"""Arnés de pruebas funcionales.

Ejecuta los casos automáticos, guía al usuario paso a paso en los manuales y escribe el
informe de salida (Markdown y JSON). Solo usa la biblioteca estándar; el puerto serie
necesita `pyserial` y solo se importa si un caso lo usa.

Formato y reglas: .github/instructions/pruebas-funcionales.instructions.md

Uso desde un script de pruebas:

    from arnes_pruebas import Suite
    s = Suite("Botón de modos", plan="doc/pruebas/2026-11-13-boton/plan.md",
              salida="doc/pruebas/2026-11-13-boton")

    @s.caso("PF-01", "La API devuelve el modo activo", requisitos=["RF-1"])
    def pf01(ctx):
        estado, cuerpo = ctx.http("GET", ctx.config["url"] + "/api/v1/modo")
        ctx.igual(estado, 200, "la API responde 200")

    s.manual("PF-02", "El modo sobrevive a un reinicio", requisitos=["RF-3"],
             pasos=["Cambia al modo 3", "Pulsa el botón de reset"],
             esperado=["Tras arrancar, el serie muestra modo=3"])

    if __name__ == "__main__":
        raise SystemExit(s.ejecutar())

Opciones del script: --config, --caso (repetible), --hasta-fase, --nivel fase|entrega,
--solo-automaticas, --no-interactivo, --respuestas, --entorno, --salida.
Salida: 0 apto · 1 no apto (algún caso falla) · 2 incompleto (sin fallos, pero no todo pasa).
"""
from __future__ import annotations

import argparse
import datetime as dt
import getpass
import json
import os
import random
import re
import subprocess
import sys
import time
import traceback
import urllib.error
import urllib.request
from pathlib import Path

# Windows: con la salida en una tubería Python usa cp1252 y un «→» rompe el script; se fuerza UTF-8, como en guardia.py.
for _flujo in (sys.stdout, sys.stderr):
    try:
        _flujo.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError, OSError):
        pass

PASA, FALLA, BLOQUEADO, NO_EJECUTADO, PENDIENTE = "pasa", "falla", "bloqueado", "no ejecutado", "pendiente manual"
FUERA, APLAZADO = "fuera de ámbito", "aplazado"
SIN_VEREDICTO = {FUERA, APLAZADO}
ORDEN = [PASA, FALLA, BLOQUEADO, PENDIENTE, NO_EJECUTADO, APLAZADO, FUERA]
# Firmas de un fallo no controlado: si aparecen en la salida, el sistema se ha caído (invariante R1).
FIRMAS_DE_CAIDA = [
    r"Traceback \(most recent call last\)", r"Exception in thread", r"\bat [\w.$]+\([\w]+\.java:\d+\)",
    r"NullPointerException", r"StackOverflowError", r"OutOfMemoryError", r"Segmentation fault", r"core dumped",
    r"panic:", r"Guru Meditation Error", r"Backtrace: 0x", r"rst:0x[0-9a-f]+", r"abort\(\) was called",
    r"Task watchdog got triggered", r"Unhandled exception",
]
TIPOS_PERSONA = {"manual", "mixta", "aceptación"}


class Fallo(Exception):
    """El sistema no hace lo esperado."""


class Bloqueo(Exception):
    """No se puede probar: falta entorno, precondición o dato."""


class Pendiente(Exception):
    """Necesita a una persona y la ejecución no es interactiva."""


class Contexto:
    def __init__(self, config: dict, interactivo: bool) -> None:
        self.config = config
        self.interactivo = interactivo
        self.pasos: list[str] = []
        self.evidencias: list[str] = []
        self.observaciones: list[str] = []

    # --- registro ---------------------------------------------------------------
    def paso(self, texto: str) -> None:
        self.pasos.append(texto)
        print(f"    · {texto}")

    def evidencia(self, texto) -> None:
        texto = str(texto)
        self.evidencias.append(texto if len(texto) < 2000 else texto[:2000] + " …(recortado)")

    # --- comprobaciones ---------------------------------------------------------
    def comprobar(self, condicion: bool, descripcion: str, obtenido=None) -> None:
        if condicion:
            self.pasos.append(f"✔ {descripcion}")
            return
        detalle = f"{descripcion}" + (f" — obtenido: {obtenido!r}" if obtenido is not None else "")
        raise Fallo(detalle)

    def igual(self, obtenido, esperado, descripcion: str) -> None:
        self.comprobar(obtenido == esperado, f"{descripcion} (esperado {esperado!r})", obtenido)

    def contiene(self, texto: str, fragmento: str, descripcion: str) -> None:
        self.comprobar(fragmento in (texto or ""), f"{descripcion} (debe contener {fragmento!r})",
                       (texto or "")[:300])

    def sin_fallo_interno(self, texto: str, descripcion: str = "sin fallo interno no controlado") -> None:
        """Invariante R1: la salida no muestra una traza, una excepción sin capturar ni un reinicio."""
        for patron in FIRMAS_DE_CAIDA:
            m = re.search(patron, texto or "")
            if m:
                inicio = max(m.start() - 80, 0)
                raise Fallo(f"{descripcion}: aparece «{m.group(0)}» → …{(texto or '')[inicio:m.end() + 160]}…")
        self.pasos.append(f"✔ {descripcion}")

    def controlado(self, r: subprocess.CompletedProcess, codigos=(1, 2), mensaje: str | None = None) -> None:
        """Invariantes R1 y R3 para un dato malo: sale con un código de error previsto, sin traza y con mensaje."""
        self.sin_fallo_interno(r.stdout + r.stderr)
        self.comprobar(r.returncode in codigos, f"rechaza con un código de error previsto {tuple(codigos)}", r.returncode)
        texto = (r.stdout + r.stderr).strip()
        self.comprobar(bool(texto), "explica el error al usuario (no sale en silencio)")
        if mensaje:
            self.contiene(texto, mensaje, "el mensaje dice qué falló")

    def bloquear(self, motivo: str) -> None:
        raise Bloqueo(motivo)

    def secreto(self, variable: str) -> str:
        """Lee un secreto de una variable de entorno: nunca de la configuración versionada."""
        valor = os.environ.get(variable)
        if not valor:
            raise Bloqueo(f"falta la variable de entorno {variable}")
        return valor

    # --- interacción con el sistema ---------------------------------------------
    def ejecutar(self, orden, timeout: int = 120, cwd=None) -> subprocess.CompletedProcess:
        texto = orden if isinstance(orden, str) else " ".join(map(str, orden))
        self.paso(f"ejecuto: {texto}")
        try:
            r = subprocess.run(orden, shell=isinstance(orden, str), capture_output=True, text=True, encoding="utf-8", errors="replace",
                               timeout=timeout, cwd=cwd)
        except FileNotFoundError as e:
            raise Bloqueo(f"no se encuentra el programa: {e}") from e
        except subprocess.TimeoutExpired as e:
            raise Fallo(f"«{texto}» no terminó en {timeout} s") from e
        self.evidencia(f"$ {texto}\n(código {r.returncode})\n{r.stdout}{r.stderr}")
        return r

    def http(self, metodo: str, url: str, cuerpo=None, cabeceras: dict | None = None, timeout: int = 10):
        datos = None
        cab = dict(cabeceras or {})
        if cuerpo is not None:
            datos = json.dumps(cuerpo).encode()
            cab.setdefault("Content-Type", "application/json")
        self.paso(f"{metodo} {url}")
        req = urllib.request.Request(url, data=datos, headers=cab, method=metodo)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                estado, bruto = resp.status, resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            estado, bruto = e.code, e.read().decode("utf-8", "replace")
        except (urllib.error.URLError, OSError) as e:
            raise Bloqueo(f"no se puede conectar con {url}: {e}") from e
        self.evidencia(f"{metodo} {url} → {estado}\n{bruto[:1000]}")
        try:
            return estado, json.loads(bruto)
        except ValueError:
            return estado, bruto

    def serie(self, puerto: str | None = None, baudios: int | None = None, timeout: float = 2.0):
        try:
            import serial  # type: ignore
        except ImportError as e:
            raise Bloqueo("falta pyserial (pip install pyserial)") from e
        puerto = puerto or self.config.get("puerto_serie")
        if not puerto:
            raise Bloqueo("no hay puerto serie en la configuración (puerto_serie)")
        try:
            return serial.Serial(puerto, baudios or self.config.get("baudios", 115200), timeout=timeout)
        except Exception as e:  # noqa: BLE001 - cualquier fallo al abrir es un bloqueo de entorno
            raise Bloqueo(f"no se puede abrir {puerto}: {e}") from e

    # --- intervención manual ----------------------------------------------------
    def instruccion(self, texto: str) -> None:
        self.pasos.append(f"(manual) {texto}")
        if not self.interactivo:
            raise Pendiente(texto)
        input(f"\n  ▶ {texto}\n    Pulsa Intro cuando esté hecho… ")

    def confirmar(self, pregunta: str) -> None:
        if not self.interactivo:
            raise Pendiente(pregunta)
        while True:
            r = input(f"\n  ¿{pregunta.rstrip('?').lstrip('¿')}? [s/n] ").strip().lower()
            if r in {"s", "si", "sí", "n", "no"}:
                break
        if r.startswith("s"):
            self.pasos.append(f"✔ (manual) {pregunta}")
            return
        obs = input("    ¿Qué has visto en su lugar? ").strip()
        if obs:
            self.observaciones.append(obs)
        raise Fallo(f"{pregunta} → no" + (f": {obs}" if obs else ""))


class Caso:
    def __init__(self, id_, titulo, requisitos, tipo, funcion):
        self.id, self.titulo, self.requisitos, self.tipo, self.funcion = id_, titulo, list(requisitos), tipo, funcion


def _tabla(lineas: list[str]) -> list[dict[str, str]]:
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


def leer_plan(ruta: Path) -> list[dict[str, str]]:
    seccion, lineas = None, []
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if linea.startswith("## "):
            seccion = linea[3:].strip().lower()
            continue
        if seccion == "casos":
            lineas.append(linea)
    return _tabla(lineas)


class Suite:
    def __init__(self, nombre: str, plan: str | None = None, salida: str | None = None) -> None:
        self.nombre, self.plan, self.salida = nombre, plan, salida
        self.casos: dict[str, Caso] = {}

    def caso(self, id_: str, titulo: str, requisitos=(), tipo: str = "automática"):
        def registrar(funcion):
            if id_ in self.casos:
                raise ValueError(f"caso duplicado: {id_}")
            self.casos[id_] = Caso(id_, titulo, requisitos, tipo, funcion)
            return funcion
        return registrar

    def variantes(self, id_: str, titulo: str, valores, requisitos=(), tipo: str = "automática"):
        """Un caso que se repite con cada valor (etiqueta, valor). Pasa solo si pasan todos; el informe lista los que fallan."""
        valores = list(valores)

        def registrar(funcion):
            def caso(ctx: Contexto):
                fallos = []
                for etiqueta, valor in valores:
                    try:
                        funcion(ctx, valor)
                        ctx.pasos.append(f"✔ variante «{etiqueta}»")
                    except Fallo as e:
                        fallos.append(f"«{etiqueta}»: {e}")
                ctx.paso(f"{len(valores) - len(fallos)} de {len(valores)} variantes correctas")
                if fallos:
                    raise Fallo(f"{len(fallos)} de {len(valores)} variantes fallan → " + " | ".join(fallos[:8])
                                + (" | …" if len(fallos) > 8 else ""))
            self.caso(id_, titulo, requisitos, tipo)(caso)
            return funcion
        return registrar

    def fuzz(self, id_: str, titulo: str, generador, iteraciones: int = 200, semilla: int = 1, requisitos=()):
        """Fuzzing reproducible: genera datos con generador(rng); la semilla queda en el informe para repetirlo."""
        def registrar(funcion):
            def caso(ctx: Contexto):
                usada = ctx.config.get("semilla_fuzz", semilla)
                rng = random.Random(usada)
                ctx.paso(f"fuzzing: {iteraciones} entradas, semilla {usada}")
                fallos = []
                for i in range(iteraciones):
                    dato = generador(rng)
                    try:
                        funcion(ctx, dato)
                    except Fallo as e:
                        fallos.append(f"iteración {i}, dato {dato!r:.120}: {e}")
                        if len(fallos) >= 5:
                            break
                if fallos:
                    raise Fallo(f"semilla {usada}: " + " | ".join(fallos))
            self.caso(id_, titulo, requisitos, "automática")(caso)
            return funcion
        return registrar

    def manual(self, id_: str, titulo: str, requisitos=(), pasos=(), esperado=(), tipo: str = "manual"):
        """Caso guiado: «manual» o «aceptación» (un escenario de uso completo, siguiendo el manual)."""
        def funcion(ctx: Contexto):
            for p in pasos:
                ctx.instruccion(p)
            for e in esperado:
                ctx.confirmar(e)
        self.caso(id_, titulo, requisitos, tipo)(funcion)

    def aceptacion(self, id_: str, titulo: str, requisitos=(), pasos=(), esperado=()):
        self.manual(id_, titulo, requisitos, pasos, esperado, tipo="aceptación")

    # --------------------------------------------------------------------------
    def ejecutar(self, argv=None) -> int:
        ap = argparse.ArgumentParser(description=f"Pruebas funcionales: {self.nombre}")
        ap.add_argument("--config", type=Path, help="JSON con url, puerto_serie, etc. (sin secretos)")
        ap.add_argument("--caso", action="append", default=[], help="ejecuta solo este caso (repetible)")
        ap.add_argument("--hasta-fase", help="ejecuta los casos de esta fase y anteriores (columna «Fase» del plan)")
        ap.add_argument("--nivel", choices=["fase", "entrega"], default="entrega",
                        help="fase: aplaza lo marcado «en entrega»; entrega: lo ejecuta todo (por defecto)")
        ap.add_argument("--solo-automaticas", action="store_true", help="no ejecuta casos manuales ni mixtos")
        ap.add_argument("--no-interactivo", action="store_true", help="lo manual queda como pendiente")
        ap.add_argument("--respuestas", type=Path, help="JSON con resultados manuales guiados por el agente")
        ap.add_argument("--entorno", default="", help="etiqueta del entorno probado (placa, URL, máquina)")
        ap.add_argument("--salida", type=Path, help="carpeta del informe (por defecto, la del plan)")
        ap.add_argument("--semilla", type=int, help="semilla del fuzzing, para repetir un fallo")
        a = ap.parse_args(argv)

        config = json.loads(a.config.read_text(encoding="utf-8")) if a.config else {}
        if a.semilla is not None:
            config["semilla_fuzz"] = a.semilla
        respuestas = json.loads(a.respuestas.read_text(encoding="utf-8")) if a.respuestas else {}
        interactivo = not a.no_interactivo and sys.stdin.isatty()
        plan = Path(self.plan) if self.plan else None
        filas_plan = leer_plan(plan) if plan and plan.is_file() else []
        avisos = []
        if self.plan and not filas_plan:
            avisos.append(f"No se pudo leer la tabla «Casos» del plan {self.plan}")
        ids_plan = [f.get("ID", "") for f in filas_plan if f.get("ID")]
        for i in self.casos:
            if ids_plan and i not in ids_plan:
                avisos.append(f"{i} está en el script pero no en el plan")

        inicio = dt.datetime.now()
        resultados = []
        orden_ids = ids_plan + [i for i in self.casos if i not in ids_plan]
        print(f"\nPruebas funcionales: {self.nombre}  ({'interactivo' if interactivo else 'no interactivo'})\n")
        for cid in orden_ids:
            caso = self.casos.get(cid)
            fila = next((f for f in filas_plan if f.get("ID") == cid), {})
            titulo = caso.titulo if caso else fila.get("Caso", "")
            tipo = caso.tipo if caso else fila.get("Tipo", "")
            reqs = caso.requisitos if caso else [r.strip() for r in fila.get("Requisitos", "").split(",") if r.strip()]
            r = {"id": cid, "caso": titulo, "requisitos": reqs, "tipo": tipo, "clase": fila.get("Clase", ""), "estado": NO_EJECUTADO,
                 "motivo": "", "pasos": [], "evidencias": [], "observaciones": [], "duracion_s": 0.0}
            resultados.append(r)
            r["fase"] = fila.get("Fase", "")
            if a.hasta_fase and r["fase"] and _num_fase(r["fase"]) > _num_fase(a.hasta_fase):
                r["estado"], r["motivo"] = FUERA, f"pertenece a {r['fase']}, posterior a {a.hasta_fase}"
                continue
            cuando = (fila.get("Cuándo", "") or ("en entrega" if tipo == "aceptación" else "siempre")).strip().lower()
            r["cuando"] = cuando
            if a.nivel == "fase" and cuando == "en entrega":
                r["estado"], r["motivo"] = APLAZADO, "se ejecuta en la entrega (nivel fase)"
                continue
            if caso is None:
                r["motivo"] = "está en el plan pero no implementado en el script"
                continue
            if a.caso and cid not in a.caso:
                r["motivo"] = "no seleccionado en esta ejecución"
                continue
            if a.solo_automaticas and tipo in TIPOS_PERSONA:
                r["motivo"] = "ejecución solo de automáticas"
                continue
            if cid in respuestas:
                resp = respuestas[cid]
                r["estado"] = resp.get("estado", NO_EJECUTADO)
                r["motivo"] = resp.get("motivo", "")
                r["observaciones"] = [resp["observaciones"]] if resp.get("observaciones") else []
                r["pasos"] = ["resultado registrado con guía del agente (--respuestas)"]
                print(f"  {cid}  {r['estado'].upper():<16} {titulo}  (respuesta guiada)")
                continue
            print(f"  {cid}  {titulo}")
            ctx = Contexto(config, interactivo)
            t0 = time.monotonic()
            try:
                caso.funcion(ctx)
                r["estado"] = PASA
            except Fallo as e:
                r["estado"], r["motivo"] = FALLA, str(e)
            except Bloqueo as e:
                r["estado"], r["motivo"] = BLOQUEADO, str(e)
            except Pendiente as e:
                r["estado"], r["motivo"] = PENDIENTE, f"requiere a una persona: {e}"
            except KeyboardInterrupt:
                r["estado"], r["motivo"] = NO_EJECUTADO, "interrumpido por el usuario"
                print("\n  Interrumpido.")
                break
            except Exception as e:  # noqa: BLE001 - un error del script no es un fallo del sistema
                r["estado"] = BLOQUEADO
                r["motivo"] = f"error del propio script: {type(e).__name__}: {e}"
                r["evidencias"].append(traceback.format_exc(limit=3))
            r["duracion_s"] = round(time.monotonic() - t0, 2)
            r["pasos"], r["observaciones"] = ctx.pasos, ctx.observaciones
            r["evidencias"] = ctx.evidencias + r["evidencias"]
            print(f"      → {r['estado'].upper()}" + (f": {r['motivo']}" if r["motivo"] else ""))
        for r in resultados:
            if r["estado"] == NO_EJECUTADO and not r["motivo"]:
                r["motivo"] = "no se llegó a ejecutar"

        estados = [r["estado"] for r in resultados if r["estado"] not in SIN_VEREDICTO]
        if FALLA in estados:
            veredicto, codigo = "no apto", 1
        elif estados and all(e == PASA for e in estados):
            veredicto, codigo = "apto", 0
        else:
            veredicto, codigo = "incompleto", 2

        version = config.get("version") or _git_version()
        plan_rel = self.plan
        if plan:
            try:
                plan_rel = plan.resolve().relative_to(Path.cwd()).as_posix()
            except ValueError:
                plan_rel = plan.as_posix()
        meta = {"suite": self.nombre, "plan": plan_rel, "fecha": inicio.isoformat(timespec="seconds"),
                "entorno": a.entorno or config.get("entorno", ""), "version": version,
                "ejecutado_por": _usuario(), "interactivo": interactivo, "veredicto": veredicto,
                "hasta_fase": a.hasta_fase or "", "nivel": a.nivel,
                "avisos": avisos}
        carpeta = a.salida or (Path(self.salida) if self.salida else (plan.parent if plan else Path(".")))
        carpeta.mkdir(parents=True, exist_ok=True)
        sello = inicio.strftime("%Y-%m-%d-%H%M%S")
        n = 1
        while (carpeta / f"informe-{sello}.md").exists():  # un informe nunca se sobrescribe
            n += 1
            sello = inicio.strftime("%Y-%m-%d-%H%M%S") + f"-{n}"
        ruta_md = carpeta / f"informe-{sello}.md"
        ruta_json = carpeta / f"resultados-{sello}.json"
        ruta_json.write_text(json.dumps({"meta": meta, "resultados": resultados}, ensure_ascii=False, indent=2),
                             encoding="utf-8")
        ruta_md.write_text(_informe(meta, resultados, filas_plan), encoding="utf-8")
        todos = [r["estado"] for r in resultados]
        cuenta = {e: todos.count(e) for e in ORDEN if todos.count(e)}
        print(f"\nVeredicto: {veredicto.upper()}  ·  " + " · ".join(f"{n} {e}" for e, n in cuenta.items()))
        print(f"Informe:   {ruta_md}\nDatos:     {ruta_json}")
        return codigo


def _num_fase(fase: str) -> int:
    m = re.search(r"\d+", fase or "")
    return int(m.group()) if m else 0


def _git_version() -> str:
    try:
        r = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def _usuario() -> str:
    try:
        return getpass.getuser()
    except Exception:  # noqa: BLE001
        return ""


def _celda(texto: str) -> str:
    return str(texto).replace("|", "\\|").replace("\n", " ")


def _informe(meta: dict, resultados: list[dict], filas_plan: list[dict]) -> str:
    estados = [r["estado"] for r in resultados]
    l = [f"# Informe de pruebas funcionales: {meta['suite']}", ""]
    l += [f"- **Plan:** `{meta['plan']}`" if meta["plan"] else "- **Plan:** —",
          f"- **Fecha:** {meta['fecha']}",
          f"- **Entorno:** {meta['entorno'] or '—'}",
          f"- **Versión probada:** {meta['version'] or '—'}",
          f"- **Ejecutado por:** {meta['ejecutado_por'] or '—'} · {'interactivo' if meta['interactivo'] else 'no interactivo'}",
          f"- **Ámbito:** {'hasta ' + meta['hasta_fase'] + ' (con regresión de las anteriores)' if meta.get('hasta_fase') else 'plan completo'}"
          f" · nivel {meta.get('nivel', 'entrega')}{' (UAT completa)' if meta.get('nivel') == 'entrega' else ''}",
          f"- **Veredicto:** **{meta['veredicto']}**", "",
          "## Resumen", "", "| Estado | Casos |", "|---|---|"]
    l += [f"| {e} | {estados.count(e)} |" for e in ORDEN if estados.count(e)]
    l += ["", "## Resultados", "", "| ID | Fase | Clase | Caso | Requisitos | Tipo | Estado | Duración |",
          "|---|---|---|---|---|---|---|---|"]
    for r in resultados:
        l.append(f"| {r['id']} | {r.get('fase') or '—'} | {r.get('clase') or '—'} | {_celda(r['caso'])} | "
                 f"{', '.join(r['requisitos']) or '—'} | {r['tipo']} | {r['estado']} | {r['duracion_s']} s |")
    clases = {}
    for r in resultados:
        if r["estado"] not in SIN_VEREDICTO and r.get("clase"):
            clases.setdefault(r["clase"], []).append(r["estado"])
    if clases:
        l += ["", "## Por clase de prueba", "", "| Clase | Casos | Pasan | Fallan |", "|---|---|---|---|"]
        for c in ["positiva", "límite", "inválida", "hostil", "robustez"]:
            if c in clases:
                l.append(f"| {c} | {len(clases[c])} | {clases[c].count(PASA)} | {clases[c].count(FALLA)} |")
    # cobertura de requisitos
    por_req: dict[str, list[dict]] = {}
    for r in resultados:
        if r["estado"] in SIN_VEREDICTO:
            continue
        for q in r["requisitos"]:
            por_req.setdefault(q, []).append(r)
    l += ["", "## Cobertura de requisitos", "", "| Requisito | Casos | Estado |", "|---|---|---|"]
    for q in sorted(por_req, key=lambda x: (re.sub(r"\d+", "", x), int(re.sub(r"\D", "", x) or 0))):
        es = [r["estado"] for r in por_req[q]]
        agregado = FALLA if FALLA in es else (PASA if all(e == PASA for e in es) else "sin completar")
        l.append(f"| {q} | {', '.join(r['id'] for r in por_req[q])} | {agregado} |")
    malos = [r for r in resultados if r["estado"] in {FALLA, BLOQUEADO}]
    l += ["", "## Fallos y bloqueos", ""]
    if not malos:
        l.append("Ninguno.")
    for r in malos:
        l += [f"### {r['id']} · {r['caso']} — {r['estado']}", "", f"**Motivo:** {r['motivo']}", ""]
        if r["pasos"]:
            l += ["**Pasos ejecutados:**", ""] + [f"{i}. {p}" for i, p in enumerate(r["pasos"], 1)] + [""]
        if r["observaciones"]:
            l += ["**Observado por el usuario:** " + "; ".join(r["observaciones"]), ""]
        for ev in r["evidencias"][-3:]:
            l += ["```text", ev.strip(), "```", ""]
    pend = [r for r in resultados if r["estado"] in {PENDIENTE, NO_EJECUTADO}]
    l += ["## Pendientes", ""]
    l += [f"- {r['id']} · {r['caso']}: {r['motivo']}" for r in pend] or ["Ninguno."]
    l += ["", "## Avisos", ""] + ([f"- {a}" for a in meta["avisos"]] or ["Ninguno."])
    l += ["", "## Valoración del probador", "",
          "_La completa el Probador funcional: conclusión y defectos (DEF-n) con severidad, pasos para "
          "reproducir, esperado y obtenido._", ""]
    return "\n".join(l)


if __name__ == "__main__":
    print(__doc__)
