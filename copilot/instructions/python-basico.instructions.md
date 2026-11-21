---
applyTo: "**/*.py"
name: "Python: calidad básica"
description: "Use when writing or reviewing Python code: nombres, funciones, módulos e imports, errores y excepciones, recursos, colecciones, clases y dataclasses, concurrencia (hilos, procesos, asyncio). Obligatorio aunque se conozca."
---

# Python: lo básico es obligatorio

## Nombres y forma (PEP 8)

- `snake_case` para funciones, variables y módulos; `CapWords` para clases y excepciones; `UPPER_CASE` para constantes de módulo; `_prefijo` para lo interno. Nombres que digan qué es, no de qué tipo es.
- Líneas, sangría y espacios los fija el formateador del proyecto; no se discuten a mano.
- `is None` / `is not None` para comparar con `None`; `==` para valores. No se compara con `True` o `False`.
- Cuidado con la veracidad implícita: `if items:` es correcto para colecciones, no para números o valores donde `0` o `""` son válidos.

## Funciones

- Pequeñas y con una sola responsabilidad. Si el docstring necesita «y», probablemente son dos.
- Retorno temprano antes que anidar condiciones.
- **Nunca un valor por defecto mutable** (`def f(x=[])`): `None` y se crea dentro.
- Parámetros solo por nombre (`*`) cuando hay varios del mismo tipo o banderas booleanas.
- Sin efectos secundarios ocultos: si una función modifica su argumento, su nombre y su docstring lo dicen.

## Módulos e imports

- Orden: biblioteca estándar, terceros, propios; lo gestiona el linter del proyecto.
- Nada de `from x import *`. Nada de imports dentro de funciones salvo para romper un ciclo justificado o por un coste de carga medido.
- Un módulo con un propósito; nada de `utils.py` como cajón de sastre.
- Código ejecutable solo bajo `if __name__ == "__main__":` o en un punto de entrada declarado.
- `__all__` en los módulos que forman la API pública de un paquete.

## Errores y excepciones

- Se capturan **excepciones concretas**. Nunca `except:` a secas ni `except Exception: pass`. Un `except Exception` amplio solo en el borde del programa (punto de entrada, bucle de servicio), registrando la traza.
- Al traducir una excepción se encadena: `raise ErrorDeDominio(...) from err`. Solo `from None` si ocultar la causa es deliberado y está comentado.
- Jerarquía propia por paquete (`class FooError(Exception)`) para los errores de dominio.
- `try` lo más corto posible: solo la línea que puede fallar.
- `assert` no valida datos de entrada: desaparece con `-O`. Para validar, una excepción.
- Los mensajes de error dicen qué falló y con qué valor, sin datos sensibles.

## Recursos

- Todo recurso (archivo, conexión, bloqueo, socket) se gestiona con `with`. Si una clase posee un recurso, es un gestor de contexto.
- Rutas con `pathlib.Path`, no con concatenación de cadenas.
- `encoding="utf-8"` explícito al abrir texto, aunque la versión lo traiga por defecto: el código no debe depender de la configuración regional.

## Colecciones y datos

- Comprensiones para transformar, legibles en una línea o dos; sin efectos secundarios dentro. Si no se lee de un vistazo, un bucle.
- Generadores para recorrer volúmenes grandes sin cargarlos enteros.
- `dataclasses.dataclass` (con `frozen=True` y `slots=True` cuando encaje) para datos con forma; `enum.Enum` para conjuntos cerrados de valores; nada de diccionarios o tuplas anónimas que circulan por medio programa.
- Inmutable por defecto: `tuple` y `frozenset` cuando no se va a modificar.
- `f-strings` para formatear texto, salvo en logging (ver [python-logging.instructions.md](python-logging.instructions.md)).

## Clases

- Una clase cuando hay estado e invariantes que proteger; si no, funciones.
- Atributos directos o `@property`; nada de `get_x()` / `set_x()` al estilo Java.
- Composición antes que herencia. Herencia solo para «es un» real y con sustitución correcta.
- `__repr__` útil en las clases que aparecen en logs o depuración.

## Concurrencia

- Se elige por el tipo de trabajo: entrada/salida → hilos o `asyncio`; cálculo intensivo → procesos (`concurrent.futures.ProcessPoolExecutor`). El Python sin GIL (free-threaded) solo si el proyecto lo ha decidido y está escrito.
- Estado mutable compartido entre hilos, solo con su estrategia escrita (bloqueo, cola o confinamiento).
- En código `async`, nada bloqueante dentro de una corrutina: lo bloqueante va a `asyncio.to_thread`. Se arranca con `asyncio.run`. Toda espera de red lleva tiempo límite. Las tareas creadas se guardan y se esperan (`asyncio.TaskGroup`): una tarea huérfana pierde sus excepciones.
- Nada de `time.sleep` para sincronizar.

## Docstrings y comentarios

- Docstring en lo público (premisas de [python.instructions.md](python.instructions.md)). Los comentarios dentro del código explican qué hace cada bloque y para qué sirve, sin repetir el código ([documentacion-codigo.instructions.md](documentacion-codigo.instructions.md)).
- Nada de código comentado «por si acaso»: para eso está el control de versiones (y borrarlo requiere aviso).
