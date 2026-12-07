import re
import subprocess
from pathlib import Path

FORMATS = ["analisis", "arquitectura", "seguridad-minimos", "acceso-empresa", "criterios-ingenieria", "tareas",
           "comite-decision", "pruebas-funcionales", "poc", "datos-modelado", "diseno-legacy",
           "documentacion-codigo", "documentacion-proyecto", "documentacion-usuario"]
PY = ["python", "python-basico", "python-logging", "python-patrones", "python-proyecto", "python-pruebas",
      "python-seguridad", "python-tipado", "python-version"]
NOTE = """> Texto original. Nombres de antes: «Analista funcional» es `analista`; «Ingeniero de diseño» y «Faseador», `arquitecto`; «Probador funcional», `probador`; «Cuestionador técnico», `cuestionador`. Un `*.instructions.md` de tecnología es hoy su regla en `.claude/rules/`. Los canales directos ya no existen: lo que haga falta va en la entrega.
"""
changes = []

def original(path):
    return subprocess.run(["git", "show", f"antes-de-ligero:{path}"], capture_output=True, check=True).stdout.decode("utf-8").replace("\r\n", "\n")

def refs(text):
    def target(m):
        name = m.group(2)
        if name == "proceso-comun":
            return "AGENTS.md"
        folder = "formatos" if name in FORMATS else "rules"
        return f".claude/{folder}/{name}.md" if m.group(1) else f"{name}.md"
    return re.sub(r"(\.github/instructions/)?\b([\w-]+)\.instructions\.md", target, text)

def swap(name, text, start, new):
    lines = text.split("\n")
    hits = [i for i, line in enumerate(lines) if line.startswith(start)]
    assert len(hits) == 1, (name, start, len(hits))
    if new is None:
        del lines[hits[0]]
    else:
        lines[hits[0]] = new
    changes.append(f"{name}: {start[:60]}")
    return "\n".join(lines)

def repl(name, text, old, new, optional=False):
    if old not in text:
        assert optional, (name, old)
        return text
    changes.append(f"{name}: {old[:60]}")
    return text.replace(old, new)

def body(name):
    text = original(f"copilot/instructions/{name}.instructions.md")
    match = re.match(r"\A---\n(.*?)\n---\n", text, flags=re.S)
    return (match.group(1) if match else ""), text[match.end() if match else 0:].lstrip("\n")

def save_format(name, text):
    title, rest = text.split("\n", 1)
    Path(f"plantilla/.claude/formatos/{name}.md").write_text(refs(f"{title}\n\n{NOTE}{rest}"), encoding="utf-8", newline="\n")

# ---- tareas
n = "tareas"; _, t = body(n)
t = swap(n, t, "| Aprobación del documento |", None)
t = repl(n, t, " El arnés no le deja cambiar nada más, y la bitácora solo admite añadir.", " La bitácora solo admite añadir.")
t = repl(n, t, " El arnés no le deja cambiar nada más.", "")
t = repl(n, t, "rompe el estado y rompe el arnés", "rompe el estado")
t = repl(n, t, " (con `--rol <tu rol>`, que el arnés comprueba)", " (con `--rol <tu rol>`)")
t = repl(n, t, "La edición a mano sigue limitada por campo como defensa de fondo, pero no es la vía normal.", "Editar a mano no es la vía normal.")
t = re.sub(r" \(`\.agentes/politica\.json`, sección `tareas`:.*?`null` quita el límite\)", " (5 archivos de producción y 200 líneas cambiadas, más sus pruebas)", t)
t = repl(n, t, "Al empezar un proyecto o en un cambio complejo se sube o se quita el límite en la política. ", "")
t = repl(n, t, "salvo que el usuario autorice adelantar tareas sin dependencias pendientes", "salvo las tareas sin dependencias pendientes")
t = repl(n, t, "y las tareas afectadas quedan `bloqueadas` hasta la respuesta.", "con el supuesto con el que se sigue. Solo queda `bloqueada` la tarea que, si se supone mal, obliga a rehacer o pierde datos.")
t = repl(n, t, "Solo una tarea a la vez, salvo autorización.", "Solo una tarea a la vez, salvo que sean independientes.")
t = repl(n, t, "aceptado | aceptado con reservas (<DEF-…>) | rechazado", "aceptado | aceptado con reservas (<DEF-…>) | pendiente | rechazado")
save_format(n, t)

# ---- comité (sin cambios: su única parada, que decida el usuario, está acordada)
save_format("comite-decision", body("comite-decision")[1])

# ---- pruebas funcionales
n = "pruebas-funcionales"; _, t = body(n)
t = swap(n, t, "4. **Revisión previa del programador", None)
t = swap(n, t, "5. Registra el rojo:", "4. Registra el rojo: `tools/tdd.py rojo <documento> T-n --pruebas <archivos> -- <orden de pruebas>`. Si la orden pasa sin implementar o no ejecuta ninguna prueba, el rojo no vale: las pruebas no prueban lo nuevo.")
t = swap(n, t, "6. Las pruebas no se tocan después.", "5. Las pruebas no se tocan después. `tools/tdd.py verde` compara su huella. Si el programador señala en su entrega una prueba incorrecta, la revisas: si tiene razón, la corriges y vuelves a registrar el rojo; si cambia el comportamiento esperado, además se le dice al usuario.")
t = re.sub(r"Es la UAT completa, y termina con su aceptación expresa[^\n]*", "Es la UAT completa. La aceptación del usuario se anota cuando la dé; mientras, queda «pendiente» y el trabajo sigue.", t)
t = swap(n, t, "- **Si no está especificado, se pregunta.**", "- **Si no está especificado, se pregunta, sin esperar.** El Probador no deduce el esperado de lo que hace el código: así solo se comprueba que el código hace lo que hace. Propone el esperado, lo marca como supuesto y sigue.")
t = repl(n, t, "con su origen y la aprobación del usuario.", "con su origen, y decírselo al usuario.")
t = repl(n, t, "se propone `tools/check_seguridad_codigo.py` y la auditoría de dependencias del proyecto, y sus informes se adjuntan.", "se ejecutan `tools/check_seguridad_codigo.py` y la auditoría de dependencias del proyecto, y sus informes se adjuntan.", optional=True)
save_format(n, t)

