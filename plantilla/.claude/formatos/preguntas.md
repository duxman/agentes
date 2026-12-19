# Documento de preguntas (modo express)

En `/express` el equipo no se detiene a preguntar. Cada duda que habría parado el trabajo se escribe aquí, **siempre**, con la respuesta que el equipo propone y usa mientras tanto. El usuario la revisa cuando pueda: si coincide, la confirma; si no, la cambia y el equipo rehace lo que dependía de ella.

Una pregunta aquí **no es una respuesta del usuario**: es una propuesta en uso. Nada de lo construido sobre ella está aprobado hasta que se confirme.

## Dónde

`doc/preguntas/<nombre>.md`, con el mismo `<nombre>` que el análisis de `doc/analisis/<nombre>.md`. Lo escribe quien tiene la duda (`analista`, `experto-bd`, `disenador-interfaz`, `arquitecto`), siempre que el encargo diga «modo express». Un archivo por desarrollo.

## Estructura

````markdown
# Preguntas: <nombre>

- **Análisis:** doc/analisis/<nombre>.md
- **Modo:** express
- **Actualizado:** AAAA-MM-DD HH:MM ±HH:MM

## Preguntas

| ID | Pregunta | De | Respuesta propuesta | Si es otra, cambia | Afecta a | Estado | Respuesta del usuario |
|---|---|---|---|---|---|---|---|
| PE-1 | ¿Hasta cuántos usuarios a la vez? | analista | 50 (lo que dice la petición) | El dimensionado y las pruebas de carga | RNF-1, T-14 | propuesta | — |
| PE-2 | ¿Se borran los pedidos antiguos? | analista | No se asume: no se borra nada | — | T-20 | pendiente | — |
````

- **ID:** `PE-n`, sin repetir, en orden de aparición.
- **De:** quién la hace.
- **Respuesta propuesta:** la que se usa. Con su razón corta (de dónde sale: la petición, un documento, la práctica habitual). No puede quedar vacía: una duda sin propuesta no es una pregunta express, es un bloqueo (estado `pendiente`).
- **Si es otra, cambia:** qué se rehace si el usuario responde otra cosa. Sirve para que el usuario decida cuánto le importa.
- **Afecta a:** los IDs que dependen (RF, RNF, SEG, tareas, pantallas, tablas). Con ello se sabe qué rehacer.
- **Estado:**
  - `propuesta`: se usa la respuesta propuesta; sin confirmar.
  - `pendiente`: no se asume nada; lo que depende de ella queda `bloqueada`. Se usa **siempre** en lo caro de deshacer (borrar datos o funcionalidad, tocar una tabla con datos, migrar datos, subir firmware, desplegar, producción) y en código heredado que nadie ha entendido.
  - `confirmada`: el usuario dice que sí.
  - `cambiada`: el usuario responde otra cosa; está escrita en «Respuesta del usuario» y el equipo ya la ha incorporado.
- **Respuesta del usuario:** obligatoria en `confirmada` y `cambiada` (en `confirmada`, vale «sí»).

## Cómo se refleja en el análisis

- El análisis lleva en la cabecera `- **Modo:** express`.
- Cada propuesta en uso entra en «Supuestos» como `SP-n` con `Confirmado` = `express PE-n`. Lo que sale de ella lleva ese origen (`express PE-n`) donde el análisis pide origen, también en las filas de «Seguridad».
- «Preguntas abiertas» queda vacía: lo bloqueante está en `pendiente` aquí y en las tareas `bloqueada`.
- El análisis no pasa a `aprobado` mientras quede alguna `propuesta` o `pendiente`. Con todas confirmadas o cambiadas, el usuario lo aprueba como siempre.
- `tools/check_analisis.py --cerrado` da por cerrado un análisis express (estado `cuestionado`) con supuestos `express PE-n` que existan en este documento, y avisa de cuántos faltan por confirmar.

## Seguridad

El cuestionario de seguridad (`seguridad-minimos.md`) sigue yendo **entero**: en express cada área es una pregunta con la propuesta de siempre (L1 y los mínimos), marcada la primera en el documento. Es lo primero que el usuario debe revisar.

## Cuando el usuario responde

1. `confirmada`: se anota su respuesta y el estado; nada se rehace.
2. `cambiada`: se anota; `analista` (*incorporar respuestas*) actualiza el análisis; el `arquitecto` rehace lo de «Afecta a» y las tareas ya hechas que dependían se reabren con una nota en la bitácora.
3. Se ejecuta `python tools/check_preguntas.py doc/preguntas/<nombre>.md` y se anota en la memoria del trabajo (`tools/memoria.py`).

Lo comprueba `python tools/check_preguntas.py <documento>`.
