import re
import subprocess
from pathlib import Path

KEPT = ["analisis", "arquitectura", "seguridad-minimos", "acceso-empresa", "criterios-ingenieria"]
NOTE = """> Texto original. Nombres de antes: «Analista funcional» es `analista`; «Ingeniero de diseño» y «Faseador», `arquitecto`; «Probador funcional», `probador`; «Cuestionador técnico», `cuestionador`. Un `*.instructions.md` de tecnología es hoy su regla en `.claude/rules/`. Los canales directos ya no existen: lo que haga falta va en la entrega.
"""

def original(path):
    return subprocess.run(["git", "show", f"antes-de-ligero:{path}"], capture_output=True, check=True).stdout.decode("utf-8").replace("\r\n", "\n")

def swap(text, start, new):
    """Cambia la línea que empieza así."""
    lines = text.split("\n")
    hits = [i for i, line in enumerate(lines) if line.startswith(start)]
    assert len(hits) == 1, (start, len(hits))
    lines[hits[0]] = new
    return "\n".join(lines)

for name in KEPT:
    text = original(f"copilot/instructions/{name}.instructions.md")
    text = re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S).lstrip("\n")
    text = re.sub(r"(%s)\.instructions\.md" % "|".join(KEPT + ["pruebas-funcionales", "tareas"]), r"\1.md", text)
    title, rest = text.split("\n", 1)
    text = f"{title}\n\n{NOTE}{rest}"

    if name == "analisis":
        text = swap(text, "- **Preguntas en tandas cortas**",
                    "- **Preguntar sin parar.** Solo se pregunta lo que no se puede decidir con criterio, todo junto y con una respuesta propuesta. El trabajo no se detiene a esperarla: la propuesta queda como supuesto `SP-n`. La **tanda de seguridad** va entera, con una propuesta para cada área, según `seguridad-minimos.md`.")
        text = swap(text, "- **Seguridad: siempre se pregunta.**",
                    "- **Seguridad: siempre se plantea.** En toda aplicación empresarial el análisis lleva el nivel de seguridad (L1, L2 o L3) y la sección «Seguridad». Cada área lleva una propuesta; lo que el usuario no haya confirmado se marca con origen «supuesto» y se le enseña. Firmware: «no aplica (firmware)».")
        text = swap(text, "- Sección «Seguridad» con todas las áreas",
                    "- Sección «Seguridad» con todas las áreas, cada una con requisito verificable y origen. Un origen «supuesto» o «analista» avisa: queda sin confirmar. La fila Nivel coincide con la cabecera.")
        text = swap(text, "- Si alguien encuentra un hueco", "- Si alguien encuentra un hueco más tarde, lo dice en su entrega y el orquestador encarga el cambio al analista.")
        assert "check_analisis" in text
    if name == "seguridad-minimos":
        text = swap(text, "- **Siempre se pregunta.**",
                    "- **Siempre se plantea.** El Analista propone el nivel y cada respuesta del cuestionario y se las enseña al usuario. Lo que no confirme queda con origen «supuesto» y el trabajo sigue.")
        text = text.replace("(es la excepción a las cinco preguntas máximo de `analisis.md`)", "(sin detener el trabajo a la espera)")
        text = text.replace("lo de `observabilidad.instructions.md` más", "el registro de la aplicación más")
    if name == "arquitectura":
        text = text.replace("con autorización.", "y se dice en la entrega.")
        text = swap(text, "- **Programadores:**", "- **Programadores:** implementan dentro del componente de su tarea. Si una tarea no encaja en la arquitectura, no la cambian por su cuenta: lo dicen en su entrega.")
    if name == "acceso-empresa":
        text = swap(text, "Estas decisiones van por el carril", "Estas decisiones son de seguridad: se le enseñan al usuario en el resumen.")
    if name == "criterios-ingenieria":
        text = text.replace(" Este orden es también la regla de desempate de la escalera de desacuerdos (`orquestacion.instructions.md`).", " Es también el orden con el que el orquestador desempata.")
    Path(f"plantilla/.claude/formatos/{name}.md").write_text(text, encoding="utf-8", newline="\n")

for name in ("check_analisis", "check_arquitectura"):
    text = original(f"tools/{name}.py")
    text = re.sub(r"\.github/instructions/([\w-]+)\.instructions\.md", r".claude/formatos/\1.md", text)
    text = text.replace(".instructions.md", ".md").replace("como en guardia.py", "como en el resto de herramientas")
    if name == "check_analisis":
        # El único cambio de comportamiento: lo no confirmado avisa en lugar de impedir.
        old_start = text.index("        if origen in VACIO or ORIGEN_NO_VALE.match(origen):")
        old_end = text.index('        if f.get("Área", "").strip().lower().startswith("nivel")', old_start)
        text = text[:old_start] + '''        if origen in VACIO:
            errores.append(f"{sid}: sin origen")
        elif ORIGEN_NO_VALE.match(origen) or (decision.lower().startswith("no aplica") and "usuario" not in origen.lower()):
            avisos.append(f"{sid}: sin confirmar por el usuario («{origen}»); enséñaselo en el resumen")
''' + text[old_end:]
        text = text.replace("def revisar_seguridad(sec: dict[str, list[str]], nivel: str, errores: list[str], empresa: bool = False) -> int:",
                            "def revisar_seguridad(sec: dict[str, list[str]], nivel: str, errores: list[str], avisos: list[str], empresa: bool = False) -> int:")
        text = text.replace('mn.group(1).strip().lower() if mn else "", errores, empresa)', 'mn.group(1).strip().lower() if mn else "", errores, avisos, empresa)')
        text = text.replace("el nivel se pregunta siempre", "el nivel se plantea siempre")
        text = text.replace("y origen confirmado por el usuario.", "y origen. Lo no confirmado por el usuario avisa.")
    Path(f"plantilla/tools/{name}.py").write_text(text, encoding="utf-8", newline="\n")

