---
applyTo: 'doc/comite/**'
name: "Comité de decisión"
description: "Use when convening, running or writing up the decision committee that debates an analysis (or a relevant change) before design or programming: seis voces independientes (negativista, conservador, optimista de futuro, tecnólogo, operador y negocio), cada una con su lente de evidencia, sus supuestos cuestionados, hallazgos con solución, riesgos sin solución aparte y su veredicto, y un presidente que sintetiza con citas verificables, sin opinar, y deja las opciones al usuario, que decide."
---

# Comité de decisión

Decidido por el usuario el 2026-11-19 y endurecido el mismo día tras rebatirlo. Antes de pasar del análisis al diseño o a la programación, **seis voces con sensibilidades distintas** examinan lo que se va a construir y un **presidente** pone sus posturas delante del usuario, que decide. No sustituye al Cuestionador técnico: el comité examina **qué conviene hacer** (la decisión); el Cuestionador examina **si el plan, el diseño y el cierre están bien hechos** (la ejecución).

**Qué es y qué no es.** Es un **generador de ángulos y de compromisos**, no un tribunal ni una fuente de verdad. Seis voces del mismo modelo pueden compartir un punto ciego: que varias coincidan **no es evidencia**, y el apoyo de opiniones no sustituye a un dato. Por eso el comité se apoya en lentes de evidencia distintas, en citas verificables y en que decida el usuario.

## Cuándo se convoca

El Orquestador ejecuta `py -3 tools/check_umbral_comite.py <análisis>` y convoca **si se cumple al menos un criterio**: integraciones o contratos con sistemas externos; datos personales; más de ocho requisitos funcionales; nivel de seguridad L2 o L3; o decisión de arquitectura abierta en el análisis. Si no se cumple ninguno, **dice «no convoco» y por qué**, y el usuario puede forzarlo.

- **En el análisis de un desarrollo nuevo**, una vez escrito (con sus preguntas abiertas contestadas) y **antes de encargar el diseño**.
- **En un cambio relevante** sin análisis previo, antes del plan del programador.
- **A petición del usuario**, siempre y sin umbral.
- **No** en un cambio trivial ni en uno normal.

## Las seis voces

Cada voz tiene un sesgo **declarado**: es su trabajo verlo con honradez y exagerarlo lo justo, no repartir ecuanimidad (el presidente no la reparte tampoco: pone las posturas delante). Ninguna adula. **Sí reconoce, con evidencia, lo que funciona**, y lo dice en su sección propia.

| Voz (modo) | Sensibilidad | Se pregunta | Lente: lo que lee primero |
|---|---|---|---|
| **Negativista** (`voz negativista`) | Todo lo que puede salir mal | «Estamos a seis meses y esto ha fracasado: ¿por qué?» (pre-mortem) | Supuestos, restricciones, preguntas abiertas y riesgos del análisis: lo que da por hecho |
| **Conservador** (`voz conservador`) | Lo simple, probado y mantenible | «¿Cuál es lo más sencillo que ya sabemos hacer y resuelve el problema?» | El código, los documentos y las decisiones que ya existen: qué se puede reutilizar o recortar |
| **Optimista de futuro** (`voz optimista`) | Hacia dónde puede crecer | «¿Qué será esto dentro de dos años y qué decisión de hoy le cierra puertas?» | La petición original, `doc/ESTADO.md` y lo pendiente: hacia dónde va el producto. Nombra también el riesgo de construir de más |
| **Tecnólogo** (`voz tecnologo`) | La mejor solución técnica, aunque sea compleja | «¿Cuál es la solución técnicamente más sólida y qué merece la pena sofisticar?» | La arquitectura vigente, la política de versiones y las restricciones del entorno (LTS, sin MCP, entorno aislado…); no propone nada que el entorno no admita |
| **Operador** (`voz operador`) | Quien lo mantiene y lo soporta | «Un lunes a las 8:00 falla: ¿quién se entera, cómo lo diagnostica y cómo lo arregla?» | Requisitos no funcionales, seguridad (SEG-n), entornos y despliegue, trazas y la política del arnés |
| **Negocio** (`voz negocio`) | El valor para quien lo pide | «¿Esto resuelve el problema de verdad, lo van a usar y vale lo que cuesta?» | La petición original, los casos de uso, las reglas de negocio, los requisitos funcionales y «Fuera de alcance» |

Reglas comunes:

