# Memoria del trabajo (traspaso)

`doc/MEMORIA.md` dice qué se ha hecho y por dónde seguir, para que **otra persona, en otro ordenador y sin esta conversación**, retome el trabajo. Se actualiza **siempre**: al terminar cada turno en que hayas cambiado algo, y al cerrar cada fase.

No es la memoria de decisiones (`doc/decisiones.md`: qué se decidió y por qué) ni el estado (`doc/ESTADO.md`: dónde están las tareas, se genera solo). Esta es la narración corta que une las dos y lo que no está en ninguna: lo hecho, lo supuesto, lo pendiente y lo que hay que saber para seguir.

## Cómo se escribe

Solo con la herramienta, que pone la fecha y la hora, mantiene el orden y rechaza lo que no sirve en otro ordenador:

```
python tools/memoria.py añadir --modo <orquestador|express|poc|directo> --agentes "analista, arquitecto" \
    --hecho "…" --siguiente "…" [--decidido "…"] [--ojo "…"] [--estado "…"]
```

- `--hecho` (obligatorio): qué se hizo, en una o dos frases, con las rutas de `doc/` o del código que cambian (relativas al proyecto).
- `--siguiente` (obligatorio): el siguiente paso concreto. «Nada: terminado» si lo es.
- `--decidido`: decisiones tomadas, con su ID si lo tienen (`PE-3`, `ADR-2`).
- `--ojo`: lo que alguien que llega nuevo podría pasar por alto (una trampa, un supuesto, algo bloqueado).
- `--estado`: reescribe «Dónde estamos» (máximo cinco líneas). Se pone al cerrar fase o cuando cambia el panorama.

Cada entrada cabe en pocas líneas (la herramienta rechaza las de más de 900 caracteres): no es un diario, es lo que otra persona necesita.

## Qué no lleva

- Rutas de tu ordenador (`C:\Users\…`, `/home/…`), nombres de equipo, usuarios, contraseñas ni claves.
- Lo que sale del código o de otro documento: se enlaza, no se copia.

## Estructura

````markdown
# Memoria del trabajo

> Para retomar el trabajo desde otro ordenador sin la conversación. Se escribe con `python tools/memoria.py añadir …`.

## Dónde estamos
…

## Pendiente de confirmar
(Lo regenera la herramienta desde doc/preguntas/: suposiciones en uso sin confirmar y preguntas sin respuesta.)

## Cómo retomar
(Texto fijo que pone la herramienta.)

## Registro
### AAAA-MM-DD HH:MM ±HH:MM · <modo> · <agentes>
- **Hecho:** …
- **Decidido:** …
- **Siguiente:** …
- **Ojo:** …
````

La entrada más nueva va arriba. Las anteriores no se reescriben.

## Para que de verdad sirva en otro ordenador

- **Lo que no está en git no existe en el otro ordenador.** `.agentes/` (registro del guardián) no se sube; `doc/` sí. Al terminar, `python tools/memoria.py subido` dice si hay cambios sin confirmar o sin subir. Los agentes no hacen commit ni push: lo avisan y lo hace quien trabaja.
- En el otro ordenador: traer los cambios (`git pull`), tener instalado el equipo (`python instalar.py <proyecto>` o `instalar_global.py --activar`), abrir sesión y pedir `/express continúa` o `/orquestador continúa`. El equipo empieza leyendo esta memoria.
- Una persona nueva lee primero «Dónde estamos» y «Pendiente de confirmar»; el registro es para saber cómo se llegó ahí.

Lo comprueba `python tools/check_memoria.py doc/MEMORIA.md`.
