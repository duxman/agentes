---
paths:
  - "**/*.php"
  - "**/*.phtml"
  - "**/.htaccess"
---

# PHP: seguridad

Toda entrada externa (`$_GET`, `$_POST`, `$_COOKIE`, `$_FILES`, `$_SERVER`, cabeceras, el cuerpo de la petición, archivos, otros sistemas) es no confiable hasta validarla en el borde. Complementa [seguridad-minimos.md](seguridad-minimos.md) y la guía de seguridad del manual de PHP.

## Datos y consultas

- **SQL siempre con consultas preparadas** (PDO, `php-mysql.md`): los valores van aparte, nunca concatenados ni con `sprintf`. Un nombre de tabla o columna que viene de fuera se toma de una lista cerrada.
- **Validar en el borde**: tipo, longitud, rango y formato, aceptando solo lo permitido (`filter_var`, listas cerradas), y rechazando el resto. La validación del navegador no cuenta.

## Salida

- **Escapar según dónde se imprime.** En HTML, `htmlspecialchars($texto, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8')` o el escape automático de la plantilla; en un atributo, URL, JavaScript o CSS, el escape de **ese** contexto. Nada de datos de fuera sin escapar en la respuesta. JSON con `json_encode` y la cabecera `Content-Type` correcta.
- Cabeceras de seguridad al servir páginas (`Content-Security-Policy`, `X-Content-Type-Options`, `Referrer-Policy`) con lo que el proyecto ya fije; `Strict-Transport-Security` solo con HTTPS completo y sabiendo lo que implica.

## Ejecución e inclusión

- **Nunca** `eval`, `assert` con cadenas, `create_function` ni `preg_replace` con el modificador `e`. Nada de `include`/`require` con una ruta que contenga datos de fuera: se elige de una lista cerrada.
- **Ejecutar programas**: evitar `exec`, `system`, `shell_exec`, `passthru` y las comillas invertidas. Si no hay otra salida, `escapeshellarg` para cada argumento y orden fija, y se dice en la entrega.
- **`unserialize` solo con datos que el propio programa generó y protegió.** Con datos de fuera ejecuta o instancia objetos: se usa JSON.

## Autenticación, sesiones y contraseñas

- Contraseñas con `password_hash` (por defecto) y `password_verify`; se mira `password_needs_rehash` al iniciar sesión. Nunca MD5, SHA-1 ni sal propia. Comparación de secretos con `hash_equals`.
- Sesión: `session_regenerate_id(true)` al iniciar sesión y al subir de privilegios; cookie con `HttpOnly`, `Secure` (con HTTPS) y `SameSite`; cierre real al salir; caducidad. El identificador de sesión nunca va en la URL.
- **Autorización en el servidor, en cada petición**, sobre el recurso concreto (nada de fiarse de un identificador que llega en la URL): quien pide el registro 7 puede verlo. Se comprueba antes de leer o cambiar.
- Aleatorio para seguridad: `random_bytes` o `random_int`, nunca `rand`, `mt_rand` ni `uniqid`.

## Formularios y peticiones

- **CSRF**: todo formulario o petición que cambie datos lleva un token aleatorio por sesión, que el servidor comprueba; los cambios van por POST (o PUT/DELETE), nunca por GET.
- Redirecciones a un destino que viene de fuera: solo contra una lista cerrada (redirección abierta).
- Llamadas a URLs que da el usuario (SSRF): lista de destinos permitidos, tiempo límite y sin seguir redirecciones a otras redes.

## Archivos subidos

- Se valida tamaño, tipo real (por el contenido, no por la extensión ni por el `Content-Type` que manda el cliente) y se guarda **fuera de la carpeta pública**, con un nombre generado por el servidor, nunca el original. Nunca se ejecutan ni se sirven desde un sitio donde Apache interprete PHP. Se usa `is_uploaded_file` y `move_uploaded_file`. Las rutas que vienen de fuera se resuelven (`realpath`) y se comprueba que quedan dentro de la carpeta permitida (nada de `..`).

## Configuración del servidor

- `display_errors` apagado, `expose_php` apagado, `allow_url_include` apagado, y en producción `allow_url_fopen` apagado si el proyecto no lo necesita. Lo que ya fije el proyecto manda; un cambio se dice.
- Sin archivos de copia, de configuración o de control de versiones dentro de la carpeta pública; sin `phpinfo()` en producción. HTTPS en todo; cookies de sesión seguras.
- Credenciales de la base de datos de un usuario con **los mínimos permisos** (`php-mysql.md`).

## Dependencias

- Solo paquetes mantenidos, con `composer.lock`. **`check_vulnerabilidades.py` no lee `composer.lock`**: el `revisor` ejecuta `composer audit` si el proyecto tiene Composer, y consulta a mano la base de avisos y NVD (`formatos/vulnerabilidades.md`), y lo dice como «comprobación manual». PHP mismo se revisa contra los avisos de php.net.
- Los mensajes de error y los registros no exponen trazas, rutas ni secretos al usuario, ni escriben contraseñas, tokens o datos personales.
