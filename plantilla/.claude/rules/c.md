---
paths:
  - "**/*.c"
  - "**/*.h"
  - "**/Makefile"
  - "**/makefile"
  - "**/GNUmakefile"
  - "**/*.mk"
---

# C heredado (ANSI C en Linux) en este repositorio

Estas reglas aplican al mantener código C antiguo: ANSI C (C89), compilado para Linux de 32 bits, con años de servicio y casi siempre sin pruebas ni documentación. No se relajan por prisa ni por un pedido amplio.

El proceso de trabajo (escala del cambio, alcance, aviso antes de eliminar, fases atómicas, prácticas declaradas, firma y bloque de cierre) está en [proceso-comun.md](proceso-comun.md), y el grafo en `.claude/formatos/graphify.md`. Aquí solo va lo propio de C. Cada regla está escrita en un único sitio.

## Premisas propias del C heredado

- **El código que funciona manda.** Lleva años dando servicio: lo que parece un error puede ser algo de lo que depende otro programa, un script o un dato ya grabado. Lo que no se ha pedido no se «arregla»: se dice en la entrega.
- **Cambio mínimo.** Se toca solo lo que pide la tarea y con el estilo del archivo: sus llaves, su sangría (tabuladores o espacios, los que tenga), sus nombres y su idioma. No se reformatea, no se reordena y no se pasa un formateador: el diff enseña solo el cambio.
- **No se moderniza de paso.** No se convierten definiciones antiguas a prototipos, no se sustituyen en masa las funciones «inseguras», no se quitan avisos del compilador que ya estaban ni se sube el estándar. Si conviene, se propone como tarea aparte, con su prueba.
- **Antes de tocar, se entiende.** Un área sin documentar ni pruebas pasa antes por el `ingeniero-inverso` (`doc/diseno/`), y una zona frágil no se cambia sin su prueba de caracterización ([c-pruebas.md](c-pruebas.md)).
- **Codificación y finales de línea, intactos.** Un fuente antiguo suele estar en ISO-8859-1 o ISO-8859-15, no en UTF-8, y con finales de línea de Unix (LF). Antes de editar se mira (`file <archivo>`), y después se comprueba que el diff trae solo las líneas tocadas: un acento convertido o un archivo entero «cambiado» es señal de que la herramienta ha recodificado el archivo, y entonces se deshace y se dice. Un `Makefile` o un script con finales de Windows (CRLF) no funciona en Linux.
- **Documentación en código.** Estándar de [documentacion-codigo.md](../formatos/documentacion-codigo.md), en la forma que admite C89: un comentario `/* … */` encima de cada función **nueva o cambiada** que dice qué hace, para qué sirve, qué recibe (unidad, rango y quién reserva y libera la memoria), qué devuelve y cómo avisa de un error, y qué toca fuera de sí misma (variables globales, archivos, registros). Dentro del código, un comentario encima de cada bloque que no se entiende de un vistazo. Lo que ya estaba sin documentar se documenta **solo donde se toca**: no se reescribe la documentación del archivo entero.
- **Cabecera de auditoría.** Todo archivo de código nuevo (`.c`, `.h`) abre con un comentario `/* … */` con los cuatro datos del equipo:
  1. **Versión del archivo** (SemVer `MAJOR.MINOR.PATCH`): empieza en `1.0.0` y sube cada vez que el archivo cambia.
  2. **Fecha y hora de la última modificación** (`AAAA-MM-DD HH:MM ±HH:MM`). **No las escribes tú**: pones una cualquiera y la estampa el sistema con `python tools/check_cabecera.py --git --estampar` al cerrar la tarea.
  3. **Función del archivo**: una o dos líneas que dicen qué hace y para qué sirve.
  4. **Último cambio**: una línea. El historial vive en el `CHANGELOG` y en el control de versiones.
  - A un archivo antiguo que no la tiene se le añade la primera vez que se toca, **encima** de lo que hubiera (su cabecera o su historial antiguos se conservan tal cual). Es un comentario: no cambia el programa.