# ---- PoC
n = "poc"; _, t = body(n)
t = swap(n, t, "| El guardián (`tools/guardia.py`)", "| El hook de seguridad: secretos y órdenes peligrosas | El Orquestador y la clasificación del cambio |")
t = swap(n, t, "| Las órdenes con la autorización", "| Las reglas básicas de cada tecnología | Los contratos entre agentes |")
t = swap(n, t, "1. **Arranque.**", "1. **Arranque.** Mira `doc/poc/`. Si no hay ficha para lo que pide el usuario, la escribe con los valores por defecto (qué quiere demostrar, cómo sabremos que funciona, L1 con datos ficticios), pasa `check_poc.py`, se los enseña y **sigue sin esperar**; si el usuario corrige algo, ajusta la ficha.")
t = repl(n, t, "Solo se para a preguntar ante lo irreversible o caro: **borrar**, `git commit`, desplegar, subir firmware, instalar dependencias nuevas o meter una librería por CDN.", "Solo se para a preguntar ante lo irreversible o caro: **borrar**, `git commit`, desplegar o subir firmware. Una dependencia nueva o una librería por CDN se dice.")
t = swap(n, t, "   El encargo es el contrato mínimo", "   Del ayudante se resume la respuesta al usuario en dos líneas.")
t = repl(n, t, "**Si la PoC crece**, para y avisa:", "**Si la PoC crece**, avisa y sigue:")
t = swap(n, t, "Ejemplo completo en `ejemplos/poc-visor/`", None)
t = repl(n, t, "(`.github/instructions/`)", "(`.claude/rules/`)", optional=True)
t = repl(n, t, " (así no pregunta)", "")
t = repl(n, t, " y está autorizado", "", optional=True)
t = repl(n, t, " Está autorizado; no se monta el zip a mano con `py -c`.", " No se monta el zip a mano con `py -c`.")
save_format(n, t)

# ---- resto de formatos: solo referencias (se revisan abajo)
for n in ["datos-modelado", "diseno-legacy", "documentacion-codigo", "documentacion-proyecto", "documentacion-usuario"]:
    save_format(n, body(n)[1])

# ---- reglas de Python
for n in PY:
    head, t = body(n)
    globs = [g.strip() for g in re.search(r'applyTo:\s*["\'](.+?)["\']', head).group(1).split(",")]
    if n == "python":
        t = swap(n, t, "El proceso de trabajo (escala del cambio", "El proceso de trabajo está en `AGENTS.md`. Aquí solo va lo propio de Python. Cada regla está escrita en un único sitio.")
        t = repl(n, t, "Lo demás se pregunta.", "Lo demás se decide con criterio y se dice.")
        t = repl(n, t, "se pregunta cuál manda y se escribe la resolución", "se dice cuál se ha seguido y se escribe la resolución")
    if n == "python-pruebas":
        t = swap(n, t, "- Las pruebas no se ejecutan sin autorización", "- Las pruebas se ejecutan. El cierre dice qué pruebas se añadieron y el comando que las ejecuta.")
        t = repl(n, t, "o el usuario las autoriza", "o el usuario las pide")
    if n == "python-proyecto":
        t = swap(n, t, "- Si el proyecto no usa `src/`, el usuario añade", None)
        t = repl(n, t, "El arnés bloquea escribirlos.", "El hook de seguridad rechaza escribirlos.")
    for old, new in [("se proponen y se espera autorización", "se hacen cuando hacen falta y se dicen en la entrega"),
                     ("se pide autorización", "se dice en la entrega"), ("se espera autorización", "se dice en la entrega"),
                     ("requiere autorización", "se dice antes de hacerlo"), ("sin autorización", "sin decirlo"),
                     ("se ejecuta con autorización", "se ejecuta y se dice"), ("(comando con autorización)", ""),
                     ("mantenidas y autorizadas", "mantenidas")]:
        t = repl(n, t, old, new, optional=True)
    front = "---\npaths:\n" + "".join(f'  - "{g}"\n' for g in globs) + "---\n\n"
    Path(f"plantilla/.claude/rules/{n}.md").write_text(front + refs(t), encoding="utf-8", newline="\n")

# ---- herramientas
for name in ["ahora", "apex_empaquetar", "apex_validar", "check_acta", "check_comite", "check_poc", "check_tareas",
             "check_umbral_comite", "estado", "gestor_tareas", "linea_base", "version"]:
    t = original(f"tools/{name}.py")
    t = refs(t).replace("como en guardia.py", "como en el resto de herramientas")
    if name == "check_tareas":
        t = repl(name, t, 'inf.error(f"Fase {f} es entregable y su cierre no registra la «Aceptación» del usuario")',
                 'inf.aviso(f"Fase {f} es entregable y su cierre aún no registra la «Aceptación» del usuario")')
    if name == "gestor_tareas":
        t = repl(name, t, "El arnés exige que --rol sea el rol que llama. ", "")
    Path(f"plantilla/tools/{name}.py").write_text(t, encoding="utf-8", newline="\n")
Path("plantilla/tools/md.py").unlink()
Path("restore-changes.txt").write_text("\n".join(changes), encoding="utf-8")
print(len(changes), "líneas cambiadas respecto al original")
