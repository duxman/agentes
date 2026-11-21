---
applyTo: "**/*.py, **/*.pyi"
name: "Python: tipado estático"
description: "Use when writing or reviewing Python type annotations: anotaciones obligatorias, sintaxis según la versión mínima, Protocol, TypedDict, genéricos, Any, cast y type: ignore, comprobador estático estricto (mypy o pyright)."
---

# Python: tipado estricto

- **Todo se anota**: parámetros y retorno de todas las funciones y métodos, y los atributos de clase. Las variables locales solo cuando el comprobador no puede inferirlas.
- **Comprobador estático en modo estricto** (mypy `--strict` o pyright `strict`), con el que ya use el proyecto. Si no hay ninguno, se propone uno y se pide autorización: cambia la configuración del proyecto.
- Un cambio no está terminado con errores nuevos del comprobador.

## Sintaxis según la versión mínima del proyecto

- `list[int]`, `dict[str, X]` y `X | None`, no `List`, `Dict` ni `Optional` de `typing`.
- Con `requires-python >= 3.12`: `type Alias = ...` y genéricos con la sintaxis `def f[T](x: T) -> T` (PEP 695).
- Con mínimo inferior a 3.14 y referencias adelantadas: `from __future__ import annotations` o comillas. Desde 3.14 la evaluación diferida es la norma y no hace falta.

## Qué tipo usar

- **`Protocol`** para lo que se define por su comportamiento (puertos, dependencias inyectadas); **`abc.ABC`** solo si además hay implementación común que heredar.
- **`TypedDict`** para diccionarios que cruzan un borde (JSON, configuración); **`dataclass`** para los datos internos.
- `Literal` y `Enum` para conjuntos cerrados; `Final` para lo que no se reasigna; `NewType` para identificadores que no deben mezclarse.
- `Sequence`, `Mapping` e `Iterable` en los parámetros (aceptar lo más general); tipos concretos en el retorno.

## Escapatorias

- **`Any` no se usa** sin un comentario que diga por qué no hay tipo mejor. `object` si solo se pasa de mano en mano.
- `cast(...)` solo con un comentario que justifique por qué es cierto.
- `# type: ignore[codigo]  # motivo`: siempre con el código del error y el motivo. Un `type: ignore` sin código está prohibido.
- Los tipos no validan en ejecución: los datos que entran por un borde (red, archivo, usuario) se validan allí, con la librería que ya use el proyecto o con código explícito.