- **Documentación del proyecto.** Con cada desarrollo se actualizan el `CHANGELOG` (o `RELEASE_NOTES`), el `README`, la memoria de decisiones y la documentación necesaria, en la medida que fija la escala del cambio. Un desarrollo no está terminado sin ello.
- **Registro de decisiones.** Cada decisión, su porqué y su impacto van a la memoria de decisiones del repositorio (ver «Memoria del repositorio» en el proceso común).
- **Cambios de riesgo en C.** A efectos del punto 4 del proceso común, cuenta:
  - cambiar la firma de una función que usan otros archivos, o un prototipo de una cabecera compartida;
  - cambiar un `struct`, un tamaño (`#define`) o un tipo que se graba en un archivo, vive en un registro ISAM, viaja por la red o está en memoria compartida: es un formato, y lo leen otros programas y los datos ya grabados;
  - cambiar el tamaño de un buffer o de un campo;
  - cambiar un código de salida del programa, el formato de una salida que lee otro programa o un script (listados, archivos de intercambio), o el nombre o la ruta de un archivo;
  - cambiar el `Makefile`: opciones de compilación, orden de enlazado o versión de una librería;
  - tocar el manejo de señales, los bloqueos o el orden en que se abren y bloquean los archivos;
  - quitar una rama `#ifdef` o código «que parece muerto»: puede compilarse en otra máquina o con otra opción.
- **Versiones fijadas.** El compilador, el estándar, las opciones y las librerías son los del `Makefile` y los de la máquina de destino. No se cambian sin decirlo.
- **Convenciones.** Manda el código existente: sus nombres, su idioma (si está en español, sigue en español) y su estilo. Lo nuevo se parece a lo que tiene alrededor.
- **Sin guía de estilo inventada.** El baseline es lo escrito en estas instrucciones y en las fuentes de referencia. Lo demás se decide con criterio y se dice.

## El dialecto: ANSI C (C89)

Se escribe en el dialecto del archivo. En un proyecto ANSI C, lo que no existe en C89 no se usa, aunque el compilador lo acepte como extensión:

| No existe en C89 | Se escribe |
|---|---|
| Comentarios `//` | `/* … */` |
| Declarar una variable en mitad de un bloque o dentro del `for` | Todas las declaraciones al principio del bloque |
| `inline`, `restrict`, `_Bool`, `<stdbool.h>`, `<stdint.h>`, `long long` | Los tipos y las macros que ya use el proyecto |
| Matrices de tamaño variable (`int v[n]`) | Tamaño constante con nombre, o `malloc` |
| Inicializadores con nombre (`.campo = …`) y literales compuestos | Inicialización por orden o campo a campo |
| `snprintf` y `vsnprintf` (son de C99) | Solo si el proyecto ya las usa y la librería del destino las tiene; si no, se acota el tamaño a mano |
| Macros con número variable de argumentos, `__func__` | Funciones con `<stdarg.h>` |

**El estilo anterior al ANSI se conserva.** Definiciones como `int f(a, b) int a; char *b; { … }`, funciones sin tipo de retorno y llamadas a funciones sin prototipo se dejan como están. Tres trampas:

- **Añadir un prototipo a una función definida al estilo antiguo cambia cómo se le pasan los argumentos.** Quien la llama sin prototipo le pasa `double` donde ella declara `float`, e `int` donde declara `char` o `short`. Con el prototipo «evidente» dejan de coincidir. El prototipo de una función antigua lleva los tipos ya promocionados (`double`, `int`), o no se añade.
- **Sin declaración, el compilador supone que la función devuelve `int`.** Una función que devuelve un puntero y se usa sin declarar funciona en 32 bits por casualidad (miden lo mismo) y se rompe en 64. No se corrige de paso, pero se apunta en la entrega.
- **Un compilador moderno puede negarse a compilar lo que el del destino acepta.** Desde GCC 14 son errores, y ya no avisos, llamar a una función sin declarar, el `int` implícito, mezclar punteros con enteros o punteros de tipos distintos, y devolver un valor en una función `void`. Desde GCC 15 el estándar por defecto es C23, donde `int f();` significa «sin argumentos» y `bool`, `true` y `false` son palabras reservadas. Eso no es un defecto del código: se compila con el compilador y las opciones del proyecto, y no se cambia el código para contentar a otro compilador. Si alguna vez hay que compilarlo con un GCC moderno, sus notas de migración dan la salida (`-std=gnu89`, `-std=c89` o `-fpermissive`): es una decisión de arquitectura, no un arreglo de paso.

