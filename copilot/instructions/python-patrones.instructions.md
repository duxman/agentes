---
applyTo: "**/*.py"
name: "Python: patrones de diseño"
description: "Use when a Python change creates types or changes how objects are created, composed or collaborate: cuándo encaja un patrón, su forma idiomática en Python (funciones, Protocol, gestores de contexto, generadores) y antipatrones."
---

# Python: patrones de diseño

Un patrón se usa solo si el problema encaja; si no, se dice «ninguno aplica». En Python muchos patrones clásicos son una función, un módulo o una característica del lenguaje: se usa la forma más simple que resuelve el problema.

## Forma idiomática

| Necesidad | Forma en Python |
|---|---|
| Estrategia intercambiable | Un `Callable` o un `Protocol` con un método; no una jerarquía de clases. |
| Fábrica | Una función o un `@classmethod` (`from_config`, `from_json`). |
| Instancia única | Un módulo o una instancia creada en el punto de entrada e inyectada. Nada de clases singleton. |
| Inyección de dependencias | Parámetros del constructor o de la función, con el tipo como `Protocol`. Sin contenedores ni magia salvo que el proyecto ya los use. |
| Adquirir y liberar | Gestor de contexto (`with`, `contextlib.contextmanager`). |
| Recorrer o producir datos por partes | Iterador o generador. |
| Añadir comportamiento alrededor | Decorador con `functools.wraps`, o composición. |
| Observador | Lista de `Callable` registrados; señales solo si el marco del proyecto las da. |
| Adaptador | Clase envoltorio que cumple el `Protocol` esperado. |
| Comando | `dataclass` o `Callable` con lo necesario para ejecutar y, si hace falta, deshacer. |
| Acceso a datos | Repositorio detrás de un `Protocol`, para poder probar el dominio sin base de datos. |
| Plantilla de algoritmo | Composición con funciones gancho antes que herencia con métodos abstractos. |

## Cuándo una clase base abstracta

- `Protocol` si basta con «tiene estos métodos».
- `abc.ABC` solo si además hay implementación común que heredar y se quiere impedir instanciar la base.

## Antipatrones que el Cuestionador señalará

- Clases sin estado que solo agrupan funciones (en Python, eso es un módulo).
- Jerarquías profundas o *mixins* encadenados para reutilizar código.
- Getters y setters de Java; patrones de Java trasladados sin necesidad.
- Abstracciones con un solo caso real (`criterios-ingenieria`, criterios 2 y 5).
- Módulos dios o `utils.py` sin propósito.
- Metaprogramación (metaclases, `__getattr__` dinámico, *monkeypatching* en producción) donde bastaba código directo.
