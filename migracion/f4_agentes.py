"""Fase 4: los programadores de cada tecnología, a partir de su texto original.

Los seis comparten estructura. COMMON son los cambios que valen para todos (si la línea existe);
SPECIFIC, los de cada uno. Lo que no aparece aquí se copia tal cual.
"""
from comun import *

NEED = ("- Lo que necesites de otro agente (una tarea que no puede hacerse como está escrita, una duda de arquitectura o del código heredado, "
        "una prueba que parece incorrecta, una interfaz compartida con otro programador) lo dices en tu entrega y el orquestador lo encarga.")
DEFECT = ("- Si te encargan un defecto, corriges solo ese defecto, dentro de su tarea, sin decisiones nuevas, y devuelves qué cambiaste. "
          "Si la corrección necesita una decisión relevante o salir de la tarea, no la haces: lo dices.")
ASK = "devuélvelo como una pregunta concreta en tu entrega, sin suponerlo"
STEP5 = ("5. Si el plan incluye borrar datos o funcionalidad que alguien usa, no lo borres sin decirlo antes: devuélvelo en tu entrega y haz el resto. "
         "Tener varios incrementos no pide permiso.")
STEP7 = "7. Los comandos se ejecutan; solo lo irreversible o caro (`AGENTS.md`) se consulta."

# (comienzo de línea, línea nueva o None para quitarla): se aplican si la línea existe
LINES = [
    ("- Puedes llamar al", None),
    ("- Te puede llamar el Probador", DEFECT),
    ("- Si te llama otro programador", None),
    ("- Quien te llama por un canal", None),
    ("**Si el encargo es *revisar pruebas***", None),
    ("5. Si el plan incluye borrado", STEP5),
    ("7. Si hace falta un comando, proponlo y espera.", STEP7),
    ("8. En un cambio relevante, pide al Cuestionador la verificación de cierre.", "8. En un cambio relevante, la verificación de cierre la lanza el orquestador."),
]

# (texto original, texto nuevo): se aplican donde aparezcan
TEXTS = [
    (", comandos solo con autorización", ""),
    ("no la cambias: preguntas al Ingeniero de diseño por `consulta-arquitectura` o bloqueas la tarea.", "no la cambias: bloqueas la tarea y lo dices en tu entrega."),
    ("no la cambias: preguntas al Ingeniero de diseño por `consulta-arquitectura`.", "no la cambias: lo dices en tu entrega."),
    ("Si algo no encaja, preguntas al Experto en bases de datos por `consulta-datos`; no cambias el modelo.", "Si algo no encaja, lo dices en tu entrega; no cambias el modelo."),
    ("sin su prueba de caracterización hecha, salvo autorización expresa del usuario.", "sin su prueba de caracterización hecha: si falta, pídela en tu entrega para el probador."),
    ("(el arnés no te deja y la huella lo detectaría). Si una prueba te parece incorrecta, se lo dices al Probador por el canal `prueba`; mientras tanto, no la rodeas.",
     "(el hook lo rechaza y la huella lo detectaría). Si una prueba te parece incorrecta, dilo en tu entrega; mientras tanto, no la rodees."),
    ("ejecuta su verificación con autorización", "ejecuta su verificación"),
    ("entonces la pones `bloqueada` y la devuelves al Faseador.", "entonces la pones `bloqueada` con el motivo."),
    ("haz una sola pregunta concreta", ASK),
    ("antes de pedir autorización", "(lo lanza el orquestador) antes de implementarlo"),
    (" Sigue el flujo de `orquestacion.instructions.md`.", ""),
    (" (`orquestacion.instructions.md`).", "."),
    (" (con autorización)", ""),
    ("propón los comandos del proyecto", "ejecuta los comandos del proyecto"),
    ("pide al Cuestionador la verificación de cierre", "la verificación de cierre la lanza el orquestador"),
    ("Qué rol hace cada tarea, el paso obligatorio por el Cuestionador técnico y los canales directos.", ""),
]