## La máquina de destino

- **32 bits.** `int`, `long` y los punteros miden 4 bytes, y `time_t` también (deja de valer en 2038). El código antiguo lo da por hecho en muchos sitios: un puntero guardado en un `int`, un `long` de 4 bytes dentro de un registro, `%d` para imprimir un `long`. Nada de eso se puede cambiar sin saber quién depende de ello.
- **Qué máquina, qué compilador y qué librerías** son un dato del proyecto y están escritos en la arquitectura o en el `README`: distribución y versión (por ejemplo, CRUX), arquitectura (`uname -m`), compilador (`gcc --version`), librería de C y las librerías propias con su versión y su ruta (ISAM y las demás). Si no está escrito, lo primero es leerlo de la máquina de desarrollo y **dejarlo escrito**; si no hay acceso a ella, **es una pregunta**.
- **Dónde se compila y se prueba.** En la máquina de desarrollo que declare el proyecto (una copia del destino, una máquina virtual o el servidor de desarrollo), con su orden y con la forma de llevar allí el código que el proyecto tenga escrita. El equipo donde trabaja el agente suele ser otro (Windows, 64 bits): compilar ahí no demuestra nada del destino. Si no está escrito dónde y cómo se compila, **es una pregunta**; mientras llega la respuesta se hace lo que no la necesita (leer, escribir el cambio, documentar) y la entrega dice que no está compilado ni probado.
- **Producción no es desarrollo.** En la máquina que da servicio no se compila, no se prueba, no se copian binarios y no se tocan sus datos sin consultarlo antes. Instalar el binario nuevo lo hace el usuario: el agente deja qué archivos cambian, la orden exacta y cómo volver atrás (la copia del binario anterior).
- **No se instala ni se actualiza nada** en esas máquinas (compilador, librerías, paquetes; en CRUX, `pkgadd`, `pkgrm`, `prt-get`) sin consultarlo: una distribución antigua no se recompone fácilmente. Si falta una herramienta, se dice.

## Órdenes

| Qué | Orden | ¿Se consulta antes? |
|---|---|---|
| Compilar, en desarrollo | La del proyecto: `make` o `make <objetivo>` | No. |
| Ver los avisos del archivo tocado | La misma orden de compilación del `Makefile` para ese archivo, con `-Wall` añadido en la línea de órdenes | No. No se cambia el `Makefile` para esto. |
| Comprobar que lo nuevo es C89 | La misma, con `-ansi -pedantic` añadidos | No. En un archivo antiguo saldrán muchos avisos: se miran solo los de las líneas tocadas. |
| Ver qué queda tras el preprocesador | La misma, con `-E` | No. |
| Ejecutar las pruebas | La del proyecto (`make test`, `make check` o su script) | No, con datos de prueba ([c-pruebas.md](c-pruebas.md)). |
| Buscar errores de memoria | `valgrind <programa> <argumentos>`, si está instalado en desarrollo | No. |
| `make install`, copiar un binario a donde se ejecuta, reiniciar un servicio | | **Sí, siempre.** |
| Cualquier orden en la máquina de producción | | **Sí, siempre.** |

- **Un cambio no añade avisos.** Se compara la salida de avisos del compilador antes y después. Los que ya había no se tocan.
- **Cambiar una cabecera obliga a recompilar todo lo que la incluye.** Muchos `Makefile` antiguos no llevan las dependencias de los `.h`: si no las tiene, tras tocar una cabecera se recompila entero (`make clean` y `make`), o quedan objetos viejos con la estructura antigua y el fallo aparece en ejecución.
- Las opciones exactas de una herramienta se leen de su ayuda en la máquina de destino (`man`, `--help`): la versión antigua puede no tener las de hoy.

## Lo que hay que saber del sistema antes de cambiarlo

