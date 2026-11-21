# Plan de pruebas funcionales: validador de documentos de tareas

- **Origen:** `copilot/instructions/tareas.instructions.md` («Validación» y «Estados»); invariantes de robustez de `pruebas-funcionales.instructions.md`
- **Alcance:** `tools/check_tareas.py`, versión del repositorio
- **Estado:** aprobado
- **Script:** `python ejemplos/pruebas-check-tareas/run.py`

## Entorno y precondiciones

- Python 3.10 o superior.
- El documento de ejemplo `ejemplos/2026-11-12-boton-modos.md` sin modificar.

## Inventario de entradas

| ID | Entrada | Tipo | Válido según especificación | Límites | Origen |
|---|---|---|---|---|---|
| E-1 | Ruta del documento (argumento) | ruta | Un archivo Markdown que existe y se puede leer | no | «Validación» |
| E-2 | Contenido del documento | archivo | Texto UTF-8 con el formato de `tareas.instructions.md`; tamaño sin límite declarado (PA-1) | sí | «Estructura» |
| E-3 | Opción `--siguiente` | booleano | Presente o ausente | no | «Validación» |
| E-4 | Textos de títulos y celdas | texto | Cualquier texto en una línea | no | «Estructura» |

## Casos

| ID | Clase | Caso | Entradas | Requisitos | Tipo | Prioridad | Origen del esperado |
|---|---|---|---|---|---|---|---|
| PF-01 | positiva | Un documento correcto se acepta | E-1, E-2 | RQ-1 | automática | alta | «Validación»: sale con 0 si no hay errores |
| PF-02 | inválida | Un ciclo de dependencias se rechaza | E-2 | RQ-2 | automática | alta | «Validación»: comprueba que no haya ciclos |
| PF-03 | inválida | Una tarea «hecha» sin ejecución se rechaza | E-2 | RQ-2 | automática | alta | «Estados» |
| PF-04 | positiva | Indica la siguiente tarea ejecutable | E-3 | RQ-3 | automática | media | «Validación»: `--siguiente` |
| PF-05 | positiva | Los mensajes de error se entienden sin leer el código | E-2 | RQ-4 | manual | media | Confirmado por el usuario |
| PF-06 | inválida | Una ruta que no existe se rechaza con mensaje y código 2 | E-1 | RQ-5 | automática | alta | Código del programa (salida 2) e invariantes R1, R3 |
| PF-07 | hostil | Una carpeta en lugar de un archivo | E-1 | RQ-5 | automática | media | Invariantes R1, R3 |
| PF-08 | hostil | Contenidos de archivo hostiles (vacío, BOM, Latin-1, UTF-16, binario, CRLF, NUL, línea de 1 MB) | E-2 | RQ-5 | automática | alta | Invariantes R1, R3, R4 |
| PF-09 | límite | Tamaño del documento: una tarea, 300 y 2000 tareas encadenadas | E-2 | RQ-1, RQ-5 | automática | alta | Invariantes R1, R4; PA-1 |
| PF-10 | hostil | Títulos hostiles (Unicode, control, pipe de Markdown, inyección, muy largos) | E-4 | RQ-5 | automática | media | Invariantes R1, R3 |
| PF-11 | robustez | Dos ejecuciones dan el mismo resultado y no modifican el documento | E-2 | RQ-5 | automática | media | Invariante R2 |
| PF-12 | robustez | Fuzzing: 150 mutaciones aleatorias del documento de ejemplo | E-2 | RQ-5 | automática | alta | Invariantes R1, R3, R4 |
| PF-13 | inválida | Opciones desconocidas o mal escritas (`--sigiente`, `--siguiente=1`, dos rutas) | E-1, E-3 | RQ-5 | automática | media | Invariantes R1, R3 |
| PF-14 | inválida | Título vacío en el tablero y en la ficha | E-4 | RQ-2 | automática | media | «Cómo escribes una tarea»: el título es obligatorio |

### PF-08 · Contenidos de archivo hostiles

- **Precondiciones:** un archivo temporal por variante del catálogo `archivos_hostiles()`.
- **Pasos:** ejecutar el validador sobre cada archivo.
- **Resultado esperado:** ninguna traza; sale con 1 o 2 y con un mensaje; nunca acepta basura como válida (0).

### PF-09 · Tamaño del documento

- **Pasos:** generar documentos válidos con 1, 300 y 2000 tareas, cada una dependiente de la anterior.
- **Resultado esperado:** sin traza; 0 errores; termina en menos de 20 segundos.

### PF-12 · Fuzzing

- **Pasos:** 150 mutaciones del ejemplo (borrar, duplicar o desordenar líneas, cambiar caracteres) con semilla 7.
- **Resultado esperado:** ninguna traza; sale con 0 o 1; cada ejecución en menos de 10 segundos.

## Requisitos

| ID | Requisito |
|---|---|
| RQ-1 | Aceptar documentos que cumplen el formato. |
| RQ-2 | Rechazar documentos con errores de dependencias o de estado. |
| RQ-3 | Decir qué tarea toca ejecutar. |
| RQ-4 | Mensajes comprensibles para quien mantiene el documento. |
| RQ-5 | Ante una entrada que no puede procesar, informar con un mensaje y un código de error, sin romperse (invariantes R1–R6). |

## Fuera de alcance

Ninguno.

## Preguntas abiertas

| ID | Pregunta |
|---|---|
| PA-1 | ¿Hay un tamaño máximo de documento de tareas? Mientras no se diga, se exige que 2000 tareas se validen en menos de 20 s. |

## Cambios

| Fecha | Cambio | Motivo |
|---|---|---|
| 2026-11-13 | Primera versión | — |
| 2026-11-13 | Inventario de entradas y casos inválidos, límite, hostiles y de robustez (PF-06 a PF-12) | Plan adversario |