- **Cada voz parte de lo mismo** (el análisis o el plan, `CLAUDE.md`, las restricciones del entorno y la memoria de decisiones) **y lee primero lo de su lente**. Sin el historial de la conversación.
- **Cada voz cuestiona el marco**: tiene que decir qué supuestos del análisis pone en duda, no solo qué falla dentro de él.
- **Cada hallazgo lleva su solución.** Un problema sin solución no es un hallazgo (igual que en el Cuestionador). Pero un riesgo real **sin solución conocida** no se tapa con un parche ni se descarta: va a su lista aparte, «Riesgos sin solución», y llega siempre al usuario como decisión explícita (ver abajo).
- **Las soluciones genéricas son una señal de alerta**: «añadir un log», «documentar el riesgo», «hacer una prueba manual» no resuelven nada por sí solas. El validador las avisa; la voz las sustituye por algo concreto o las manda a «Riesgos sin solución».
- **Cada voz puede decir «en contra»**, pero un «en contra» sin alternativa no cuenta como propuesta.
- **Las voces no se leen entre sí.** Seis llamadas cortas en paralelo, sin rondas de réplica.
- **Cada voz escribe una página**, no un ensayo.

## Formato de una voz

Archivo `doc/comite/<tema>/voz-<nombre>.md`, con `<nombre>` en `negativista`, `conservador`, `optimista`, `tecnologo`, `operador` o `negocio`. Cabecera con `Tema`, `Voz` y `Fecha`, y las secciones, en este orden:

1. **Postura en una frase.**
2. **Supuestos del análisis que cuestiono:** tabla `| S-n | Supuesto | Por qué lo cuestiono |`, o «Ninguno» con lo que se comprobó.
3. **Lo que funciona y conviene conservar:** lo que el análisis o lo existente hace bien, con la evidencia (dónde se ve). «Nada que destacar» con el motivo si es el caso. No es un elogio: es lo que no se debe romper.
4. **Lo que veo:** tabla `| H-n | Gravedad | Hallazgo |` (gravedad: Crítico, Importante, Menor).
5. **Lo que propongo:** tabla `| P-n | Resuelve | Propuesta | Coste | Gana | Pierde |`, y debajo `Mi propuesta principal: P-n` (la elige la voz, no el presidente). **Cada H-n está resuelto por al menos una P-n.**
6. **Riesgos sin solución:** tabla `| R-n | Gravedad | Riesgo | Por qué no se conoce solución |`, o «Ninguno».
7. **Lo que cambiaría mi voto:** el dato o la prueba que la haría cambiar de postura.
8. **Lo que no sé:** lo que no ha podido comprobar.
9. **Veredicto:** `Veredicto: a favor | a favor con condiciones | en contra`, con una frase; si es «con condiciones» o «en contra», la frase dice **qué exige** para no estar en contra.

## El presidente

Sintetiza, **no opina**. Lee las seis voces y escribe `doc/comite/<tema>/acta-comite.md`. Todo lo que atribuye a una voz lleva una **cita verificable** con el formato `voz:H-1`, `voz:P-2` o `voz:R-1` (por ejemplo `operador:P-1`), y las citas literales van entre «».

1. **Tema y fuentes:** qué se examinó y qué se leyó, y la frase fija: «Esto es un generador de ángulos y compromisos, no un tribunal: que varias voces coincidan no es evidencia».
2. **Posturas:** tabla `| Voz | Veredicto | Su propuesta principal |` con las seis voces. La propuesta principal es la que **la voz marcó**, con su `P-n`.
3. **Condiciones y vetos:** tabla `| Voz | Qué exige para no estar en contra | Cita literal |` con una fila por cada voz que no está «a favor» sin más. **La cita es literal** de su archivo (el validador la busca).
4. **Acuerdos:** lo que proponen varias voces o ninguna contradice, con las citas.
5. **Contradicciones fácticas:** dos voces que afirman hechos incompatibles sobre el análisis o el entorno. Las resuelve el presidente citando el análisis, sin opinar; si no puede, pasan a «Preguntas abiertas». «Ninguna» si no hay.
6. **Choques:** cada desacuerdo real (propuesta A frente a B) con las citas de las dos voces y qué cuesta cada lado. Distingue un choque real de un mismo compromiso visto desde dos horizontes.
7. **Opciones para el usuario:** dos o tres, como `### Opción A · <título>`, cada una con `Incluye:` (las propuestas que la forman, con sus citas), `A favor:`, `En contra:` (las voces), coste, riesgo principal y a qué renuncia. **Una de ellas es siempre la opción «mínima» o de menor riesgo** (`Opción B · mínima`), aunque tenga poco apoyo. Las opciones pueden ordenarse por apoyo (es un hecho), pero el orden no oculta la mínima. Si las seis coinciden, una sola opción y lo dice.
8. **Riesgos sin solución:** **todos** los R-n de las voces, con su cita, cada uno marcado como decisión del usuario: «aceptar el riesgo por escrito o replantear». «Ninguno» solo si no hay.
9. **Preguntas abiertas:** lo que el comité no puede resolver y necesita del usuario.
10. **Cambios para el análisis:** tabla `| Cambio | Tipo | Origen |`, con `Tipo` = `ampliación` (añade sin tocar lo acordado) o `reapertura` (cambia algo que el análisis daba por cerrado), y su cita.
11. **Decisión:** `Decide: el usuario`. Cuando decide, se anota su elección, las voces que la defendieron y las que no, y la razón que dé.

