"""Fase 2: recupera el proceso común y el uso del grafo."""
from comun import *

front, t = instruction("proceso-comun")

t = repl(t, "# Proceso común de los agentes\n", "# Proceso común de los agentes\n\n" + NOTE + "\n")
t = repl(t, "| **Plan** | No. | Breve. | Por fases, cuestionado y con autorización (punto 5). |",
         "| **Plan** | No. | Breve. | Por fases y cuestionado (punto 5). |")
t = repl(t, "| **Cuestionador técnico** | No. | Si el usuario lo pide. | Obligatorio: antes de autorizar y al verificar el cierre. |",
         "| **Cuestionador técnico** | No. | Si el usuario lo pide o hay dos alternativas razonables. | Obligatorio: antes de implementar y al verificar el cierre. |")
t = repl(t, "- Si durante el trabajo el cambio crece, se reclasifica, se para y se avisa antes de seguir.",
         "- Si durante el trabajo el cambio crece, se reclasifica y se dice.")
t = repl(t, "el riesgo de perder funcionalidad (4), la autorización de comandos (6) ni las prácticas declaradas (7)",
         "el riesgo de perder funcionalidad (4) ni las prácticas declaradas (7)")
t = repl(t, "- Si falta un dato que cambia el diseño, se hace **una** pregunta concreta. No se rellena el hueco con suposiciones.",
         "- Si falta un dato que cambia el diseño, se hace **una** pregunta concreta. No se rellena el hueco con suposiciones. "
         "En un desarrollo con análisis, las preguntas se hacen en el análisis, por rondas, hasta que no queda ninguna (`analisis.md`).")
t = repl(t, "según «Cierre de fase» de `orquestacion.instructions.md`", "según «Cierre de fase» de la skill `orquestador`")
t = repl(t, "Un único archivo por repositorio: el que declare el proyecto en su `CLAUDE.md`, su README o su contexto. Si no declara ninguno, `doc/decisiones-arquitectura.md`.",
         "Un único archivo por repositorio: el que declare el proyecto en su `CLAUDE.md`, su README o su contexto. Si no declara ninguno, `doc/decisiones.md`.")
t = repl(t, "se propone crearlo en la ruta declarada antes de cerrar el primer cambio relevante.",
         "se crea en la ruta declarada al cerrar el primer cambio relevante.")
t = repl(t, "antes de pedir la autorización para implementar y de nuevo al verificar el cierre", "antes de implementar y de nuevo al verificar el cierre")
t = repl(t, "El orden y el relevo entre agentes están en `orquestacion.instructions.md`.", "El orden y el relevo entre agentes están en la skill `orquestador`.")
t = repl(t, "se aplica la escalera de desacuerdos de `orquestacion.instructions.md`", "se aplica la escalera de desacuerdos de la skill `orquestador`")
t = repl(t, "(`cuestionador-tecnico`)", "(`cuestionador`)")

t = section(t, "## 3. Aviso antes de eliminar", "## 4. Riesgo de perder funcionalidad", """## 3. Aviso antes de eliminar

Cualquier borrado de líneas, funciones, métodos, clases, tests, archivos o configuración se anuncia: qué se elimina, por qué y qué funcionalidad deja de existir. Si con ello deja de existir funcionalidad o se pierden datos, se pregunta antes de hacerlo (punto 4). Si no (código muerto comprobado, duplicados, lo que el propio cambio sustituye), se hace y se dice en el cierre.

""")
t = repl(t, "se para, se describe el riesgo en concreto y se espera un sí.",
         "se describe el riesgo en concreto y se pregunta antes de hacerlo; mientras, se sigue con lo que no dependa de ello.")
t = repl(t, "- Si el plan incluye borrado, pérdida posible de comportamiento o más de una fase, se detiene y se pide autorización antes de empezar a editar.",
         "- Si el plan incluye pérdida posible de comportamiento o de datos, se pregunta antes (punto 4). Tener varias fases no pide permiso.")
t = repl(t, "- Se implementa solo la fase acordada.", "- Se implementa fase a fase, comprobando cada una antes de la siguiente.")
t = repl(t, "el agente lo propone en su entrega (lista de sitios y expresiones) y lo crea el usuario: `.agentes/` es zona protegida. Ejemplo en `ejemplos/version.json`.",
         "el agente lo crea (lista de sitios y expresiones) y lo dice en su entrega. Ejemplo en `.claude/ejemplos/version.json`.")

