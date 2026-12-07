---
paths:
  - "**/*.c"
  - "**/*.h"
---

# C heredado: lo básico es obligatorio

Vale para el código **nuevo o cambiado**. En el código antiguo que no se toca, lo que incumpla estas reglas no se corrige de paso ([c.md](c.md), «No se moderniza de paso»): se apunta en la entrega si tiene riesgo.

## Memoria

- Cada `malloc`, `calloc` y `realloc` comprueba el resultado antes de usarlo, y la función dice en su comentario quién libera esa memoria.
- `realloc` se recoge en una variable temporal: `p = realloc(p, n)` pierde el bloque si falla.
- Tras `free`, el puntero no se vuelve a usar; si sigue a la vista, se pone a `NULL`. No se libera dos veces.
- No se devuelve la dirección de una variable local. Cuidado con las funciones que devuelven un buffer `static`: la llamada siguiente lo pisa.
- Las variables locales se inicializan antes de leerse: no valen cero por sí solas. Las globales y las `static` sí empiezan a cero.
- `sizeof` sobre la variable (`sizeof buf`, `sizeof *p`), no sobre un tipo repetido a mano. Una matriz que llega como parámetro es un puntero: su `sizeof` es el del puntero (4 en el destino), no el de la matriz.
- La limpieza va en una sola salida de la función. Si el archivo ya usa el patrón `goto fin` (liberar, cerrar, desbloquear y devolver), se sigue: en C es la forma habitual y no se cambia por otra.

## Cadenas y buffers

- Todo buffer tiene un tamaño con nombre (`#define`), y toda escritura en él lo respeta contando el `\0` final.
- En código nuevo: `gets`, nunca. `strcpy`, `strcat` y `sprintf`, solo cuando el tamaño del origen está acotado a la vista y un comentario lo dice; si no, copia con límite. `strncpy` no pone el `\0` cuando el origen no cabe: se pone a mano. `scanf("%s")` sin ancho, no. Para leer líneas, `fgets`: deja el `\n` dentro, y una línea más larga que el buffer llega en trozos.
- En código antiguo estas funciones **no se sustituyen en masa**. Cambiar un `strcpy` por una copia con límite cambia lo que hace el programa (ahora corta): es un cambio con su tarea y su prueba.
- **Un campo de ancho fijo no es una cadena de C.** Los campos de un registro (de un archivo plano o ISAM) van rellenos con espacios y sin `\0`. Se copian con su longitud (`memcpy`, o las funciones de la librería ISAM), no con `str…`, y se les añade el `\0` al pasarlos a una variable de trabajo, que mide un byte más.
- El texto que viene de fuera nunca es la cadena de formato: `printf("%s", texto)`, no `printf(texto)`.
- `char` puede tener signo. Para clasificar o usar como índice (`isalpha`, `toupper`, una tabla), `(unsigned char)c`: una letra con acento o una `ñ` es un valor negativo si no. Lo que devuelven `getc`, `fgetc` y `getchar` se guarda en un `int`, no en un `char`, o el fin de archivo se confunde con un carácter.
- Los textos del programa están en la codificación del sistema antiguo (un byte por carácter). No se introducen literales en UTF-8 en un fuente que no lo es: en la pantalla o en el listado saldrían dos caracteres raros.

## Enteros y tipos

- No se mezclan enteros con y sin signo en una comparación sin pensarlo: `-1` comparado con un `unsigned` es un número enorme.
- Un tamaño que sale de multiplicar (`n * sizeof(x)`) puede desbordar: se comprueba el límite antes.
- En el destino `long` mide 4 bytes. El formato de `printf` y `scanf` casa con el tipo (`%ld` para `long`, `%d` para `int`): en 32 bits el error no se ve y en otra máquina sí.
- **El dinero no se calcula en coma flotante** salvo que el programa ya lo haga así: se respeta el tipo que use (decimal de la librería ISAM, enteros en céntimos) y su forma de redondear. Cambiar el redondeo es cambiar el resultado de un programa en producción: se pregunta.
- Asignar a un tipo más pequeño corta sin avisar; la división entre enteros trunca.
- No se depende del orden de evaluación: `a[i] = i++` o dos argumentos con efectos en la misma llamada dan resultados distintos según el compilador.

## Errores

- **Toda llamada que puede fallar comprueba su resultado:** `fopen`, `malloc`, `read`, `write`, las llamadas ISAM, y también `fclose` y `close` en un archivo en el que se ha escrito (el error de escritura puede aparecer al cerrar).
- `errno` solo dice algo justo después de una llamada que ha fallado. Se guarda en una variable antes de llamar a cualquier otra cosa, también antes de `printf`.
- **Se sigue el convenio de error del módulo** (0 y -1, códigos propios, una variable global de error, `exit` con un código): no se introduce otro. Los códigos de salida del programa son un contrato con los scripts que lo lanzan.
- Un error se registra donde ya los registra el programa (su archivo de log, `stderr`, `syslog`), diciendo qué se estaba haciendo y con qué dato, sin datos personales ni contraseñas ([observabilidad.md](observabilidad.md)).
- No se silencia un error para que «no moleste». Si hoy se ignora y la tarea no pide tratarlo, se deja como está y se apunta.

## Preprocesador

- En una macro, cada argumento y el resultado van entre paréntesis, y no se le pasan argumentos con efectos (`MAX(i++, j)` incrementa dos veces).
- Los números y textos con significado tienen nombre (`#define` o `enum`) y un comentario con su origen y su unidad.
- **Antes de cambiar código dentro de un `#ifdef`, se sabe qué ramas se compilan de verdad:** las opciones `-D` del `Makefile` y, si hay duda, la salida del preprocesador (`-E`). Cambiar la rama que no se compila no arregla nada; borrar la que «no se usa» puede romper otra máquina.
- No se define ni se cambia una macro que ya usa medio sistema para arreglar un caso: se crea otra.

## Cabeceras y ámbito

- Las cabeceras llevan guarda contra la doble inclusión (`#ifndef NOMBRE_H`).
- Lo que comparten varios archivos se declara **una vez**, en una cabecera. En código nuevo no se copia a mano un `extern` o un prototipo en cada `.c`; si el código antiguo lo hace, al cambiar uno se cambian todos y se comprueba con una búsqueda que no queda ninguno distinto.
- Las funciones y variables que solo usa su archivo son `static`.
- No se añaden variables globales si el dato puede pasar por parámetro. Las que hay se respetan, y al tocarlas se documenta quién las escribe y quién las lee.
- Un nombre nuevo no choca con los que ya existen en el sistema: se busca antes (el enlazador de entonces no siempre avisa de un símbolo duplicado).
