---
paths:
  - "**/tests/**/*.c"
  - "**/test/**/*.c"
  - "**/pruebas/**/*.c"
  - "**/test_*.c"
  - "**/*_test.c"
---

# C heredado: pruebas

Las pruebas son una fase del cambio, no un trámite. En código antiguo casi nunca existen: lo primero es poner las mínimas que dejen cambiar sin miedo. Lo que no se automatiza se propone aparte y no se omite en silencio.

## Antes de cambiar, se fija lo que hace hoy

Una **prueba de caracterización** captura lo que el código hace ahora, tal cual, también si parece un error. Se escribe **antes** de tocar una función o un programa sin pruebas, y sirve para demostrar que el cambio no ha roto lo que no debía.

- El valor esperado sale de ejecutar el código actual. Es la excepción a «lo esperado nunca sale del código», y por eso va marcada como caracterización (en el nombre o en un comentario) y no demuestra ningún requisito.
- Si al caracterizar aparece un comportamiento que parece un error, **no se corrige: se pregunta.** Puede que alguien dependa de él.
- Las pruebas de lo nuevo (lo que pide la tarea) sí salen del análisis, como siempre, y van aparte de las de caracterización.

## Dos niveles

1. **El programa entero.** Con entradas fijas (argumentos, archivos de entrada, archivos ISAM de prueba, variables de entorno) se guarda lo que produce (la salida, los archivos que escribe, el código de salida) y cada ejecución se compara con lo guardado (`diff`, `cmp`). Es lo que mejor sirve para listados y procesos por lotes, y no exige tocar el código. Lo que cambia en cada ejecución (fecha, hora, número de proceso) se fija desde fuera si el programa lo permite, o se filtra antes de comparar.
2. **Una función.** Un programa de prueba en C que llama a la función con unos datos y comprueba el resultado.

## Cómo llegar a una función sin reescribir el programa

- **Enlazar con dobles.** La prueba se enlaza con el `.o` del módulo que se prueba y, en lugar de los módulos de los que depende (acceso a los archivos, la hora, una impresora), con un `.c` de la prueba que define esas mismas funciones con respuestas fijas.
- **Funciones `static`.** La prueba hace `#include "modulo.c"` y así las ve, sin tocar el fuente.
- **El `main` del programa estorba.** El fuente se compila para la prueba con `-Dmain=main_del_programa`, y el `main` de verdad lo pone la prueba.
- **Una macro distinta para la prueba** (una ruta de datos, un tamaño) se cambia con `-D` en la compilación de la prueba, no en el fuente.
- Si aun así no se puede, el cambio mínimo que la hace probable (sacar un trozo a una función, pasar por parámetro lo que era global) es **una tarea propia**, pequeña, hecha antes y protegida por la prueba del programa entero.

## Sin marco de pruebas nuevo

Si el proyecto ya tiene uno, se usa ese. Si no, cada prueba es un programa en C89 sin dependencias: su `main` ejecuta los casos, dice cuál falla con lo esperado y lo obtenido, y devuelve 0 si pasan todos y otro valor si falla alguno.

```c
/* test_importe.c: comprueba calc_importe() (RF-3). */
#include <stdio.h>
#include "importe.h"

static int fallos = 0;

#define COMPROBAR(caso, esperado, obtenido) \
    do { \
        long e_ = (esperado); \
        long o_ = (obtenido); \
        if (e_ != o_) { \
            printf("FALLA %s: esperado %ld, obtenido %ld\n", (caso), e_, o_); \
            fallos++; \
        } \
    } while (0)

int main(void)
{
    COMPROBAR("sin descuento", 1000L, calc_importe(10, 100, 0));
    COMPROBAR("descuento del 10 por ciento", 900L, calc_importe(10, 100, 10));
    return fallos ? 1 : 0;
}
```

- Un objetivo `test` (o `check`) del `Makefile` compila y ejecuta las pruebas. Añadirlo no cambia los objetivos que había, y se dice en la entrega. Las pruebas se compilan con el mismo compilador y las mismas opciones que el programa.
- Un marco de terceros es una dependencia nueva en una máquina antigua: lo decide la arquitectura, no el probador.

## Qué se prueba

- Por cada comportamiento: el caso normal, los límites (un campo lleno hasta su longitud, vacío, cero, negativo, el mayor valor del tipo, una fecha de fin de mes o de año) y los errores (el archivo no existe, el registro no está, está bloqueado, ya existe).
- Una prueba por comportamiento, con un nombre que diga el caso. Sin depender del orden entre pruebas, del reloj ni de datos que deje otra.
- **Cada prueba crea sus propios archivos ISAM**, en una carpeta temporal y con pocos registros inventados, y los borra al terminar. No abre los archivos compartidos de desarrollo y nunca los de producción.
- Si `valgrind` está en la máquina de desarrollo, las pruebas se pasan también con él: un error de memoria es un defecto aunque la prueba dé el resultado correcto.
- Lo que no se puede automatizar (pantallas de texto, impresoras, procesos nocturnos con otros sistemas) va al plan de pruebas funcionales como caso manual ([pruebas-funcionales.md](../formatos/pruebas-funcionales.md)), con sus pasos y su resultado esperado.

## TDD

Con «Pruebas: tdd» en la ficha, las pruebas las escribe el probador y están en rojo antes de implementar ([tareas.md](../formatos/tareas.md), skill `tdd`).

**Antes del rojo, el esqueleto.** Una prueba que llama a una función que no existe no se enlaza, y eso no es un rojo. Antes de las pruebas, el programador deja el esqueleto de la tarea: el prototipo en su cabecera, con su comentario, y un cuerpo que devuelve un valor imposible. El rojo vale cuando **compila y enlaza, y lo que falla es la comprobación**.

La orden que se registra con `tools/tdd.py` es la que compila y ejecuta **solo las pruebas de la tarea**, en la máquina de desarrollo y tal como la tenga escrita el proyecto:

    python tools/tdd.py rojo doc/tareas/<doc>.md T-01 --pruebas tests/test_importe.c -- <orden de pruebas del proyecto>
    python tools/tdd.py verde doc/tareas/<doc>.md T-01 -- <orden de pruebas del proyecto>

- Si la máquina de desarrollo no está disponible, no hay rojo ni verde: se dice en la entrega y la tarea no se marca como hecha ([c.md](c.md), «La máquina de destino»).
- Compilar con errores no es un rojo, y un programa de prueba que se cae (violación de segmento) tampoco es un verde ni un rojo válido: se arregla la prueba.

El cierre dice la orden exacta, cuántas pruebas pasaron y, si se usó, el resultado de `valgrind`.