El presidente no aplica su criterio: no elige una opción, no pondera por simpatía, no suaviza a una voz y no cambia la propuesta principal que ella marcó.

## Cómo lo conduce el Orquestador

1. Con el análisis listo, ejecuta el umbral. Si no se cumple, lo dice al usuario y sigue sin comité (salvo que este lo pida).
2. Convoca las seis voces **en paralelo**, un encargo por voz con su modo y la referencia del análisis; no les pasa nada más.
3. Con las seis entregas, convoca al presidente con las rutas de los seis archivos.
4. Presenta al usuario las **opciones del acta**, los **riesgos sin solución** y las **preguntas abiertas**, y le da la ruta de las seis páginas y del acta por si quiere contrastar; no resume las posturas de las voces. Recoge su decisión.
5. Anota la decisión en el acta y en la memoria de decisiones, y devuelve «Cambios para el análisis» al Analista (modo *incorporar respuestas*) **en una sola ronda**, marcando cada cambio como ampliación o reapertura, antes de encargar el diseño.
6. Una voz que no entrega o entrega algo inválido se rehace una vez; si sigue mal, el comité sigue con las que hay y el acta lo dice.

## Lo que se comprueba

`tools/check_comite.py voz <archivo>` y `tools/check_comite.py acta <archivo> [--voces <carpeta>]` (con `--voces` cruza el acta con los archivos de las voces):

- **Voz:** cabecera, las nueve secciones, hallazgos sin propuesta, propuestas sin coste, propuesta principal que existe, riesgos con su motivo, veredicto válido, elogios de relleno y **aviso** de soluciones genéricas.
- **Acta:** las once secciones, las seis voces, que el veredicto y la propuesta principal coincidan con los de cada voz, que **toda cita (`voz:P-1`) exista**, que las **citas literales estén en el archivo de la voz**, que cada voz con condiciones tenga su fila, que **todos los R-n estén en el acta**, que las opciones tengan `Incluye`, `A favor` y `En contra` y que **una sea la mínima**, los tipos de cambio y «Decide: el usuario».

Es una red de forma y de trazabilidad: que las propuestas sean buenas lo juzgan el usuario y el Cuestionador. Y `tools/check_umbral_comite.py <análisis>` decide si se convoca.

## Cómo evaluar el comité

Antes de añadir más reglas, **se prueba con agentes reales sobre un análisis real**: se lanza el comité dos veces y se miran tres cosas. Si las seis voces dicen cosas realmente distintas (y no seis variantes de lo mismo). Si el presidente conserva las condiciones y los riesgos sin solución. Si lo que hay en el acta coincide con las páginas. El resultado y los ajustes se anotan en la memoria de decisiones.

## Registro de prácticas declaradas

| Fecha | Práctica | Dónde |
|---|---|---|
| 2026-11-19 | Comité de decisión con seis voces (negativista, conservador, optimista de futuro, tecnólogo, operador y negocio) antes del diseño o la programación, más un presidente que sintetiza; el usuario decide. | Este archivo |
| 2026-11-19 | Voces independientes y sin réplica (opción barata): seis llamadas cortas en paralelo y una de síntesis. | Este archivo |
| 2026-11-19 | Cada hallazgo lleva su solución; los riesgos reales sin solución conocida van a una lista aparte que llega siempre al usuario como decisión explícita. Excepción solo del comité: el Cuestionador mantiene «un problema sin solución no es válido». | Este archivo |
| 2026-11-19 | Endurecido tras rebatirlo: lentes de evidencia por voz, supuestos cuestionados, citas verificables, propuesta principal marcada por la voz, opción mínima obligatoria, condiciones con cita literal, umbral de convocatoria, tipo de cambio (ampliación o reapertura) y «lo que funciona y conviene conservar». | Este archivo |
