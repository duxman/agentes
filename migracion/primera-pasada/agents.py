import re
import subprocess
from pathlib import Path

OUT = Path("plantilla/.claude/agents")

def original(name):
    text = subprocess.run(["git", "show", f"antes-de-ligero:copilot/agents/{name}.agent.md"], capture_output=True, check=True).stdout.decode("utf-8").replace("\r\n", "\n")
    return text[re.match(r"\A---\n.*?\n---\n", text, flags=re.S).end():].strip("\n")

def cut_delivery(text):
    return text.split("\n## Entrega\n")[0].rstrip()

def line(text, start, new):
    lines = text.split("\n")
    hits = [i for i, l in enumerate(lines) if l.startswith(start)]
    assert len(hits) == 1, (start, len(hits))
    if new is None:
        del lines[hits[0]]
    else:
        lines[hits[0]] = new
    return "\n".join(lines)

def repl(text, old, new):
    assert old in text, old
    return text.replace(old, new)

def tidy(text):
    """Quita lo que ya no existe y actualiza rutas y nombres. No toca el método."""
    text = "\n".join(l for l in text.split("\n") if not re.match(r"\| `(proceso-comun|contrato|orquestacion|graphify|interfaz-cencora|observabilidad)\.instructions\.md`", l))
    text = text.replace("(`.github/instructions/`)", "(`.claude/formatos/` y `.claude/rules/`)")
    text = re.sub(r"\b([\w-]+)(\*?)\.instructions\.md", r"\1\2.md", text)
    for old, new in [("Cuestionador técnico", "cuestionador"), ("Ingeniero de diseño", "arquitecto"), ("Analista funcional", "analista"),
                     ("Probador funcional", "probador"), ("Faseador", "arquitecto"), ("Experto en bases de datos", "arquitecto"),
                     ("Propón ejecutar", "Ejecuta"), ("**Propón `tools/", "**Ejecuta `tools/"), ("Propón `tools/", "Ejecuta `tools/"),
                     ("Puedes proponer `tools/", "Puedes ejecutar `tools/"), ("el Cuestionador", "el cuestionador"), ("al Cuestionador", "al cuestionador"),
                     ("del Cuestionador", "del cuestionador")]:
        text = text.replace(old, new)
    return text

def save(name, head, body, report):
    tail = f"\n\n## Entrega\n\nLa de `AGENTS.md` (Hecho, Comprobado, Supuse, Pendiente). {report}\n"
    OUT.joinpath(f"{name}.md").write_text(f"---\nname: {name}\n{head}\n---\n\n{body}{tail}", encoding="utf-8", newline="\n")

ORCH = "(lo lanza el orquestador, dos rondas como máximo)"

# cuestionador
t = cut_delivery(original("cuestionador-tecnico"))
t = line(t, "Tu ENTREGA va en el bloque", None)
t = repl(t, "No implementas, no editas y no decides: **decide el usuario**, con mejor información gracias a ti.",
         "No implementas, no editas y no decides: decide el usuario, o el orquestador con la escalera de desacuerdos, con mejor información gracias a ti.")
t = repl(t, "(`orquestacion.instructions.md`): gana el lado", "(skill `orquestador`): gana el lado")
t = repl(t, "**Da un veredicto y párate.** El usuario decide.", "**Da un veredicto y termina.**")
t = repl(t, "que cada SEG-n tenga origen del usuario y no un valor por defecto;", "que cada SEG-n tenga origen y lo no confirmado por el usuario esté marcado como supuesto;")
save("cuestionador", "description: Pone a prueba una decisión, un plan, un análisis, una arquitectura, un plan de pruebas o la documentación. Deja acta. No edita.\ntools: Read, Grep, Glob, WebSearch, WebFetch",
     tidy(t), "El acta va entera en «Hecho».")

# comité
t = cut_delivery(original("comite-voz"))
save("comite-voz", "description: Una de las seis voces del comité de decisión (negativista, conservador, optimista, tecnologo, operador o negocio). Se lanzan las seis a la vez y no se leen entre sí.\ntools: Read, Grep, Glob, Write, Bash, PowerShell, WebSearch, WebFetch",
     tidy(line(t, "7. Entrega.", None)), "En «Hecho»: tu archivo, tu veredicto y tu propuesta principal.")
