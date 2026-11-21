---
applyTo: "**/tests/**/*.py, **/test_*.py, **/*_test.py, **/conftest.py"
name: "Python: pruebas"
description: "Use when planning, writing or reviewing Python tests: las pruebas como fase del cambio, el bloque de pruebas del plan, pytest (estructura, fixtures, parametrize, tmp_path, monkeypatch), dobles de prueba con autospec, determinismo, marcadores, cobertura y lo que corresponde al Probador funcional."
---

# Python: pruebas

## Las pruebas son una fase del cambio

- Todo cambio que altera comportamiento llega con su prueba unitaria, escrita **antes** por el Probador funcional (TDD, `tareas.instructions.md`). El programador la hace pasar y no la crea ni la modifica; estas reglas son las que sigue el Probador al escribirla.
- El plan de un cambio no trivial incluye un **bloque de pruebas**: qué se prueba, cómo y con qué orden; y, para lo que no se automatiza (rendimiento, integración real, hardware), el escenario y el criterio, o «no aplica» con el motivo. No se omite en silencio.
- Las pruebas no se ejecutan sin autorización (`proceso-comun` §6). El cierre dice qué pruebas se añadieron, cuáles quedaron solo propuestas y el comando que las ejecuta.
- Las pruebas funcionales de punta a punta son del Probador funcional (`pruebas-funcionales.instructions.md`), no del programador.

## pytest

- El marco del proyecto; pytest si no hay otro. `unittest` solo si el proyecto ya lo usa.
- Estructura espejo de `src/` en `tests/`; archivos `test_*.py`; un nombre de prueba que diga el caso y el resultado: `test_rechaza_importe_negativo`.
- Patrón preparar / actuar / comprobar, con un solo comportamiento por prueba.
- `@pytest.mark.parametrize` para los casos de una misma regla, incluidos los bordes.
- *Fixtures* en `conftest.py` cuando las comparten varios archivos; con el alcance más pequeño posible.
- `tmp_path` para archivos, `monkeypatch` para variables de entorno y atributos; nunca rutas ni entornos reales.
- Las excepciones se comprueban con `pytest.raises(Tipo, match=...)`.

## Dobles de prueba

- Se sustituye solo lo que está en el borde: red, reloj, sistema de archivos, base de datos, hardware. La lógica propia se prueba de verdad.
- Siempre con firma comprobada: `create_autospec` o `patch(..., autospec=True)`. Un *mock* sin firma deja pasar llamadas que en producción fallarían.
- Mejor una implementación falsa sencilla de un `Protocol` que una cadena de *mocks*.

## Determinismo

- Nada de esperas (`sleep`), red, orden de ejecución ni hora real. El tiempo y el azar se inyectan (un reloj o una semilla como parámetro).
- Cada prueba deja el estado como lo encontró y pasa sola, en cualquier orden.
- Una prueba inestable no se reintenta hasta que pase: se arregla o se marca y se registra como defecto.

## Organización

- Marcadores para lo lento o lo que necesita entorno (`slow`, `integration`), declarados en la configuración de pytest; la ejecución por defecto es la rápida.
- Cobertura: la que declare el proyecto, con la herramienta que ya use. No se inventa un umbral; si no hay ninguno, se informa de la cobertura de lo tocado.
- Pruebas basadas en propiedades solo si el proyecto ya las usa o el usuario las autoriza.
