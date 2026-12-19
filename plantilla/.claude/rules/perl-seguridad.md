---
paths:
  - "**/*.pl"
  - "**/*.pm"
  - "**/*.t"
  - "**/*.psgi"
  - "**/cpanfile"
---

# Perl: seguridad

Toda entrada externa (usuario, red, archivo, variable de entorno, otro proceso) es no confiable hasta que se valida en el borde. Complementa [seguridad-minimos.md](seguridad-minimos.md) y `perlsec` de la documentación oficial.

## Ejecución

- **Nunca una cadena con datos externos a la shell.** `system`, `exec` y las tuberías se usan en forma de **lista** (`system('prog', $arg1, $arg2)`; `open(my $fh, '-|', 'prog', $arg)`), que no pasa por la shell. Nada de comillas invertidas (`` `…` ``), `qx` ni `open` de dos argumentos con datos de fuera.
- **Nunca `eval` de una cadena** que contenga datos externos, ni `s///ee`.
- **`open` de tres argumentos** y modo explícito: el de dos argumentos interpreta `|`, `>` y espacios del nombre.
- El **modo taint** (`-T`) se activa en los programas que reciben datos de fuera (CGI, servicios, scripts que procesan entradas); un dato manchado se limpia solo con una expresión regular que **acepte** lo permitido, nunca con una que intente quitar lo prohibido.

## Datos y consultas

- **SQL siempre con parámetros** (`?` o nombrados) en `DBI`: `prepare` y `execute` con los valores aparte. Nunca interpolar una variable en la consulta. Los nombres de tabla o columna que vienen de fuera salen de una lista cerrada. `RaiseError` activo y los errores sin volcar la consulta ni los datos al usuario.
- Plantillas con el escape automático del motor activado.
- Las expresiones regulares con datos de fuera se escapan (`quotemeta` o `\Q…\E`), y las que se aplican a entradas largas se revisan por si son costosas (retroceso catastrófico).

## Serialización

- `Storable::thaw` y `retrieve`, `YAML` que construye objetos, `Data::Dumper` + `eval` y similares **ejecutan o instancian lo que reciben**: solo con datos que el propio programa generó y protegió. Para intercambiar datos, JSON con un módulo mantenido. XML no confiable con las entidades externas desactivadas.

## Archivos

- Una ruta que viene de fuera se resuelve y se comprueba que queda dentro de la carpeta permitida; nada de `..` ni enlaces que escapen. Archivos temporales con `File::Temp`, nunca nombres previsibles en `/tmp`. Permisos mínimos al crear archivos con datos sensibles (`umask` o `chmod` explícito).

## Criptografía y azar

- `rand` y `srand` **nunca** para seguridad. Para tokens y valores impredecibles, una fuente criptográfica de un módulo mantenido de CPAN (se consulta con fecha, `perl.md`). Nada de criptografía propia; contraseñas con un algoritmo de derivación lento de un módulo mantenido, nunca MD5 ni SHA-1. Comparación de secretos en tiempo constante.

## Red

- Toda petición lleva tiempo límite. TLS siempre verificado: `verify_hostname` y la verificación de certificados activos, nunca desactivados. Los destinos que vienen de fuera se validan contra una lista permitida.

## Dependencias y errores

- Solo módulos mantenidos. **La herramienta de vulnerabilidades del equipo no lee el `cpanfile`**: el `revisor` consulta a mano NVD, las páginas de seguridad de perl.org y las de cada módulo (`formatos/vulnerabilidades.md`) y lo dice como «comprobación manual».
- Los mensajes de error y los registros no exponen trazas, rutas ni secretos al usuario final, ni escriben contraseñas, tokens o datos personales.