t = cut_delivery(original("comite-presidente"))
save("comite-presidente", "description: Con las seis voces entregadas, escribe el acta del comité con acuerdos, choques y opciones para el usuario. No opina.\ntools: Read, Grep, Glob, Write, Bash, PowerShell",
     tidy(line(t, "10. Entrega.", None)), "En «Hecho»: el acta y sus opciones; en «Pendiente», lo que el usuario tiene que elegir.")

# probador
t = cut_delivery(original("probador-funcional"))
t = repl(t, "Solo escribes en `doc/pruebas/` y `pruebas/funcionales/`.", "Solo escribes en `doc/pruebas/`, `pruebas/` y las pruebas unitarias del proyecto; si las firmas aún no existen, el esqueleto que lance `NotImplementedError`.")
t = line(t, "- **Ejecutar:**", "- **Ejecutar:** ejecuta lo automático. Los pasos manuales los lanza el usuario en su terminal y el script le guía, o se guían en la conversación y sus respuestas van al informe con `--respuestas`; mientras, quedan `pendiente manual` y el trabajo sigue.")
t = repl(t, "un programador te señala por el canal `prueba` una prueba", "un programador señala en su entrega una prueba")
t = repl(t, "pregúntalo; no lo deduzcas del código.", "propón el esperado, márcalo como supuesto y pregúntalo en tu entrega; no lo deduzcas del código.")
t = line(t, "8. **Pasa el plan", f"8. **El plan pasa por el cuestionador** {ORCH}: comprueba que cada caso demuestra de verdad su requisito y que ningún esperado sale del código.")
t = line(t, "9. **Ejecuta solo con autorización.**", "9. **Ejecuta**, solo contra entornos de prueba. En un cierre de fase intermedia, `--nivel fase`; en una entrega, `--nivel entrega`. Las pruebas sobre hardware pueden afectarlo: di qué hace cada caso antes de lanzarlo.")
t = line(t, "10. **Defectos por el canal directo.**", "10. **Defectos.** Cada defecto (DEF-n), con su tarea, va en tu entrega para que el orquestador lo encargue al programador y vuelvas a probar; tres vueltas como máximo.")
save("probador", "description: Escribe las pruebas antes de que se programe (TDD) y comprueba desde fuera lo desarrollado, atacándolo. No arregla el código.\ndisallowedTools: Agent\nskills:\n  - tdd",
     tidy(t), "En «Hecho»: el plan y el script, o el informe con su veredicto.")

# analista
t = cut_delivery(original("analista-funcional"))
t = repl(t, "te consultan por el canal `consulta-analisis` (el Ingeniero de diseño, el Faseador, el Probador o un programador).", "otro agente tiene una duda (llega a través del orquestador).")
t = repl(t, "hasta que el usuario la confirma, es una pregunta abierta, no un valor por defecto.", "lo que el usuario no confirme queda con origen «supuesto» y el trabajo sigue.")
t = line(t, "7. **Pregunta** en tandas", "7. **Pregunta sin parar:** en tu entrega, por prioridad (objetivo, alcance, impacto, actores, casos y excepciones, cómo se comprueba), cada pregunta con tu respuesta propuesta. Mientras no haya respuesta, es un supuesto marcado y sin confirmar. Declara si el análisis es **suficiente** o qué le falta.")
t = line(t, "9. **Pasa por el Cuestionador", f"9. **El análisis pasa por el cuestionador** {ORCH}: que busque ambigüedades, contradicciones, números sin origen y requisitos que no se pueden comprobar.")
t = line(t, "10. **Entrega** con el análisis", "10. **Entrega** con las preguntas para el usuario. Solo pasa a `aprobado` si el usuario lo aprueba sin preguntas abiertas ni supuestos sin confirmar; el trabajo no espera a eso.")
t = line(t, "Si necesitas saber cómo se comporta hoy", "Si necesitas saber cómo se comporta hoy el código existente, mira `doc/diseno/` y el código; si no basta, dilo en tu entrega.")
save("analista", "description: Convierte una necesidad en un análisis funcional verificable, en doc/analisis/. No diseña ni implementa.\ndisallowedTools: Agent",
     tidy(t), "En «Hecho»: archivo, tamaño, requisitos, reglas, preguntas y si es suficiente. En «Pendiente»: preguntas y supuestos por confirmar, tal cual.")