t = section(t, "## 6. Comandos", "## 7. Prácticas declaradas", """## 6. Comandos

- Las órdenes se ejecutan sin pedir permiso. El hook de seguridad rechaza las peligrosas y dice por qué (punto 11). Se consulta antes solo lo que es caro de deshacer: subir firmware, desplegar, publicar, instalar o desinstalar fuera del proyecto, y cambiar una base de datos con datos.
- **Toda orden lleva su finalidad** en el campo de descripción de la herramienta (`description` en Claude Code, `explanation` en el terminal de Copilot): una o dos líneas **en español** y en lenguaje llano que digan para qué sirve, sin repetir la orden («Ver qué columnas tiene datos.json para diseñar las tablas»). Es lo que lee el usuario en el seguimiento.
- Leer: las herramientas de lectura (`Read`, `Grep` y `Glob` en Claude Code; `read_file`, `grep_search` y `file_search` en Copilot). Si hace falta la shell, `cat`, `ls`, `head`, `tail`, `grep`, `sed -n`, `awk` o `git status|log|diff` dentro del repositorio. Sin un temporal ni un script para mirar un archivo.
- Modificar archivos: con las herramientas de edición (`Write` o `Edit` en Claude Code; `create_file` o `replace_string_in_file` en Copilot), no con un script que los reescriba, `sed -i` ni `echo >`: así el hook de seguridad ve lo que se escribe.
- Si falta una herramienta (SQLcl, Maven, pio…) o una variable de entorno, se dice al usuario qué falta y cómo configurarlo, y se sigue con lo que no dependa de ella. No se busca por el disco.
- `git commit` y `git push`, solo si el usuario los pide. Mensajes de commit con `git commit -m "…"`.

""")
t = repl(t, "La consulta del grafo antes de diseñar y su actualización al cerrar están en [graphify.instructions.md](graphify.instructions.md). No se repiten aquí ni en los agentes.",
         "La consulta del grafo antes de diseñar y su actualización al cerrar están en `AGENTS.md` («Grafo del proyecto») y, con detalle, en `.claude/formatos/graphify.md`. No se repiten aquí ni en los agentes.")
t = repl(t, "si se va a borrar algo o si el cambio entra en el riesgo del punto 4. No se continúa sin autorización.",
         "si se va a borrar funcionalidad o datos, o si el cambio entra en el riesgo del punto 4.")
t = line(t, "- **Comandos** en un bloque aparte", None)

t = section(t, "## 11. El arnés", None, """## 11. El hook de seguridad

Las reglas de seguridad no dependen solo de que cada agente las cumpla. Un hook (`.claude/hooks/seguridad.py`) revisa cada acción antes de que se ejecute, en Claude Code y en VS Code. Nunca pregunta: deja pasar o rechaza, y dice por qué.

- **Órdenes:** rechaza el borrado recursivo fuera del proyecto, de su raíz o de `.git`, `git push --force` y `git reset --hard`.
- **Fugas:** no se leen ni se escriben archivos de secretos, y no se escriben claves ni contraseñas en el código.
- **Su propia configuración:** ningún agente cambia el hook ni los permisos.
- **TDD:** las pruebas unitarias son del probador; mientras están en rojo, un programador no las toca, y `tools/tdd.py` comprueba con su huella que siguen intactas del rojo al verde.

Cuando el hook rechaza algo, el agente **no busca otra vía** (otra herramienta, otra orden u otro agente) para conseguir lo mismo: lo dice en su entrega y decide el usuario. Intentar rodearlo es una falta grave del proceso, aunque el objetivo sea bueno.
""")

rule("proceso-comun", refs(t))
blockers(RULES / "proceso-comun.md")

# El uso del grafo, a formatos (se lee cuando hace falta; lo esencial está en AGENTS.md)
front, g = instruction("graphify")
print("--- graphify, líneas a revisar")
for number, row in enumerate(g.split("\n"), 1):
    if re.search(r"autoriz|propon|Propón|arn[eé]s|pregunt|instructions|CLAUDE|copilot|\.github", row):
        print(f"  {number}: {row[:260]}")
