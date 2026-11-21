---
applyTo: "**/pyproject.toml, **/requirements*.txt, **/uv.lock, **/setup.cfg, **/tox.ini, **/noxfile.py, **/.pre-commit-config.yaml"
name: "Python: proyecto, entorno y herramientas"
description: "Use when creating or changing a Python project's structure, packaging, environment, dependencies, tooling or configuration: pyproject.toml (PEP 621), estructura src, entornos virtuales, bloqueo de dependencias, linter, formateador, comprobador de tipos, puntos de entrada, configuración y secretos."
---

# Python: proyecto, entorno y herramientas

En un proyecto existente manda lo que ya hay. Esto es lo que se propone cuando no hay nada, y la vara con la que se juzga lo que hay. Cambiar la estructura, el empaquetado o las herramientas es un cambio relevante y requiere autorización.

## Metadatos y empaquetado

- Un único `pyproject.toml` con `[project]` (PEP 621): nombre, versión, `requires-python`, dependencias. Sin `setup.py` nuevo.
- El backend de construcción, el que ya use el proyecto (PEP 517). La versión del proyecto vive solo ahí (o la genera el backend desde el control de versiones, si así está configurado).
- Las dependencias de desarrollo van en grupos (PEP 735) o en los extras que ya use el proyecto, nunca mezcladas con las de ejecución.
- Puntos de entrada en `[project.scripts]`, no scripts sueltos con lógica.

## Estructura

- Estructura `src/` para código nuevo (`src/<paquete>/`), pruebas en `tests/`. En un proyecto plano existente no se migra sin autorización.
- Si el proyecto no usa `src/`, el usuario añade la carpeta de su paquete a las zonas de escritura del rol en `.agentes/politica.json`; el arnés no la deja escribir hasta entonces.

## Entorno y dependencias

- Un entorno virtual por proyecto. Nunca se instala en el Python del sistema (PEP 668); siempre `python -m pip` o el gestor del proyecto.
- **Dependencias bloqueadas**: archivo de bloqueo del gestor del proyecto (por ejemplo `uv.lock`) o requisitos con versiones y hashes. Una instalación reproducible no depende de lo que haya ese día en PyPI.
- Instalar, actualizar o eliminar dependencias son comandos y cambios de riesgo: se proponen y se espera autorización.

## Herramientas de calidad

- Linter y formateador: los del proyecto. Si no hay, se propone Ruff (lint y formato en una sola herramienta) y se pide autorización.
- Comprobador de tipos en modo estricto: ver [python-tipado.instructions.md](python-tipado.instructions.md).
- Sus reglas no se desactivan en bloque para que pase el código. Una excepción puntual lleva su código y su motivo en la misma línea.
- Si existe `pre-commit` u otra automatización, el cambio la pasa antes de darse por terminado (comando con autorización).

## Configuración y secretos

- La configuración entra por variables de entorno o archivos de configuración, cargada en un único sitio y validada al arrancar. Nada de constantes de entorno dispersas por el código.
- Ningún secreto en el código, en `pyproject.toml` ni en archivos versionados: variables de entorno o el gestor de secretos del proyecto. El arnés bloquea escribirlos.
- Los valores por defecto son seguros: si falta un dato obligatorio, el programa falla al arrancar con un mensaje claro, no más tarde.

## Línea de órdenes

- `argparse` de la biblioteca estándar, o la librería que ya use el proyecto.
- Códigos de salida: 0 éxito, distinto de 0 error. Mensajes de error por `stderr`.