SPECIFIC = {
    "python": {"lines": [("**Canales directos**", NEED)], "texts": []},
    "java": {"lines": [("**Canales directos**", NEED)], "texts": []},
    "oracle": {
        "lines": [("**Canales directos**", NEED),
                  ("7. Si hace falta un comando, proponlo y espera. En Oracle",
                   "7. Los comandos se ejecutan, solo contra **desarrollo**: compilar, validar APEXlang y ejecutar las pruebas, sin preguntar; desplegar, liberar, "
                   "importar APEXlang y los scripts que cambian tablas con datos se consultan antes (`oracle-proyecto.md`). No uses herramientas MCP ni escribas en `dist/releases/`.")],
        "texts": [("Si algo no encaja, pregunta al Experto en bases de datos por `consulta-datos`; no cambias el modelo.",
                   "Si algo no encaja, dilo en tu entrega, para el experto-bd; no cambias el modelo.")],
    },
    "frontend": {
        "lines": [("**Canales directos**", NEED + "\n" + DEFECT),
                  ("5. Si el plan incluye borrado", STEP5)],
        "texts": [("si falta un dato que cambia el diseño, una sola pregunta concreta.", f"si falta un dato que cambia el diseño, {ASK}."),
                  ("no lo inventes: pregúntalo por el Orquestador al Diseñador de interfaz.", "no lo inventes: devuélvelo como pregunta en tu entrega, para el diseñador de interfaz.")],
    },
    "arduino": {
        "lines": [("**Canales directos**", NEED),
                  ("5. Si el plan incluye borrado",
                   "5. Si el plan incluye borrar funcionalidad o un cambio de riesgo en firmware (pin, conexión, tensión, protocolo, valor crítico), no lo hagas sin decirlo antes: "
                   "devuélvelo en tu entrega y haz el resto. Tener varias fases no pide permiso."),
                  ("7. Si hace falta un comando, proponlo y espera. Esto incluye",
                   "7. Los comandos se ejecutan: `pio run`, `pio test` y la compilación del firmware. Subir el firmware a una placa y las pruebas sobre el hardware se consultan antes; "
                   "una librería nueva (`pio lib install`) se dice en la entrega.")],
        "texts": [],
    },
    "power-automate": {
        "lines": [("**Canales directos**", NEED),
                  ("- Te puede llamar el Probador", DEFECT),
                  ("- Si te llama otro programador", None),
                  ("5. Si el plan incluye borrado", STEP5),
                  ("7. Si hace falta un comando, proponlo y espera. No uses", STEP7 + " No uses herramientas MCP.")],
        "texts": [],
    },
}

HEAD = {
    "python": ("Programa en Python una tarea concreta, con tipado, documentación y las pruebas en verde.", True),
    "java": ("Programa en Java (Spring Boot, Maven o Gradle) una tarea concreta, con Javadoc, cabecera de auditoría y las pruebas en verde.", True),
    "oracle": ("Programa en Oracle (SQL, PL/SQL, APEX con APEXlang y ORDS) una tarea concreta, con migraciones versionadas y utPLSQL en verde.", True),
    "frontend": ("Construye las pantallas web (HTML, CSS, JavaScript, plantillas) a partir de doc/interfaz/, con seguridad del cliente, accesibilidad y el estilo corporativo.", True),
    "arduino": ("Programa firmware para ESP32, ESP8266, Arduino y MicroPython una tarea concreta, con el pinout documentado y la compilación comprobada.", True),
    "power-automate": ("Escribe flujos de Power Automate en la nube: definición importable y receta de montaje a mano, revisadas con check_flujo. La prueba la hace una persona en su entorno.", False),
}


def apply_lines(text, pairs):
    rows, out, done = text.split("\n"), [], set()
    for row in rows:
        for start, new in pairs:
            if start not in done and row.startswith(start):
                done.add(start)
                row = new
                break
        if row is not None:
            out.append(row)
    return "\n".join(out)


for name, (description, tdd) in HEAD.items():
    t = cut_delivery(agent(f"programador-{name}"))
    spec = SPECIFIC[name]
    t = apply_lines(t, spec["lines"] + LINES)  # lo específico primero: gana a lo común con el mismo comienzo
    for old, new in spec["texts"]:
        t = repl(t, old, new)
    for old, new in TEXTS:
        t = t.replace(old, new)
    t = re.sub(r"\n{3,}", "\n\n", tidy(t, rows=False))
    head = f"description: {description}\ndisallowedTools: Agent" + ("\nskills:\n  - tdd" if tdd else "")
    save_agent(f"programador-{name}", head, t, "El bloque de cierre de `proceso-comun.md` va en «Hecho» y «Comprobado».")

print("Líneas a revisar a mano:")
for name in HEAD:
    blockers(AGENTS / f"programador-{name}.md")
