---
paths:
  - "**/*.c"
  - "**/*.h"
---

# C heredado: archivos ISAM

Aplica a los programas que guardan sus datos en archivos ISAM con la librería C-ISAM de IBM (Informix) o una compatible: la cabecera `isam.h` y las funciones que empiezan por `is…`.

**Los nombres exactos de funciones, modos y códigos de error son los de `isam.h` del proyecto y los del código que ya los usa.** Se leen ahí; no se escriben de memoria ni de un manual de otra versión. Qué versión hay instalada lo dice la propia librería (en C-ISAM, `dblog -V`) y está escrito en la arquitectura o en el `README`; si no lo está, se lee de la máquina de desarrollo y se deja escrito.

## Qué es un archivo ISAM

- Cada archivo ISAM son **dos archivos** del sistema: `nombre.dat`, con los registros, y `nombre.idx`, con los índices. Van siempre juntos: se copian, se mueven y se restauran los dos a la vez y con los programas parados. Un `.dat` con un `.idx` que no es el suyo es un archivo roto.
- No se abren con un editor ni se tocan con herramientas de texto: los datos no están guardados como texto.
- La librería necesita permiso de escritura sobre el `.idx` también para abrir en solo lectura, porque los bloqueos se apuntan en él. Un «permiso denegado» al abrir para leer suele ser eso.

## El registro es un formato

- Un registro es una tira de bytes de longitud fija, y cada campo es una **posición y una longitud**. Ese formato está en una cabecera del proyecto (un `#define` por campo, o una estructura) o hay que sacarlo del código. Antes de tocar un programa que usa un archivo, su formato está documentado en `doc/diseno/` o `doc/datos/`: campo, posición, longitud, tipo y significado. Si no lo está, es trabajo del `ingeniero-inverso`, y lo que no se entienda de un campo **se pregunta**.
- **Los valores se meten y se sacan del registro con las funciones de la librería** (las familias `ld…` y `st…`: `ldint` y `stint`, `ldlong` y `stlong`, `ldchar` y `stchar`, y las de coma flotante y decimal), no asignando una estructura de C encima del buffer ni copiando un `int` con `memcpy`. La librería guarda los datos de forma independiente de la máquina, y en el disco un entero corto ocupa 2 bytes y uno largo 4, midan lo que midan en memoria. Si un programa antiguo lo hace de otra manera, en ese archivo se sigue la suya y se apunta en la entrega.
- Los campos de texto van rellenos con espacios y **sin `\0`**. La variable de trabajo mide un byte más que el campo.
- **Cambiar la longitud del registro, la posición o el tipo de un campo, o una clave, es cambiar un esquema que ya tiene datos.** Hay que convertir el archivo y recompilar a la vez todos los programas que lo usan. Lo diseña el `experto-bd` con su plan de migración (`doc/datos/`) y **se consulta siempre** antes de hacerlo. Aprovechar un hueco libre al final del registro para un campo nuevo es lo menos arriesgado, y también se consulta: hay que saber que de verdad nadie lo usa.

## Claves e índices

- Cada índice se describe con una estructura de clave (`struct keydesc`): de una a ocho partes, cada una con su posición, su longitud y su tipo, y si admite duplicados. Todos los programas que abren el archivo describen la clave **igual**: la descripción vive en una cabecera compartida, no repetida en cada programa.
- Un archivo tiene una clave primaria y puede tener otras. Por cuál se lee lo elige `isstart`.
- **Añadir o quitar un índice** (`isaddindex`, `isdelindex`) cambia el `.idx`, exige tener el archivo abierto en exclusiva y afecta al rendimiento de todas las escrituras: se consulta, y no se hace desde un programa de uso diario.

## Abrir, leer y escribir