Un sistema en C de esta edad no es un programa: son muchos, que se pasan datos por archivos. El documento de diseño del código (`doc/diseno/`, `diseno-legacy.md`) recoge, para el área que se va a tocar:

- **Los programas:** cada `main`, qué objetivo del `Makefile` lo construye, quién lo lanza (un usuario desde un menú, un script, `cron`) y con qué argumentos y variables de entorno.
- **Los archivos de datos:** cada archivo ISAM o plano con el formato de su registro (campo, posición, longitud y tipo), sus claves y qué programas lo leen y cuáles lo escriben ([c-isam.md](c-isam.md)).
- **Lo compartido:** cabeceras comunes, librerías propias, variables globales y memoria compartida, colas o semáforos, con quién los usa.
- **Lo que no está en el código:** scripts de arranque, tareas programadas, permisos y usuarios con que corre cada programa, impresoras y terminales.

Lo que el código no dice (para qué sirve un programa, si un proceso sigue en uso, por qué un campo se rellena así) **se pregunta**, no se deduce.

## Instrucciones de C

| Archivo | Qué manda |
|---|---|
| [c-basico.md](c-basico.md) | Memoria, cadenas y buffers, enteros, errores, preprocesador y cabeceras. |
| [c-sistema.md](c-sistema.md) | Procesos, señales, archivos, bloqueos, memoria compartida, fechas y seguridad. |
| [c-isam.md](c-isam.md) | Archivos ISAM: registros, claves, lectura y escritura, bloqueos, transacciones y datos. |
| [c-pruebas.md](c-pruebas.md) | Pruebas de caracterización, cómo probar una función sin reescribir el programa y TDD. |

## Prácticas declaradas (registro)

Registro fechado. El texto de cada regla vive en el archivo de la última columna. Si una práctica nueva contradice otra, se dice cuál se ha seguido y se escribe la resolución.

| Fecha | Práctica declarada | Dónde vive la regla |
|---|---|---|
| 2026-12-07 | Programador de C heredado, pedido por el usuario: ANSI C muy antiguo, Linux de 32 bits (CRUX) y librerías ISAM de IBM. Reglas nuevas, sin original. Contrastado ese día con la fuente: las notas de migración de GCC 14 y 15, las notas de CRUX 3.0 (primera versión solo de 64 bits) y, de C-ISAM, la ficha técnica de la versión 7.x y las notas de soporte de IBM (archivos `.dat` y `.idx`, claves de hasta ocho partes, `iserrno`, modos de apertura, `bcheck`, `dblog -V`). El resto sale del conocimiento general de C89 y de Unix. **Pendientes de que el usuario las revise con su código delante.** | Este archivo y los `c-*` |
| 2026-12-07 | Se extienden al C heredado las prácticas generales del equipo: documentar lo que se toca, avisar antes de eliminar, fases atómicas, cabecera de auditoría, CHANGELOG, registro de decisiones y pruebas antes de cambiar. Sin guardián ni autorizaciones previas (decisión del 2026-12-06): se consulta solo lo caro de deshacer. | `proceso-comun` §2–§7 |
| 2026-12-07 | Compilar y probar en la máquina de desarrollo no se consulta. Producción, instalar binarios, instalar paquetes y todo lo que cambie archivos de datos, sí. | «La máquina de destino» y «Órdenes» |

## Fuentes de referencia

Se consultan solo si hace falta, citando la fuente; no sustituyen a estas instrucciones.

- El `Makefile`, las cabeceras y el código del propio proyecto: mandan sobre cualquier manual.
- Las páginas `man` de la máquina de destino: dicen lo que hace de verdad esa versión de la librería.
- Lenguaje: la norma ISO/IEC 9899:1990 (ANSI C) y «El lenguaje de programación C», segunda edición, de Kernighan y Ritchie.
- Compilador: el manual de GCC de la versión instalada (`info gcc`) y sus notas de migración entre versiones.
- ISAM: el manual del programador de C-ISAM (IBM Informix) de la versión instalada, y `isam.h`. La interfaz es la de la norma X/Open para ISAM.
- Seguridad: SEI CERT C Coding Standard; OWASP para lo que no es propio de C.
