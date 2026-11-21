---
applyTo: "**/*.html, **/*.htm, **/*.js, **/*.mjs, **/*.ts, **/*.jsx, **/*.tsx, **/*.vue, **/*.ftl, **/*.jsp, **/templates/**, **/static/**"
name: "Frontend: seguridad"
description: "Use when writing or reviewing the security of frontend code: XSS (escape de salida, textContent, sanear HTML), CSP sin 'unsafe-inline', SRI, contenido mixto, tokens y cookies, CSRF, clickjacking, enlaces y redirecciones, postMessage, iframes, formularios y contraseñas, secretos, dependencias, errores y registros. Lista de reglas, cómo se cumplen y qué comprueba tools/check_frontend.py."
---

# Frontend: seguridad

**Principio:** el frontend corre en un equipo que no controlamos, y cualquier dato que llegue (del usuario, de la URL, de una API, de un tercero) puede ser hostil. Los controles que importan los pone el servidor; el frontend **no los debilita**, protege lo que pinta y no guarda nada que no deba. Complementa [seguridad-minimos.instructions.md](seguridad-minimos.instructions.md) (los SEG-n del análisis) y [interfaz-cencora.instructions.md](interfaz-cencora.instructions.md). Referencias: OWASP ASVS 5.0 (V1, V3, V5, V12, V13, V14), Top 10 (A01, A02, A03, A05, A06, A07, A08), *OWASP Cheat Sheet Series* (XSS, DOM XSS, CSRF, CSP, HTML5, Clickjacking). Si hay duda, se consulta la fuente oficial y se cita.

`py -3 tools/check_frontend.py` comprueba lo que se puede mirar en el código (los códigos entre corchetes son los suyos); el resto lo revisa el Cuestionador. Una excepción justificada se escribe `frontend-ok <REGLA>: motivo` en la línea o la anterior: sale como aviso, **se presenta al usuario como decisión** y no se usa para cumplir el trámite.

## 1. XSS: lo que se pinta no se interpreta [XSS]

- **Nunca** `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write`, `.html()` de jQuery, `eval`, `new Function`, `setTimeout("texto")` ni `srcdoc` con datos variables. Se usa `textContent`, `createElement`/`append`/`replaceChildren`, `setAttribute` solo en atributos seguros, y `URL`/`URLSearchParams` para construir enlaces.
- Si hay que mostrar HTML que viene de fuera (texto enriquecido), se **sanea** con una librería mantenida (DOMPurify con lista cerrada de etiquetas) y, si el navegador lo admite, con **Trusted Types**. La excepción se justifica y pasa por el Cuestionador.
- **Plantillas del servidor:** salida escapada siempre. Prohibidos `th:utext`, `|safe` de Jinja, `autoescape false`, `?no_esc` de FreeMarker, `{{{ }}}`, `<%- %>` y `<%= %>` sin escapar. Datos del servidor hacia JS: etiqueta `<script type="application/json">` o atributos `data-*`, **nunca** concatenados dentro de un `<script>` ni de un atributo `on…`.
- **Marcos:** React, sin `dangerouslySetInnerHTML`; Vue, sin `v-html`; Angular, sin `bypassSecurityTrust*` ni `[innerHTML]` con datos de fuera.
- **Atributos y URL:** un enlace o una redirección construidos con un dato solo admiten `https:`, `http:` (si el proyecto lo permite), `mailto:` o `tel:`, o una ruta propia: lista de esquemas permitidos, no de prohibidos. Nunca `javascript:` ni `data:` en `href`/`src`.
- **DOM XSS:** `location.hash`, `location.search`, `document.referrer`, `window.name` y `postMessage` son entradas hostiles: se validan antes de usarlas.

## 2. Política de seguridad de contenido y recursos [CSP, SRI, MIXTO]