- **Toda llamada `is…` comprueba su resultado.** Un valor negativo es un fallo, y el motivo está en la variable global `iserrno`, que se guarda en una variable propia enseguida: la siguiente llamada la cambia.
- **«No hay más registros» y «no existe» no son fallos del programa:** son resultados normales, con su código (`EENDFILE`, `ENOREC`), y se distinguen de los fallos de verdad (archivo dañado, sin permiso, sin abrir). Un duplicado al escribir (`EDUPL`) se trata: nunca se ignora.
- Cada `isopen` tiene su `isclose` en todas las salidas de la función o del programa, también en las de error. El modo de apertura (lectura, escritura o las dos) y el modo de bloqueo (exclusivo, automático o manual) son parte del diseño: no se cambian de paso.
- **Recorrer por una clave:** `isstart` elige el índice y el punto de partida, y `isread` avanza con su modo (primero, siguiente, igual, mayor o igual…). Para «todos los que empiezan por», se arranca con la parte de la clave que se conoce y se lee hacia delante **comprobando en cada registro que la clave sigue coincidiendo**: la librería no para sola al cambiar de grupo.
- **El «registro actual» es estado del descriptor.** Una función auxiliar que lee el mismo archivo, cambia de índice o se mueve, rompe el recorrido de quien la llamó. Si una función necesita leer un archivo que otra está recorriendo, usa su propio descriptor o deja la posición como estaba, y lo dice en su comentario.
- Hay dos formas de reescribir y de borrar: por la clave primaria (`isrewrite`, `isdelete`) y sobre el registro actual (`isrewcurr`, `isdelcurr`). No son intercambiables: se usa la que ya use el programa en ese punto.
- El buffer del registro mide siempre la longitud del registro, y se limpia (con espacios, o como lo haga el programa) antes de componer un registro nuevo: lo que quede de la lectura anterior se graba.

## Varios usuarios a la vez

- Encontrar un registro bloqueado (`ELOCKED`) es normal cuando hay varios usuarios. Se hace lo que ya haga el programa: reintentar un número limitado de veces con una espera, o avisar. Nunca un bucle sin fin ni sin espera.
- Con bloqueo manual, el orden es: leer bloqueando, modificar, reescribir y soltar (`isrelease`). Se suelta en **todas** las salidas, también cuando algo falla a mitad.
- No se deja un registro bloqueado mientras el programa espera a que una persona teclee, salvo que el diseño actual lo haga y esté documentado.
- Cuando una operación toca varios archivos, se abren y se bloquean siempre en el mismo orden en todos los programas, o dos usuarios acaban esperándose el uno al otro.
- Bloquear el archivo entero (`islock`, o abrir en exclusiva) para a todos los demás: solo en procesos que ya lo hagan (cierres, reorganizaciones), y con el sistema avisado.

## Transacciones

- La librería tiene transacciones (`isbegin`, `iscommit`, `isrollback`) con un archivo de registro (`islogopen`), que permiten deshacer y recuperar. **Solo sirven si todos los programas que escriben en esos archivos las usan igual.**
- Si el sistema las usa, toda escritura de una operación va dentro de su transacción, con su `iscommit` o su `isrollback` en cada salida.
- Si no las usa, una operación que escribe en varios archivos **no es atómica**: un corte a mitad deja los datos a medias. El orden de las escrituras se elige para que lo que quede a medias se pueda detectar y arreglar, y se documenta. No se introducen transacciones en un programa suelto: es una decisión de arquitectura para todo el sistema.

## Los datos

- **Se trabaja con una copia.** Las pruebas y el desarrollo usan archivos de desarrollo, nunca los de producción. Cuáles son y dónde están es un dato del proyecto; si no está escrito, **es una pregunta**: no se abre «el que haya en la ruta que trae el programa».
- Una copia de producción traída a desarrollo sigue teniendo datos reales: no se pega su contenido en documentos ni en entregas, y las pruebas usan datos inventados siempre que se pueda ([c-pruebas.md](c-pruebas.md)).
- **Comprobar un índice** con la utilidad de la librería (`bcheck` en C-ISAM), en modo de solo comprobar, se hace sin preguntar en desarrollo. **Reparar** reconstruye el `.idx`: en cualquier entorno se consulta antes, con copia previa de los dos archivos y nadie más usándolos. En C-ISAM, `bcheck -n <archivo>` responde «no» a todo lo que pregunta (solo comprueba) y `bcheck -y <archivo>` responde «sí» (repara); el nombre va sin extensión. Las opciones de la versión instalada se confirman con su ayuda antes de usarlas.
- Borrar o renombrar un archivo ISAM (`iserase`, `isrename`, o a mano) se consulta siempre.
- Las copias de seguridad llevan el `.dat` y el `.idx` juntos, con el archivo sin uso.

## Compilar y enlazar

- La cabecera (`isam.h`, y la de decimales si se usan) y la librería se nombran como ya lo hace el `Makefile` (en C-ISAM, `-lisam` y la carpeta de la instalación). No se cambian la ruta, el orden de enlazado ni la versión sin decirlo.
- La librería es de 32 bits, como el programa. No se mezcla con otra implementación de ISAM (D-ISAM, VBISAM u otra compatible) ni con otra versión sin una decisión de arquitectura: el formato de los archivos puede no ser el mismo, y todos los programas tienen que usar la misma.
