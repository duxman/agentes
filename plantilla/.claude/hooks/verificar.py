"""Al terminar el turno, comprueba que lo desarrollado tiene su documentación.

Mira solo lo que cambió según git. Si falta algo, devuelve el trabajo al agente
(salida 2) una sola vez por cada lista de problemas: nunca entra en bucle ni pregunta.
También se puede lanzar a mano:  python .claude/hooks/verificar.py --mostrar
"""

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(os.environ.get("CLAUDE_PROJECT_DIR") or ".").resolve()
DOCUMENTED = (".py", ".java", ".sql", ".pks", ".pkb", ".cls", ".trigger")  # lo que revisa check_documentacion_codigo
CODE = DOCUMENTED + (".pl", ".pm", ".php", ".js", ".ts", ".tsx", ".ino", ".cpp", ".h", ".c")
SKIP = re.compile(r"^(\.claude|\.agentes|tools|referencias|node_modules|target|build|dist)/|(^|/)(tests?|pruebas)/|(^|/)test_[^/]*$|_test\.\w+$|Test\.java$|Tests?\.cls$")

# Carpeta de documentación -> validador y argumentos que van delante de la ruta.
VALIDATORS = [
    (r"^doc/analisis/.+\.md$", "check_analisis.py", [], "analisis"),
    (r"^doc/arquitectura/.+\.md$", "check_arquitectura.py", [], "arquitectura"),
    (r"^doc/diseno/.+\.md$", "check_diseno.py", [], "diseno-legacy"),
    (r"^doc/funcional/.+\.md$", "check_documento.py", ["funcional"], "documentacion-proyecto"),
    (r"^doc/tecnica/.+\.md$", "check_documento.py", ["diseno"], "documentacion-proyecto"),
    (r"^doc/datos/.+\.md$", "check_modelo_datos.py", [], "datos-modelado"),
    (r"^doc/pruebas/.+/plan\.md$", "check_plan_pruebas.py", [], "pruebas-funcionales"),
    (r"^doc/tareas/.+\.md$", "check_tareas.py", [], "tareas"),
    (r"^doc/comite/.+/voz-[^/]+\.md$", "check_comite.py", ["voz"], "comite-decision"),
    (r"^doc/comite/.+/acta-comite\.md$", "check_comite.py", ["acta"], "comite-decision"),
    (r"^doc/poc/.+\.md$", "check_poc.py", [], "poc"),
    (r"^doc/decisiones[^/]*\.md$", "check_acta.py", [], "criterios-ingenieria"),
    (r"^doc/preguntas/.+\.md$", "check_preguntas.py", [], "preguntas"),
    (r"^doc/MEMORIA\.md$", "check_memoria.py", [], "memoria"),
    (r"^doc/api/.+\.(json|ya?ml)$", "check_api.py", [], "rules/api"),  # el contrato de la API; su regla no es un formato
]

# Lo que no cuenta como «trabajo» al pedir la memoria de traspaso (formatos/memoria.md).
NOT_WORK = re.compile(r"^(\.claude|\.agentes|tools|referencias|graphify-out|\.venv|node_modules)/|^doc/(MEMORIA|ESTADO)\.md$|^(\.gitignore|AGENTS\.md|CLAUDE\.md)$")
ORIGIN = re.compile(r"\*\*Análisis de origen:\*\*.*?(doc/analisis/[^\s`)]+\.md)")
# Documentos de antes, guardados tal como llegaron (.claude/formatos/adoptar.md): no se validan ni se devuelven.
KEPT_AS_IS = re.compile(r"^doc/(.+/)?original/")


def open_analysis(name):
    """Aviso si un documento de arquitectura o de tareas parte de un análisis que no está cerrado."""
    try:
        match = ORIGIN.search((ROOT / name).read_text(encoding="utf-8", errors="replace"))
    except OSError:
        return ""
    if not match or not (ROOT / match.group(1)).is_file():
        return ""
    output = run("check_analisis.py", [match.group(1), "--cerrado"])
    reason = [line[7:] for line in output.splitlines() if line.startswith("ERROR  No está cerrado")]
    if not reason:
        return ""
    return (f"{name} parte de {match.group(1)}, que no está cerrado. {reason[0]}. "
            "No se diseña ni se programa sobre preguntas abiertas o supuestos.")