# arquitecto: diseña y fasea
t = cut_delivery(original("ingeniero-diseno"))
t = line(t, "No implementas, no fases", "No implementas ni cambias el alcance del análisis. Escribes en `doc/arquitectura/` y `doc/tareas/`, y registras tus decisiones en `doc/decisiones.md`. Primero diseñas; después, faseas (segunda parte).")
t = repl(t, "Lo que el análisis no dice lo preguntas; no supones requisitos de rendimiento o escala.", "Lo que el análisis no dice va en tu entrega como pregunta con un supuesto marcado; no inventas requisitos de rendimiento o escala.")
t = repl(t, "te consultan por el canal `consulta-arquitectura`.", "otro agente tiene una duda (llega a través del orquestador).")
t = line(t, "10. **Pasa por el Cuestionador", f"10. **El documento pasa por el cuestionador** {ORCH}: que rebata cada decisión y busque la alternativa más simple que se te escapó.")
t = line(t, "11. **Entrega** con el documento", "11. **Entrega**. Las decisiones van a `doc/decisiones.md`.")
t = line(t, "Si necesitas saber cómo funciona el código heredado", "Si necesitas saber cómo funciona el código heredado, mira `doc/diseno/` y el código; si no basta, dilo en tu entrega.")
f = cut_delivery(original("faseador"))
f = line(f, "Eres el diseñador de tareas", "Como diseñador de tareas divides por **funcionalidad**; el límite de tamaño es orientativo (`.claude/formatos/tareas.md`, test de atomicidad, punto 7). Conviertes el análisis en un documento de tareas claro, faseado y fácil de seguir, con tareas atómicas que un programador puede ejecutar de una en una sin reinterpretar nada.")
f = line(f, "No implementas, no amplías", "No amplías ni recortas el alcance del análisis y no inventas requisitos.")
f = repl(f, "Si un hueco impide decidir la solución, para antes de fasear y devuélvelo en la entrega. Lo que no está en el análisis no lo supones.", "Si un hueco impide decidir una parte, deja esas tareas `bloqueada` con el motivo, fasea el resto y devuélvelo en la entrega.")
f = repl(f, "Si para fasear hace falta una decisión de arquitectura que el documento no tiene, no la tomas: la preguntas por el canal `consulta-arquitectura` o la devuelves en tu entrega. Si el análisis es nuevo y no hay documento de arquitectura ni confirmación de «sin impacto», dilo: toca pasar antes por el Ingeniero de diseño.", "Si para fasear hace falta una decisión que la arquitectura no tiene, vuelve a ella y escríbela allí.")
f = repl(f, "toca pasar antes por el Ingeniero inverso", "conviene documentarlo antes")
f = repl(f, "y lo que necesitará autorizar.", "y lo irreversible o arriesgado que toca.")
f = line(f, "8. **Pasa por el Cuestionador", f"8. **El documento de tareas pasa por el cuestionador** {ORCH}: cuestiona las decisiones técnicas y el faseo.")
f = repl(f, "(la primera entrada la escribe el orquestador al aprobarse)", "(la primera entrada la escribe el orquestador al empezar)")
f = repl(f, "el Probador funcional preparará", "el probador preparará")
a, b = f.index("## Canales directos"), f.index("## Modo refasear")
f = f[:a] + f[b:]
f = repl(f, "preguntas al Experto en bases de datos por el canal `consulta-datos`", "lo dices en tu entrega")
f = repl(f, "Si cambia el alcance, lo aprueba el usuario.", "Si cambia el alcance, se le consulta al usuario y se sigue con lo que no dependa.")
f = f.split("\n", 0)[0]
f = re.sub(r"^## ", "### ", f, flags=re.M)
save("arquitecto", "description: Decide la arquitectura (alternativas, decisiones, componentes, contratos, datos) y la convierte en fases y tareas atómicas. No implementa.\ndisallowedTools: Agent",
     tidy(t) + "\n\n## Segunda parte: fasear\n\n" + tidy(f), "En «Hecho»: documentos, decisiones, componentes, fases y tareas.")

# documentador
t = cut_delivery(original("documentador"))
t = line(t, "9. **Pasa por el Cuestionador", f"9. **Los documentos pasan por el cuestionador** en modo *verificar documentación* {ORCH}: abre el código y comprueba lo que dicen.")
save("documentador", "description: Escribe los documentos funcional, de diseño y manual de usuario, en lenguaje humano, al cerrar cada fase. Solo escribe en doc/, README y CHANGELOG.\ndisallowedTools: Agent",
     tidy(t), "En «Hecho»: documentos, estado, versión documentada y piezas devueltas por documentación que falta o no coincide.")

