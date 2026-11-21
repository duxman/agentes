---
applyTo: "**/*.py"
name: "Python: logging"
description: "Use when a Python change adds, configures or reviews logging: logging de la biblioteca estándar, un logger por módulo, niveles INFO, DEBUG y TRACE, configuración única con dictConfig, fichero con rotación diaria y por tamaño, log de auditoría de rendimiento y qué no se registra."
---

# Python: logging

## Reglas

- Siempre el módulo `logging` de la biblioteca estándar (o el que ya use el proyecto). Nada de `print` para trazas.
- Un logger por módulo: `logger = logging.getLogger(__name__)`.
- **Una librería no configura el logging**: como mucho añade `logging.NullHandler()` al logger de su paquete. La configuración se hace una sola vez, en el punto de entrada, con `logging.config.dictConfig`.
- Argumentos diferidos, no f-strings: `logger.info("Pedido %s guardado", pedido_id)`. Así no se formatea lo que no se va a escribir.
- En un `except` se usa `logger.exception(...)` (o `exc_info=True`) para conservar la traza.
- **No se registran** secretos, credenciales, tokens ni datos personales; si un objeto puede contenerlos, se registra su identificador.

## Niveles

| Nivel | Para |
|---|---|
| `ERROR` | Fallo que impide completar una operación. |
| `WARNING` | Algo inesperado del que el programa se recupera. |
| `INFO` | Hitos del funcionamiento normal: arranque, operaciones completadas. |
| `DEBUG` | Detalle para diagnosticar. |
| `TRACE` (5) | Detalle fino: entradas y salidas de funciones, iteraciones. Nivel propio, registrado una vez en la configuración: `logging.addLevelName(5, "TRACE")`. |

## Fichero con rotación diaria y por tamaño

La biblioteca estándar rota por tiempo (`TimedRotatingFileHandler`) o por tamaño (`RotatingFileHandler`), no por las dos cosas a la vez. Se usa este manejador, que rota al cambiar de día **o** al superar el tamaño máximo y conserva un número fijo de copias (`app.log.1` es la más reciente):

```python
import datetime as dt
import logging.handlers
import os


class RotacionDiariaYTamano(logging.handlers.RotatingFileHandler):
    """Rota el fichero al cambiar de día o al superar max_bytes. Conserva backup_count copias."""

    def __init__(self, filename: str, max_bytes: int, backup_count: int, encoding: str = "utf-8") -> None:
        super().__init__(filename, maxBytes=max_bytes, backupCount=backup_count, encoding=encoding, delay=True)
        existe = os.path.exists(filename)
        self._dia = dt.date.fromtimestamp(os.path.getmtime(filename)) if existe else dt.date.today()

    def shouldRollover(self, record: logging.LogRecord) -> bool:
        hoy = dt.date.today()
        if hoy != self._dia:
            self._dia = hoy
            return True
        return bool(super().shouldRollover(record))
```

Tamaño máximo y número de copias se fijan en la configuración, nunca en el código. Ambos deben quedar escritos en la memoria de decisiones o en el README.

## Log de auditoría de rendimiento

Solo cuando el usuario lo pida. Logger propio (`auditoria.rendimiento`), fichero propio y `propagate: False`. Se mide con `time.perf_counter()` mediante un gestor de contexto o un decorador. Cada entrada registra la operación, la duración en milisegundos y el identificador de la petición, sin datos sensibles. Se puede activar y desactivar por configuración, sin tocar código.
