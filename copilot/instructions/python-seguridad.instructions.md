---
applyTo: "**/*.py"
name: "Python: seguridad"
description: "Use when Python code handles external input, runs processes, (de)serializes data, uses cryptography or randomness, makes network requests or touches files and archives: reglas de código seguro propias de Python."
---

# Python: seguridad

Toda entrada externa (usuario, red, archivo, variable de entorno, otro proceso) es no confiable hasta que se valida en el borde.

## Ejecución

- Nunca `eval`, `exec` ni `compile` sobre datos externos.
- `subprocess.run([...], check=True, timeout=...)` con **lista de argumentos**; nunca `shell=True` con datos externos. Nada de `os.system`.

## Serialización

- `pickle`, `marshal` y `shelve` solo con datos que el propio programa generó y protegió: deserializar datos ajenos ejecuta código.
- YAML con `yaml.safe_load`, nunca `yaml.load` sin cargador seguro.
- XML no confiable con `defusedxml` o la protección que ya use el proyecto.
- Para intercambiar datos, JSON.

## Datos y consultas

- SQL siempre con parámetros; nunca construido con f-strings o concatenación.
- Plantillas con escape automático activado.

## Archivos

- Una ruta que viene de fuera se resuelve y se comprueba que queda dentro de la carpeta permitida (`Path.resolve()` y `is_relative_to`).
- Archivos temporales con `tempfile.mkstemp`, `NamedTemporaryFile` o `TemporaryDirectory`.
- Al extraer archivos comprimidos: `tarfile` con `filter="data"`; en `zipfile`, comprobar cada ruta antes de extraer.
- Permisos mínimos al crear archivos con datos sensibles.

## Criptografía y azar

- `secrets` para tokens, contraseñas temporales y cualquier valor que deba ser impredecible; `random` nunca para seguridad.
- Nada de criptografía propia. Contraseñas con un algoritmo de derivación lento (`hashlib.scrypt` o la librería que ya use el proyecto), nunca MD5 ni SHA-1. Comparación de secretos con `hmac.compare_digest`.

## Red

- Toda petición lleva tiempo límite. TLS siempre verificado: nada de `verify=False`.
- Las URL y destinos que vienen de fuera se validan contra una lista permitida antes de pedirlos.

## Dependencias y errores

- Solo dependencias mantenidas y autorizadas ([python-version.instructions.md](python-version.instructions.md)). Revisar vulnerabilidades conocidas es un comando: se propone (por ejemplo, con la herramienta de auditoría que use el proyecto) y se ejecuta con autorización.
- Los mensajes de error y los logs no exponen trazas internas, rutas ni secretos al usuario final.
