---
paths:
  - "**/*.html"
  - "**/*.htm"
  - "**/*.css"
  - "**/*.scss"
  - "**/*.js"
  - "**/*.mjs"
  - "**/*.ts"
  - "**/*.jsx"
  - "**/*.tsx"
  - "**/*.vue"
  - "**/*.jsp"
  - "**/*.ftl"
  - "**/*.apx"
  - "**/templates/**"
  - "**/static/**"
  - "package.json"
  - "doc/librerias-web.md"
---

# Interfaz: librerías de CSS y JavaScript, siempre en local

Decidido por el usuario el 2026-12-07. Vale para **cualquier frontend** del equipo, en cualquier tecnología: HTML suelto, plantillas de Java o de Python, React o Vue, APEX, Salesforce o una PoC.

Toda librería de CSS o de JavaScript que no es código del proyecto (Bootstrap, jQuery o cualquier otra: tablas, gráficos, selectores de fecha, iconos) **se usa en una versión concreta, anotada y descargada, y se sirve desde el propio proyecto. Nunca se carga de internet.**

## Reglas

1. **Nunca online.** Ninguna página, plantilla, hoja de estilo ni módulo carga una librería de un CDN ni de otra dirección externa. No vale `<script src="https://…">`, ni `<link href="https://…">`, ni `@import url(https://…)`, ni `import … from "https://…"`. Llevar `integrity` (SRI) no lo cambia: la librería va en local.
2. **Una versión concreta.** Un número exacto, de tres cifras (`X.Y.Z`); nunca «la última» ni un rango. Si el proyecto ya usa una versión, se respeta. Si la librería es nueva, la versión se consulta en su fuente oficial en ese momento, **nunca de memoria**; en un desarrollo con arquitectura la propone el `arquitecto` en «Plataformas y versiones».
3. **Se descarga de la fuente oficial** (la web o el repositorio de la librería, o el registro de npm): los archivos de distribución, tal cual. Si desde este equipo no se puede descargar, se dice y se le pide el archivo al usuario. No se sustituye por el enlace al CDN ni por una copia de otra procedencia.
4. **Se guarda dentro del proyecto**, en la carpeta de estáticos, con el nombre y la versión en la ruta: `<estáticos>/vendor/<librería>/<versión>/` (por ejemplo `static/vendor/bootstrap/<X.Y.Z>/css/bootstrap.min.css`). Se sube a git con el resto del proyecto, y las páginas la enlazan con esa ruta local.
5. **Se anota** en `doc/librerias-web.md`, una fila por librería (formato más abajo). Sin su fila, la librería no está añadida.
6. **No se edita.** Una copia descargada no se toca, ni para corregirla ni para ponerle cabecera: lo propio de la aplicación va en archivos propios. `check_frontend.py`, `check_estilo.py` y `check_cabecera.py` no revisan lo que hay en una carpeta `vendor/`.
7. **Cambiar de versión** es un cambio como cualquier otro: carpeta nueva con la versión nueva, enlaces actualizados, fila actualizada en el registro (la anterior pasa a «Cambios») y la carpeta antigua se quita cuando ya nada la usa. Añadir o subir una librería se dice en la entrega.

## Según el proyecto

| Proyecto | Cómo se cumple |
|---|---|
| HTML y plantillas de servidor (Thymeleaf, JSP, FreeMarker, Jinja, Django) | En `<estáticos>/vendor/<librería>/<versión>/`, enlazada con la función de estáticos del framework. La carpeta de estáticos es la misma del tema (`interfaz-cencora.md`, «Instalar el tema»). |
| Proyecto con `package.json` y empaquetador (React, Vue…) | La versión exacta va en `package.json` (sin `^` ni `~`) con su `package-lock.json`, se instala con `npm ci` y el empaquetador la sirve con la aplicación. No hace falta `vendor/`; la fila del registro, sí. Ningún `<script>` ni `<link>` a un CDN en la página de entrada. |
| Oracle APEX | Archivo estático de la aplicación (`#APP_FILES#…`, igual que el tema), nunca una dirección externa. Las librerías que ya trae APEX con su tema se usan tal cual: no se carga otra copia. |
| Salesforce (LWC) | Recurso estático (`salesforce-lwc.md`). |
| PoC | Igual: descargada y en local. La fila puede ir en la ficha de la PoC. |

**Si el proyecto ya carga librerías de internet,** se dice en la entrega. Al pasarlas a local se usa **la misma versión** que se cargaba: no se sube de versión de paso. Si el enlace no fijaba versión, cuál se usa es una pregunta.

## El registro (`doc/librerias-web.md`)

```markdown
# Librerías web

| Librería | Versión | Dónde está | Descargada de | Fecha | Licencia | Para qué |
|---|---|---|---|---|---|---|
| <nombre> | <X.Y.Z> | `static/vendor/<nombre>/<X.Y.Z>/` | <dirección oficial de la descarga> | AAAA-MM-DD | <licencia> | <qué resuelve> |

## Cambios

- AAAA-MM-DD · <librería>: de <versión> a <versión> · <motivo>
```

## Lo que no se puede descargar

Un **servicio** de terceros que solo existe en línea (mapas, pasarela de pago, captcha, analítica) no es una librería y no se puede copiar. Sigue necesitando la autorización del usuario (`frontend-seguridad.md`, §8), se anota igual en el registro y en el código se marca `frontend-ok EXTERNO: <motivo>` en la línea o en la anterior: el validador lo deja como aviso y se le presenta al usuario como decisión. No se usa para saltarse la regla con una librería que sí se puede descargar.

## Cómo se comprueba

- `python tools/check_frontend.py <carpetas>` da error **[EXTERNO]** ante un script, una hoja de estilo o un `import` cargados de internet.
- `python tools/check_estilo.py <carpetas>` da error ante un `@import` o un `url()` remotos en un CSS.
- Quien revisa comprueba lo que la herramienta no ve: que cada librería de `vendor/` (o de `package.json`) tiene su fila y que la versión de la ruta es la del registro.
