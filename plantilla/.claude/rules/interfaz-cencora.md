---
paths:
  - "**/*.css"
  - "**/*.scss"
  - "**/application.apx"
  - "**/theme.apx"
  - "**/*.html"
  - "**/*.htm"
  - "**/*.jsx"
  - "**/*.tsx"
  - "**/*.vue"
  - "**/*.jsp"
  - "**/*.ftl"
  - "**/templates/**"
  - "**/static/**"
  - "doc/interfaz/**"
---

# Interfaz: estilo Cencora

> Texto original. Nombres de antes: «Analista funcional» es `analista`; «Ingeniero de diseño» y «Faseador», `arquitecto`; «Probador funcional», `probador`; «Cuestionador técnico», `cuestionador`; «Experto en bases de datos», `experto-bd`. Los canales directos ya no existen: lo que haga falta va en la entrega.

Toda interfaz web que genera el equipo lleva el estilo corporativo de Cencora. Las reglas completas, la paleta y los componentes están en `.agentes/estilo/CENCORA-STYLE-GUIDE.md`; **no se leen enteras salvo que haga falta un componente o un caso que aquí no está**. Esto es lo que se cumple siempre.

## Reglas

1. **Una sola fuente de estilos**: `cencora-theme.css` (HTML, plantillas, React, Vue); si el proyecto usa **Bootstrap 5.3**, `cencora-bootstrap.css` cargado **después** de `bootstrap.min.css` (copia local con su versión anotada, nunca de un CDN: [interfaz-librerias.md](interfaz-librerias.md)); en **Oracle APEX 26.1**, `cencora-apex.css` sobre Universal Theme (ver «APEX» más abajo). Nunca dos a la vez. **No se editan**: están en `.agentes/estilo/` y el validador rechaza una copia modificada. Lo propio de la aplicación va en un CSS aparte.
2. **Colores solo con tokens**: `var(--cen-*)` (o las variables `--bs-*` ya mapeadas con Bootstrap). Prohibido `#hex`, `rgb()`, `hsl()` y nombres de color en los archivos de la aplicación.
3. **Arial en todo.** Sin Inter, Roboto, Calibri, Aptos ni fuentes remotas (`@font-face`, Google Fonts).
4. **Paleta fría**: blanco, violeta `#461E96`, cian, grises. Sin beige, crema ni neutros cálidos. Contenido sobre blanco; títulos violeta en peso regular (H3 en negrita) y sin subrayado.
5. **Sobrio**: esquinas de 4 a 8 px (nunca más de 12), sombras suaves, sin animaciones decorativas ni emojis.
6. **Un único botón primario por vista** (`.cen-btn` o `.btn-primary`); el resto, secundarios.
7. **Accesibilidad AA**: etiqueta en cada campo, foco visible (`--cen-focus`; nunca `outline: none` sin sustituto), navegación por teclado, `alt` en las imágenes, `lang` en `<html>`, texto oscuro `#00263A` (no blanco) sobre cian o ámbar.
8. **Responsive** desde el móvil (`meta viewport`, comprobar a 640 px) y `prefers-reduced-motion` respetado.
9. **El logotipo no se inventa ni se redibuja**: asset oficial del proyecto o, si no existe, el texto «cencora» como marcador.

## Instalar el tema

`python tools/check_estilo.py --instalar <carpeta de estáticos>` (con `--bootstrap` para `cencora-bootstrap.css`). Copia el original sin pasar por el modelo y dice cómo enlazarlo. Carpeta habitual:

| Proyecto | Estáticos | Enlace |
|---|---|---|
| Spring Boot con Thymeleaf | `src/main/resources/static/css/` | `th:href="@{/css/cencora-theme.css}"` |
| Python (Flask, Django, FastAPI con plantillas) | `static/css/` | la función de estáticos del framework |
| React, Vue, Tailwind | la que use el proyecto | `import` una vez en la entrada; con Tailwind o un tema de framework, **mapear los tokens** en su configuración en vez de copiar valores |

## APEX (26.1, Universal Theme)

Decidido por el usuario el 2026-11-22: **APEX lleva el estilo de la empresa igual que Bootstrap**, como una capa que no se edita sobre el tema de Oracle.

- **Base:** Universal Theme con el estilo **Vita** (el que Oracle declara probado en accesibilidad). No se edita el tema ni se crean plantillas propias para cambiar colores.
- **Capa corporativa:** `cencora-apex.css` cambia las variables de Universal Theme (`--ut-palette-*`, `--ut-base-font-family`, `--ut-region-*`, `--ut-border-radius`…) a los tokens `--cen-*`. Se instala como archivo estático de la aplicación con `python tools/check_estilo.py --instalar apex/<alias>/shared-components/static-files/css --apex`, se declara en `shared-components/static-files.apx` (`file "css/cencora-apex.css" ( mimeType: text/css  charSet: utf-8 )`) y se carga a nivel de aplicación, después del tema, en `application.apx`: `css { fileUrls: #APP_FILES#css/cencora-apex.css }`. `check_estilo.py` sobre la carpeta de la aplicación da error si `application.apx` no lo carga o si la copia está tocada.
- **Lo propio de la aplicación** va en otro CSS estático (`css/app.css`) con `var(--cen-*)` y las clases de Universal Theme; **nunca** CSS en línea en las páginas (`inlineCss` de un `.apx`) ni colores en Theme Roller, que se pierden al refrescar el tema.
- **Componentes:** los de Universal Theme con sus opciones de plantilla (*template options*), que son declarativas y sobreviven a las actualizaciones; la aplicación de referencia (oracleapex.com/ut) y el inventario de las skills de Oracle (`.claude/skills/apex/`) dicen cuáles hay.
- **Actualizar APEX** (26.1 → 26.2…): las variables `--ut-*` y las clases `.t-Header` se comprueban contra la documentación de la versión nueva (`#APEX_FILES#themes/theme_42/<versión>/docs/Core.html` en la propia instancia) y, si cambian, se publica una versión nueva de `cencora-apex.css`; la aplicación no se toca.

