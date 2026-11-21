# Manual de usuario: validador de documentos de tareas

- **Versión documentada:** repositorio de agentes, 2026-11-13
- **Cubre:** herramienta completa (sin documento de tareas)
- **Basado en:** `copilot/instructions/tareas.instructions.md`; pruebas `ejemplos/pruebas-check-tareas/`
- **Estado:** verificado
- **Última actualización:** 2026-11-13

## Introducción

El validador revisa un documento de tareas y te dice si está bien formado y qué tarea toca hacer a continuación. Está pensado para quien coordina el trabajo de los agentes.

## Antes de empezar

Necesitas Python 3.10 o superior y un documento de tareas en `doc/tareas/`. No hay que instalar nada más.

## Primeros pasos

1. Abre una terminal en la raíz del repositorio.
2. Ejecuta `python tools/check_tareas.py doc/tareas/<tu-documento>.md`.
3. Si la última línea dice `0 errores`, el documento está bien formado.

## Uso

### Comprobar un documento

1. Ejecuta `python tools/check_tareas.py <documento>`.
2. Lee las líneas que empiezan por `ERROR`: cada una dice la tarea afectada y qué falla.
3. Corrige el documento y vuelve a ejecutarlo hasta ver `0 errores`.

Las líneas `AVISO` no impiden continuar: señalan algo que conviene revisar.

### Saber qué tarea toca

1. Ejecuta `python tools/check_tareas.py <documento> --siguiente`.
2. La línea `SIGUIENTE` indica la tarea, su rol y su nivel.
3. Las líneas `BLOQUEADA` muestran las tareas detenidas y el motivo.

## Referencia

| Opción | Qué hace |
|---|---|
| `--siguiente` | Además de validar, indica la tarea que toca. |

Código de salida: 0 sin errores, 1 con errores, 2 si el documento no existe.

## Mensajes y errores

| Mensaje | Qué significa | Qué hacer |
|---|---|---|
| `Ciclo de dependencias: T-03 → T-04 → T-03` | Varias tareas dependen unas de otras en círculo. | Quita una de las dependencias del ciclo. |
| `T-03: está «hecha» con criterios sin marcar` | La tarea se dio por terminada sin cumplir todos sus criterios. | Marca los criterios cumplidos o devuelve la tarea a `en curso`. |
| `T-03: está «hecha» sin rellenar «Ejecución»` | Falta el registro de lo que se hizo. | Rellena el campo «Ejecución» de su ficha. |

## Solución de problemas

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| `Falta la sección «## Tablero»` | El encabezado no se llama exactamente así. | Usa los nombres de sección de la plantilla. |

## Limitaciones conocidas

No se ha probado con documentos muy grandes.

## Trazabilidad

| Sección | Requisitos | Casos de prueba |
|---|---|---|
| Comprobar un documento | RQ-1, RQ-2 | PF-01, PF-02, PF-03 |
| Saber qué tarea toca | RQ-3 | PF-04 |
| Mensajes y errores | RQ-4 | PF-05 |

## Cambios

| Fecha | Versión documentada | Cambio |
|---|---|---|
| 2026-11-13 | 2026-11-13 | Primera versión |