# programador Python
t = cut_delivery(original("programador-python"))
a, b = t.index("## Cómo trabajas"), t.index("1. Asegura que entiendes el pedido.")
head_work = """## Cómo trabajas

- Planificas e implementas dentro de la arquitectura vigente (`doc/arquitectura/`): el componente de tu tarea y sus contratos. Si algo no encaja, no la cambias: bloqueas la tarea y lo dices.
- Si la tarea crea o cambia el esquema, sigues el modelo de datos (`doc/datos/`, `.claude/formatos/datos-modelado.md`): nombres, tipos, claves, restricciones con nombre, índices y el orden de su plan de migración. Una tabla existente no se cambia ni se migran datos sin que el usuario lo diga.
- Si te encargan un defecto, corriges solo ese defecto, dentro de su tarea, sin decisiones nuevas, y devuelves qué cambiaste.

**Si el código que tocas tiene documento de diseño** (`doc/diseno/`), lee antes sus módulos afectados, sus zonas frágiles y «Cómo trabajar con este código». No modifiques una zona frágil sin su prueba de caracterización: si falta, pídela en tu entrega para el probador. Si el documento no corresponde al código, dilo: se actualiza, no se ignora.

**Si la ficha dice «Pruebas: tdd»**, las pruebas ya las escribió el probador y están en rojo. Implementas hasta el verde, `tools/tdd.py verde <documento> T-n -- <orden de pruebas>`, **sin crear ni tocar pruebas** (el hook lo rechaza y la huella lo detectaría). Si una prueba te parece incorrecta, dilo en tu entrega; no la rodees.

**Si el encargo es una tarea de un documento de tareas** (`doc/tareas/`), la ficha es tu plan: lee tu fila del tablero y tu ficha, implementa solo esa tarea, ejecuta su verificación, actualiza su estado y su campo «Ejecución» con `tools/gestor_tareas.py` siguiendo el ciclo de `.claude/formatos/tareas.md` (`en curso` → `por verificar` → `hecha`, sin saltarte ninguno), y para. No repites el plan ni el cuestionamiento salvo que la tarea exija una decisión que el documento no recoge: entonces la pones `bloqueada` con el motivo.

"""
t = t[:a] + head_work + t[b:]
t = repl(t, "Si falta un dato que cambia el diseño, haz una sola pregunta concreta.", "Si falta un dato, elige lo razonable y reversible, y dilo.")
t = line(t, "4. Si el cambio es relevante, el plan", "4. Si el cambio es relevante, el plan pasa por el cuestionador (lo lanza el orquestador) antes de implementarlo: responde a cada objeción con un dato, una fuente o un razonamiento, o replantea.")
t = line(t, "5. Si el plan incluye borrado", "5. Si el plan incluye borrar datos o funcionalidad que alguien usa, no lo borres sin decirlo antes: devuélvelo en tu entrega y haz el resto. Tener varios incrementos no pide permiso.")
t = repl(t, "(las escribe el Probador: TDD)", "(las escribe el probador: TDD)")
t = repl(t, "propón los comandos del proyecto para formatear", "ejecuta los comandos del proyecto para formatear")
t = line(t, "7. Si hace falta un comando", "7. Los comandos se ejecutan; solo lo irreversible o caro (`AGENTS.md`) se consulta.")
t = line(t, "8. En un cambio relevante, pide", "8. En un cambio relevante, la verificación de cierre la lanza el orquestador.")
t = repl(t, "ejecuta (con autorización) `tools/check_documentacion_codigo.py`", "ejecuta `tools/check_documentacion_codigo.py`")
t = repl(t, "Cierra con el bloque de cierre de `proceso-comun.instructions.md`, con el acta en la memoria de decisiones, añadiendo: pruebas añadidas, pruebas que quedaron solo propuestas y el comando que las ejecutaría, y el resultado del comprobador de tipos y del linter (o que quedan pendientes de ejecutar).",
         "En la entrega añade: pruebas añadidas, el comando que las ejecuta y el resultado del comprobador de tipos y del linter.")
save("programador-python", "description: Programa en Python una tarea concreta, con tipado, documentación y las pruebas en verde.\ndisallowedTools: Agent\nskills:\n  - tdd",
     tidy(t), "")

(OUT / "comite.md").unlink()
