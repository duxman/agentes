---
paths:
  - "**/*.c"
  - "**/*.h"
---

# C heredado: el programa y el sistema

Lo que un programa de C en Linux hace con el sistema: procesos, señales, archivos, bloqueos, memoria compartida y fechas. Vale para el código nuevo o cambiado; en el antiguo que no se toca, lo que tenga riesgo se apunta en la entrega y no se corrige de paso ([c.md](c.md)).

## Funciones que guardan su resultado en memoria propia

`strtok`, `localtime`, `gmtime`, `ctime`, `asctime`, `getpwnam`, `gethostbyname` e `inet_ntoa` devuelven un puntero a memoria interna que la siguiente llamada pisa. El resultado se copia antes de volver a llamar, y no se usan desde un manejador de señales. Dos `strtok` anidados sobre cadenas distintas no funcionan.

## Señales

- **Un manejador hace lo mínimo:** pone una bandera (`volatile sig_atomic_t`) y vuelve. El trabajo lo hace el bucle principal al ver la bandera.
- Dentro de un manejador no se llama a `printf`, `malloc`, `free` ni a la librería ISAM: si la señal llega en mitad de una de ellas, el programa se corrompe.
- Una señal puede interrumpir una llamada lenta (`read`, `write`, `wait`, `accept`, `select`), que entonces falla con `EINTR`. No es un error de verdad: se trata como ya lo haga el programa (reintentar o salir ordenadamente).
- Se usa la misma función que ya usa el programa para instalar manejadores (`signal` o `sigaction`): no se mezclan, porque no se comportan igual.
- Qué pasa al recibir una señal de fin (`SIGTERM`, `SIGINT`, `SIGHUP`) es parte del comportamiento: cerrar archivos, liberar bloqueos y salir. No se cambia sin decirlo.

## Procesos

- `fork` comprueba el -1. El hijo que no consigue hacer `exec` termina con `_exit`, no con `exit` ni volviendo al código del padre.
- El padre recoge a sus hijos (`wait`, `waitpid`) o quedan procesos zombi.
- Los descriptores abiertos pasan al hijo: los que no necesita se cierran antes del `exec`.
- **`system` y `popen` con texto que viene de fuera son una puerta para ejecutar órdenes.** En código nuevo, `fork` y `exec` con la lista de argumentos, o el dato validado contra una lista cerrada. En código antiguo no se cambian en masa: se apunta dónde están.
- El programa corre con el usuario y los permisos que ya tiene. No se le dan más (`root`, `setuid`) para resolver un problema de permisos: se dice.

## Archivos

- Se comprueba el resultado de `open` y `fopen`, y el de `close` y `fclose` cuando se ha escrito.
- `read` puede leer menos de lo pedido y `write` escribir menos: lo que el programa ya haga para completar la operación se mantiene.
- Archivos temporales con `mkstemp`, no con `tmpnam` ni `mktemp`, y se borran al terminar, también cuando hay error.
- **Las rutas y los nombres de archivo que el programa lleva escritos son un contrato** con los scripts, las tareas programadas y los otros programas: no se cambian sin saber quién los usa.
- Un archivo que escribe un programa y lee otro tiene un formato fijo (ancho de campos, separadores, orden): cambiarlo es un cambio de riesgo, y los dos programas cambian a la vez.
- Los permisos con que se crea un archivo (`umask`, el modo de `open`) se mantienen como estén.

## Bloqueos

- Se usa el mismo mecanismo que ya usa el sistema (`fcntl`, `lockf`, `flock` o archivos de bloqueo): no se mezclan sobre el mismo archivo, porque no se ven entre sí.
- Los bloqueos se toman siempre en el mismo orden y se sueltan en todas las salidas, también en las de error.
- Un bloqueo no se mantiene mientras el programa espera a una persona, salvo que el diseño actual lo haga y así esté documentado.

## Memoria compartida, colas y semáforos

- Las claves y la forma de los datos compartidos (`shmget`, `msgget`, `semget`) son un contrato entre programas: cambiar la estructura obliga a recompilar y arrancar a la vez todos los que la usan.
- Estos recursos **siguen vivos cuando el programa muere**. Se miran con `ipcs`; borrarlos (`ipcrm`) se consulta antes, porque otro programa puede estar usándolos.

## Fechas y horas

- En el destino `time_t` es de 32 bits: no admite fechas más allá de enero de 2038. Un cálculo con fechas lejanas (vencimientos, caducidades) puede fallar ya hoy: si la tarea toca fechas, se comprueba.
- Las fechas guardadas en archivos tienen el formato que el sistema decidió hace años (texto `AAAAMMDD`, días desde una fecha, dos dígitos de año…). Se respeta, y se documenta al tocarlo.
- La zona horaria sale del entorno (`TZ`). Un programa lanzado desde una tarea programada puede no tener el mismo entorno que uno lanzado a mano.

## Entorno, arranque y terminal

- Las variables de entorno que el programa espera (`getenv`) se documentan: sin ellas, lanzado desde otro sitio, falla.
- Cómo arranca cada programa (un menú, un script, una tarea de `cron`, un script de arranque del sistema; en CRUX, los de `/etc/rc.d/` y `/etc/rc.conf`) es parte del sistema: se documenta en el diseño y no se cambia sin consultarlo.
- Un programa que pinta pantallas de texto depende del tipo de terminal (`TERM`): se prueba en el que usan de verdad los usuarios.

## Seguridad

Lo mínimo de [seguridad-minimos.md](../formatos/seguridad-minimos.md) aplica igual a un programa antiguo. Lo propio de C:

- Toda entrada (argumentos, archivos, lo que teclea el usuario, variables de entorno, lo que llega por red) tiene un tamaño máximo comprobado antes de copiarla a un buffer.
- Ni contraseñas ni claves en el código ni en el `Makefile`. Si el código antiguo las tiene, no se copian a ningún documento: se dice que existen y dónde.
- Un fallo no enseña al usuario rutas internas ni volcados; el detalle va al log.