def changed():
    """Archivos nuevos o modificados según git. Lista vacía si no hay repositorio."""
    result = subprocess.run(
        ["git", "-c", "core.quotepath=false", "status", "--porcelain", "--untracked-files=all"],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if result.returncode != 0:
        return []
    names = [line[3:].split(" -> ")[-1].strip('"') for line in result.stdout.splitlines()]
    return [name for name in names if (ROOT / name).is_file()]


def run(tool, arguments):
    script = ROOT / "tools" / tool
    if not script.is_file():
        return ""
    result = subprocess.run(
        [sys.executable, str(script), *arguments], cwd=ROOT, capture_output=True, text=True,
        encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"}, timeout=60,
    )
    return (result.stdout + result.stderr).strip()[:1500] if result.returncode == 1 else ""


def memory_stale(files):
    """True si el trabajo cambió después de la última entrada de doc/MEMORIA.md (o esta no existe)."""
    has_tool = any(p.is_file() for p in (ROOT / "tools" / "memoria.py", Path(__file__).resolve().parents[1] / "tools" / "memoria.py"))
    work = [ROOT / f for f in files if not NOT_WORK.search(f) and not KEPT_AS_IS.search(f)]
    if not has_tool or not work:
        return False
    memory = ROOT / "doc" / "MEMORIA.md"
    return not memory.is_file() or memory.stat().st_mtime < max(w.stat().st_mtime for w in work)


def problems(files):
    found = []
    if memory_stale(files):
        found.append(
            "Falta anotar lo hecho para quien continúe en otro ordenador: "
            "python tools/memoria.py añadir --modo <modo> --agentes \"…\" --hecho \"…\" --siguiente \"…\" "
            "(.claude/formatos/memoria.md). Una línea basta."
        )
    code = [f for f in files if f.endswith(CODE) and not SKIP.search(f)]
    documented = [f for f in code if f.endswith(DOCUMENTED)]
    if documented:
        output = run("check_documentacion_codigo.py", documented)
        if output:
            found.append("Código sin documentar:\n" + output)
    if code and not any(f.startswith("doc/") or re.search(r"(^|/)(README|CHANGELOG|RELEASE_NOTES)[^/]*$", f) for f in files):
        found.append(
            "Ha cambiado el código y no la documentación del proyecto (doc/, README o CHANGELOG). "
            "Actualízala, o di en tu resumen por qué no hace falta."
        )
    for name in files:
        if KEPT_AS_IS.search(name):
            continue
        if re.search(r"^doc/(arquitectura|tareas)/.+\.md$", name):
            warning = open_analysis(name)
            if warning:
                found.append(warning)
        for pattern, tool, arguments, form in VALIDATORS:
            if re.search(pattern, name):
                output = run(tool, [*arguments, name])
                if output:
                    where = form if "/" in form else f"formatos/{form}"
                    found.append(
                        f"{name} no cumple su formato (.claude/{where}.md):\n{output}"
                    )
    return found


def main():
    show = "--mostrar" in sys.argv
    try:
        event = {} if show else json.loads(sys.stdin.buffer.read().decode("utf-8-sig") or "{}")
        if event.get("stop_hook_active"):
            return 0
        found = problems(changed())
        if show:
            sys.stdout.buffer.write(("\n\n".join(found) or "Todo en orden.").encode("utf-8") + b"\n")
            return 0
        if not found:
            return 0
        text = "Antes de terminar, revisa la documentación:\n\n" + "\n\n".join(found)
        text += "\n\nSolo se avisa una vez. Si algo no se puede corregir, dilo en el resumen.\n"
        folder = ROOT / ".agentes" / "registro"
        folder.mkdir(parents=True, exist_ok=True)
        if not (folder / ".gitignore").exists():
            (folder / ".gitignore").write_text("*\n", encoding="utf-8")
        mark, digest = folder / "verificar.txt", hashlib.sha1(text.encode("utf-8")).hexdigest()
        if mark.is_file() and mark.read_text() == digest:
            return 0
        mark.write_text(digest)
        sys.stderr.buffer.write(text.encode("utf-8"))
        return 2
    except Exception as error:  # un fallo del verificador no debe parar el trabajo
        sys.stderr.write(f"verificar.py fallo y no ha comprobado nada: {error!r}\n")
        return 0


if __name__ == "__main__":
    sys.exit(main())