- **Sin scripts ni manejadores en línea** (`<script>` con código, `onclick=`, `javascript:`): el código va en archivos y los eventos con `addEventListener`. Es lo que permite una CSP estricta sin `'unsafe-inline'`.
- La CSP la manda el **servidor como cabecera** (`default-src 'self'`; `script-src 'self'` o con *nonce*/*hash*; `object-src 'none'`; `base-uri 'self'`; `frame-ancestors 'none'` o los permitidos; `form-action 'self'`). Nunca `'unsafe-inline'`, `'unsafe-eval'` ni `*`. Si no se puede poner cabecera, `<meta http-equiv>` con la misma política, y se dice.
- **Recursos externos** (CDN, fuentes, scripts) **solo si no hay alternativa**, siempre con `integrity` (SRI) y `crossorigin="anonymous"`, con versión fijada. Lo propio se sirve desde el mismo origen. Las fuentes ya son Arial (ninguna fuente remota).
- **Todo por HTTPS** (y `wss://`): ninguna `http://` ni `ws://` fuera de `localhost`. Sin contenido mixto.
- Nada de datos sensibles en la URL (parámetros, fragmento): van en el cuerpo de una petición POST.

## 3. Sesión, tokens y cookies [TOKEN, COOKIE]

- **Los tokens de sesión y de acceso no se guardan en `localStorage`, `sessionStorage` ni `IndexedDB`**: los roba cualquier XSS. La sesión va en una cookie `HttpOnly; Secure; SameSite=Lax` (o `Strict`) que pone el servidor. JS no escribe `document.cookie` para credenciales.
- Ningún dato personal ni secreto en almacenamiento del navegador; si hace falta un dato de interfaz (idioma, tema), solo eso.
- La caducidad y el cierre de sesión los decide el servidor. El frontend avisa antes de expirar y, al cerrar sesión, llama al servidor y **borra el estado de la pantalla** (formularios, datos en memoria).
- Las páginas con datos sensibles no se cachean (`Cache-Control: no-store`, lo pone el servidor), y al volver con «atrás» después de salir no se ven datos.

## 4. CSRF y peticiones [CSRF, CORS]

- Toda petición que cambia datos (`POST`, `PUT`, `PATCH`, `DELETE`) lleva el **token CSRF** del servidor (campo oculto, o cabecera leída de una `<meta>`) y nunca usa `GET`. `fetch` con `credentials: 'same-origin'` por defecto; `include` y `no-cors` se justifican.
- Las llamadas son a la API propia, con rutas relativas. Una URL de destino que viene de un dato **no se llama** (SSRF del navegador, exfiltración): se valida contra una lista de orígenes.
- Los errores del servidor (401, 403, 429, 5xx) se tratan: 401 vuelve al acceso; 403 y 429 dicen qué ocurre sin detalles internos; el botón de enviar se bloquea hasta la respuesta (sin doble envío).
- Las respuestas se tratan como no fiables: se comprueba el tipo y la forma antes de usarlas.

## 5. Navegación, ventanas y mensajes [ENLACE, VENTANA, POSTMSG, REDIR, IFRAME, DOMINIO]

- Todo enlace a otro origen con `target="_blank"` lleva `rel="noopener noreferrer"`; `window.open` con `noopener`.
- **Redirecciones abiertas:** un destino que viene de un parámetro (`?next=`, `?redirect=`) solo se admite si es una ruta propia (empieza por una sola `/`, sin `//` ni `\`), comprobado con `new URL(destino, location.origin).origin === location.origin`.
- `postMessage`: el destino nunca es `'*'`, y el receptor comprueba `event.origin` contra una lista **y** la forma del mensaje antes de actuar.
- **Clickjacking:** la aplicación no se deja enmarcar (`frame-ancestors` o `X-Frame-Options`, del servidor); no se confía en «frame busting» de JS.
- Los `iframe` de terceros llevan `sandbox` (sin `allow-scripts` y `allow-same-origin` juntos), `title` y `referrerpolicy`.
- Sin `document.domain`.

## 6. Formularios y entradas [FORM]

- **Contraseñas:** `type="password"`, `autocomplete="current-password"` o `"new-password"`, nunca en un `GET`, y sin límite que impida pegar o usar un gestor de contraseñas. No se registran, no se copian a otro campo y no se muestran salvo con un botón «mostrar» explícito.
- Los campos con datos sensibles (tarjetas, documentos) con `autocomplete` apropiado y sin guardarlos en el cliente.
- Validación de tipo, longitud y formato en el cliente **como ayuda**; el servidor repite todas las comprobaciones. Nunca se confía en `maxlength` ni en `disabled`/`readonly` ni en campos ocultos: el usuario puede cambiarlos.
- **Subida de archivos:** `accept` y tamaño máximo comprobados en el cliente solo para avisar; el servidor valida el tipo real, el tamaño y el nombre, y nunca sirve el archivo con el tipo del cliente.
- Mensajes de error que **no revelan** si un usuario existe, ni rutas, ni versiones, ni trazas.

## 7. Secretos y registros [SECRETO, LOG, ALEATORIO, DEBUG]

- **Ningún secreto en el cliente**: ni claves de API, ni contraseñas, ni tokens fijos, ni claves privadas. Todo lo que está en JS o en el HTML lo lee cualquiera. Una clave que deba usarse desde el navegador es **pública por diseño** y se restringe en su emisor (origen, cuota). El resto pasa por el servidor.
- Números y cadenas impredecibles (identificadores, nonces, tokens): `crypto.getRandomValues` o `crypto.randomUUID`, nunca `Math.random`.
- Nada de datos personales, tokens ni contraseñas en `console.*`, en la URL ni en un servicio de analítica. Sin `console.log` ni `debugger` en la entrega. Los mapas de código no se publican.
- Los errores que se envían a un servicio de registro no llevan datos del usuario.

## 8. Dependencias y terceros [SRI]

- Cada dependencia es una puerta de entrada: la mínima, de un mantenedor activo, con versión fija y `package-lock.json`. Sin paquetes con una única función trivial, sin paquetes desconocidos con nombre parecido a uno popular (*typosquatting*).
- Ningún script de terceros (analítica, chat, mapas) sin autorización del usuario: ve toda la página y todo lo que escribe el usuario.
- `npm audit` y la comprobación de versiones oficiales antes de liberar: los avisos altos o críticos se corrigen o se justifican por escrito.
- Los binarios se ejecutan del proyecto (`npx --no-install`); nunca se descargan paquetes al vuelo ni se ejecuta código de una URL.

## 9. Cabeceras que debe poner el servidor (se comprueban, no las pone el frontend)

`Content-Security-Policy`, `Strict-Transport-Security`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: strict-origin-when-cross-origin` (o más estricta), `Permissions-Policy` (cámara, micrófono y geolocalización cerradas salvo necesidad), `Cross-Origin-Opener-Policy`, `frame-ancestors`/`X-Frame-Options` y `Cache-Control: no-store` en lo sensible. Si falta alguna, el programador de frontend lo anota como objeción al servidor (por el Orquestador); no la compensa en el cliente.

## Cómo se comprueba

- `check_frontend.py` sin errores en cada tarea; los avisos y las excepciones se explican en la ficha.
- Cada SEG-n del análisis que toque la interfaz (acceso, sesión, errores, límites) tiene un caso del Probador, con la **entrada hostil** de `tools/valores_hostiles.py` (`ataques_web`): inyección, XSS, rutas, SSRF, asignación masiva.
- En el cierre de fase, el Diseñador de interfaz y el Cuestionador revisan lo que una herramienta no ve: flujos de datos de la URL al DOM, uso de tokens y cookies, y los terceros cargados.