**Si el usuario entrega otro estilo de empresa** (por ejemplo el tema AH-APEX o una guía nueva), se incorpora igual que este: un CSS de capa sin editar en `estilo/`, su nombre en `TEMAS` de `check_estilo.py` y la regla en este archivo. Mientras tanto, el que declare el `CLAUDE.md` del proyecto manda sobre `cencora-apex.css`.

## Temas de color, con modo claro y oscuro

Añadidos el 2026-12-07 a petición del usuario, para los proyectos que **no llevan la marca Cencora**: `oceano`, `bosque`, `atardecer`, `cereza` y `grafito`. Se usan **solo si el proyecto lo declara** (en su `CLAUDE.md` o en «Estilo» de la especificación de interfaz); si no declara nada, el estilo es el de Cencora.

- Son dos hojas: `tema-base.css` (los componentes, con las mismas clases `.cen-*`) y `tema-<nombre>.css` (los colores). Se instalan con `python tools/check_estilo.py --instalar <carpeta de estáticos> --tema <nombre>` y no se editan.
- El modo sigue al sistema; `<html data-theme="light">` o `data-theme="dark"` lo fija.
- De las reglas de arriba cambian la 1 (qué hojas se cargan) y la 4 (la paleta es la del tema). Las demás siguen igual, y la 2 sin excepciones: un color escrito a mano no cambia con el modo.
- Para texto sobre el fondo se usa `--cen-heading`, no el primario. Tokens, colores de cada tema y lo que no hay (capa para Bootstrap y para APEX): `.agentes/estilo/TEMAS.md`. Para verlos: `.agentes/estilo/muestra-temas.html`.

## Quién hace qué

- **Diseñador de interfaz** (cuando el desarrollo tiene pantallas relevantes): escribe la especificación visual en `doc/interfaz/<nombre>.md` antes de fasear y revisa la interfaz al cerrar la fase. Solo escribe en `doc/interfaz/`.
- **Programador frontend:** implementa las pantallas con las clases del tema (`.cen-*`, `.btn`, `.card`…) y las reglas de `frontend.md` y `frontend-seguridad.md`. Antes de dar la tarea por hecha, `python tools/check_estilo.py` y `python tools/check_frontend.py` sobre lo tocado, sin errores (los avisos se justifican en la ficha). Los programadores de servidor (Java, Python) dan los datos y no tocan las pantallas.
- **Probador funcional:** en pantallas añade casos manuales de teclado, foco y 640 px (sección 7 de la guía).

## Especificación de interfaz (`doc/interfaz/<nombre>.md`)

Lo que cada pantalla necesita para que el programador no improvise. Sin código de lógica ni colores: se nombran componentes del tema.

````markdown
# Interfaz: <nombre>

- **Análisis de origen:** doc/analisis/<…>.md
- **Estilo:** cencora-theme | cencora-bootstrap | cencora-apex (APEX 26.1) | tema-<nombre> (tema de color) | el que declare el proyecto
- **Estado:** borrador | aprobado

## Pantallas

| ID | Pantalla | Actor | RF | Objetivo |
|---|---|---|---|---|
| PT-1 | … | AT-1 | RF-1 | … |

## PT-1 · <nombre>

- **Composición:** cabecera `.cen-header`, contenido en tarjetas `.cen-card`, …
- **Campos:** nombre, tipo, obligatorio, validación y **mensaje de error exacto**.
- **Acción primaria:** una. **Secundarias:** …
- **Estados:** vacío, cargando, error, éxito (qué se ve en cada uno).
- **Accesibilidad:** orden de tabulación, etiquetas, foco inicial.
- **Responsive:** qué cambia a 640 px.

## Navegación

PT-1 → PT-2 al …
````

Cada RF con interfaz aparece en al menos una pantalla; lo que el análisis no dice es una pregunta abierta, no una decisión del diseñador.

## Revisión (modo *revisar*)

Estática, sobre el código y las plantillas: ejecuta `check_estilo.py`, recorre la lista de verificación de la sección 7 de la guía y escribe `doc/interfaz/revision-AAAA-MM-DD.md` con hallazgos de tipo `estilo`, `accesibilidad`, `responsive` o `consistencia`. **Sin navegador no se ve el resultado renderizado**: contraste real, desbordes y aspecto a 640 px quedan marcados como «no verificado» para que los compruebe una persona (o una captura).