def edit(name, old, new):
    path = Path(name)
    text = path.read_text(encoding="utf-8")
    assert old in text, (name, old[:60])
    path.write_text(text.replace(old, new, 1), encoding="utf-8", newline="\n")

agents = "plantilla/.claude/agents/"
path = Path(agents + "analista.md")
head = path.read_text(encoding="utf-8").split("Eres el analista.")[0]
path.write_text(head + """Eres el analista. Dices **qué** tiene que hacer el sistema, no cómo.

1. Lee `.claude/formatos/analisis.md` y, si hay usuarios, datos o servicios, `.claude/formatos/seguridad-minimos.md`. Mandan sus reglas y su estructura.
2. Mira el código y la documentación que ya existan (si hay `graphify-out/GRAPH_REPORT.md`, empieza por ahí).
3. Escribe `doc/analisis/<nombre>.md` y compruébalo con `python tools/check_analisis.py <archivo>`.
4. En tu entrega, junta lo que el usuario debería confirmar (preguntas, supuestos y seguridad), cada cosa con tu propuesta.
""", encoding="utf-8", newline="\n")

edit(agents + "arquitecto.md", "2. Escribe `doc/arquitectura/<nombre>.md` según `.claude/formatos/arquitectura.md`. Entre las alternativas está siempre la más simple que podría funcionar.",
     "2. Escribe `doc/arquitectura/<nombre>.md` según `.claude/formatos/arquitectura.md` (mandan sus reglas), midiendo cada decisión con `.claude/formatos/criterios-ingenieria.md`.")
edit(agents + "cuestionador.md", "leyendo el código afectado.", "leyendo el código afectado. Tu vara de medir es `.claude/formatos/criterios-ingenieria.md`.")
edit(agents + "revisor.md", "Busca, en este orden:", "Si hay usuarios, datos o servicios, contrasta con `.claude/formatos/seguridad-minimos.md`.\n\nBusca, en este orden:")
edit(agents + "probador.md", "No corriges el código:", "Con usuarios, datos o servicios, cubre además los casos de seguridad y los ataques de `.claude/formatos/seguridad-minimos.md`.\n\nNo corriges el código:")
skill = "plantilla/.claude/skills/orquestador/SKILL.md"
edit(skill, "1. `analista`. Si deja preguntas abiertas, hazlas todas juntas al presentar las opciones del paso 2.",
     "1. `analista`. Lo que haya que confirmar (preguntas, supuestos y seguridad) lo enseñas junto con las opciones del paso 2.")
edit(skill, "Anota la elección en el acta. `arquitecto`.", "Anota la elección en el acta y las confirmaciones en el análisis; lo no contestado queda como supuesto. `arquitecto`.")

# Pruebas con la estructura original.
test = Path("pruebas/test_control.py")
text = test.read_text(encoding="utf-8")
start, end = text.index("    def test_analysis_and_architecture(self):"), text.index("    def test_tasks_and_state(self):")
text = text[:start] + '''    def test_analysis_security_warns_but_does_not_stop(self):
        areas = ["Nivel", "Usuarios", "Autenticación", "Autorización", "Sesiones", "Datos", "Secretos", "Registro",
                 "Archivos", "Integraciones", "Límites", "Entornos"]
        rows = "".join(f"| SEG-{n} | {a} | {'L1' if a == 'Nivel' else 'x'} | se comprueba | supuesto |\\n" for n, a in enumerate(areas, 1))
        analysis = ("# Análisis: a\\n\\n- **Tamaño:** XS\\n- **Estado:** borrador\\n- **Nivel de seguridad:** L1\\n\\n"
                    "## Objetivo\\nSumar.\\n\\n## Requisitos funcionales\\n| ID | Requisito | Criterio de aceptación | Prioridad | Origen |\\n"
                    "|---|---|---|---|---|\\n| RF-1 | Suma | 2 y 3 dan 5 | imprescindible | usuario |\\n\\n"
                    "## Seguridad\\n| ID | Área | Decisión | Requisito verificable | Origen |\\n|---|---|---|---|---|\\n" + rows +
                    "\\n## Fuera de alcance\\nRestar.\\n")
        self.write("doc/analisis/a.md", analysis)
        code, out = self.check("check_analisis.py", "doc/analisis/a.md")
        self.assertEqual(code, 0, out)
        self.assertIn("sin confirmar", out)
        self.write("doc/analisis/a.md", analysis.replace("| SEG-5 | Sesiones", "| SEG-5 | Otra"))
        self.assertEqual(self.check("check_analisis.py", "doc/analisis/a.md")[0], 1)

    def test_formats_point_to_files_that_exist(self):
        folder = self.project / ".claude/formatos"
        for name in ("analisis", "arquitectura", "seguridad-minimos", "acceso-empresa", "criterios-ingenieria"):
            text = (folder / f"{name}.md").read_text(encoding="utf-8")
            for other in ("analisis", "arquitectura", "seguridad-minimos", "acceso-empresa", "criterios-ingenieria"):
                self.assertNotIn(f"{other}.instructions.md", text)

''' + text[end:]
test.write_text(text, encoding="utf-8", newline="\n")
