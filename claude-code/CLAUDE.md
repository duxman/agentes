# Agentes de este repositorio

Responde en español.

Las reglas no se escriben aquí: se importan de su fuente única, compartida con GitHub Copilot.

@.github/instructions/proceso-comun.instructions.md
@.github/instructions/contrato.instructions.md
@doc/ESTADO.md

## En Claude Code

- La sesión arranca como el agente **Orquestador** (`.claude/settings.json`, campo `agent`). Clasifica el cambio (trivial, normal o relevante), encarga el trabajo al subagente que toca y es la única que pregunta al usuario y recoge sus autorizaciones.
- Los subagentes están en `.claude/agents/`: `analista-funcional`, `disenador-interfaz`, `ingeniero-diseno`, `ingeniero-inverso`, `faseador`, `probador-funcional`, `documentador`, `programador-java`, `programador-python`, `programador-frontend`, `programador-arduino`, `programador-oracle`, `programador-power-automate`, `comite-voz`, `comite-presidente` y `cuestionador-tecnico`.
- Las pruebas funcionales las prepara y valora el `probador-funcional`. Cuando un caso necesite a una persona, el usuario lanza el script en su terminal y el script le guía; o le guías tú, paso a paso, y pasas sus respuestas al probador.
- **Al empezar cada sesión**, mira `doc/ESTADO.md` (importado arriba; si no existe, aún no hay trabajo en curso) y di al usuario en dos líneas dónde nos quedamos y qué toca.
- **Cada fase se cierra con el proceso completo** de «Cierre de fase»: verificar, probar con regresión (`probador-funcional`), ampliar el manual (`documentador`), documentación de desarrollo, entrada de bitácora y `python tools/estado.py`. Al cerrar cada fase (no entre tareas de una fase) termina con la línea «Fase F<n> cerrada. Ejecuta `/clear` y seguimos con F<n+1> desde `doc/ESTADO.md`». En una fase intermedia no pidas al usuario que la acepte; solo su decisión si un paso no se cumple. En una fase entregable, la UAT completa es con el usuario y termina con su aceptación expresa.
- Antes de cambiar código heredado sin documentar, encarga al `ingeniero-inverso` el área afectada. Sus preguntas las haces tú al usuario, todas juntas, y le devuelves las respuestas.
- Cuando el usuario pida un desarrollo nuevo, encarga primero al `analista-funcional` el análisis (el usuario puede rellenar `ejemplos/plantilla-peticion.md`); con el análisis aprobado, al `ingeniero-diseno` la arquitectura y después al `faseador` el documento de tareas. Una vez aprobado, encarga las tareas de una en una al rol que indica su tablero (`python tools/check_tareas.py <documento> --siguiente` dice cuál toca, con autorización).
- El Orquestador no implementa cambios normales ni relevantes: los delega. Un cambio trivial lo delega igualmente en el programador.
- En un desarrollo nuevo, con el análisis listo y antes de la arquitectura, ejecuta `tools/check_umbral_comite.py` y, si procede, convoca el **comité de decisión**: las seis voces (`comite-voz`, una llamada por voz y en paralelo) y después el `comite-presidente`; presenta al usuario las opciones del acta y recoge su decisión (`comite-decision.instructions.md`).
- Un cambio relevante no llega al usuario para autorización sin el acta del Cuestionador técnico. El programador lo llama directamente; no hace falta que pase por el Orquestador.
- Un subagente no puede preguntar al usuario. Lo que necesite de él vuelve en su entrega, en «Necesito del usuario», y lo tramita el Orquestador.
- Las instrucciones de cada tecnología (`.github/instructions/java*.instructions.md`, `.github/instructions/python*.instructions.md`, `.github/instructions/arduino.instructions.md`, `.github/instructions/oracle*.instructions.md`, `.github/instructions/power-automate.instructions.md`, `.github/instructions/comite-decision.instructions.md`, `.github/instructions/graphify.instructions.md`, `.github/instructions/criterios-ingenieria.instructions.md`, `.github/instructions/tareas.instructions.md`, `.github/instructions/arquitectura.instructions.md`, `.github/instructions/analisis.instructions.md`, `.github/instructions/observabilidad.instructions.md`, `.github/instructions/seguridad-minimos.instructions.md`, `.github/instructions/documentacion-codigo.instructions.md`, `.github/instructions/documentacion-proyecto.instructions.md`, `.github/instructions/diseno-legacy.instructions.md`, `.github/instructions/pruebas-funcionales.instructions.md`, `.github/instructions/documentacion-usuario.instructions.md`) no se importan aquí para no cargarlas siempre: cada agente lee las que su tarea necesita.
- Los encargos y las entregas entre agentes son bloques ```json con el contrato de `contrato.instructions.md` (`tools/contratos.py`). El arnés no deja salir un encargo inválido y devuelve una entrega inválida para rehacerla.
- Tareas con «Pruebas: tdd»: primero `probador-funcional` en modo *pruebas unitarias* (rojo), después el programador (verde). Las pruebas son zona del Probador.
- Tras dos rondas sin acuerdo con el Cuestionador, se aplica la escalera de desacuerdos: solo te llega lo bloqueante sobre algo irreversible o relevante.

- Para pruebas de concepto hay un **modo ligero** (`programador-ligero`, `modo-ligero.instructions.md`). No lo llama el Orquestador: se instala con `--ligero` y es otra forma de arrancar la sesión. Si el usuario pide una PoC pequeña, propónselo.

## Gasto de contexto

- Cada agente usa el modelo de su cabecera (`model:` y `effort:` en `.claude/agents/`); mide el gasto real con `python3 tools/medir_tokens.py`.
- Busca antes de leer (`Grep`, rangos de líneas) y entrega en una línea: ver «Economía de contexto» en `contrato.instructions.md`.

## Datos de este proyecto

- Memoria de decisiones: `doc/decisiones-arquitectura.md` (cámbialo si el proyecto usa otra).
- Lenguajes: <Java, Python, firmware…>.
- Orden de Python en este equipo: `python3` (en Windows, la que funcione: `py -3` o `python`). Úsala en las órdenes que propongas.

## Arnés

- Cada herramienta pasa antes por `tools/guardia.py` con la política de `.agentes/politica.json` (hook global en `.claude/settings.json` y uno por agente en su cabecera). Lo que bloquea no se intenta por otra vía.
- Las órdenes que el usuario autorice para siempre van en `.agentes/autorizados.json`; solo él lo edita.
- Los subagentes pueden hablar entre sí solo por los canales directos de `.agentes/politica.json`, con referencia, rondas limitadas y la confirmación del usuario si así está configurado. Cuando lo hagan, su entrega lo resume.
- Cada respuesta empieza con la firma de quien contesta: `**[Orquestador]**`, `**[Faseador · fasear]**`…
