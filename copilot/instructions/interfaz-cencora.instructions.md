---
applyTo: "**/*.css, **/*.scss, **/*.html, **/*.htm, **/*.jsx, **/*.tsx, **/*.vue, **/*.jsp, **/*.ftl, **/templates/**, **/static/**, doc/interfaz/**"
name: "Interfaz: estilo corporativo Cencora"
description: "Use when building, specifying or reviewing a web user interface (pantallas, plantillas, CSS, Bootstrap, React/Vue): tokens de color y Arial obligatorios, hoja cencora-theme.css o cencora-bootstrap.css sin editar, composición de pantallas, accesibilidad AA, instalación del tema, validador check_estilo y especificación de interfaz en doc/interfaz/."
---

# Interfaz: estilo Cencora

Toda interfaz web que genera el equipo lleva el estilo corporativo de Cencora. Las reglas completas, la paleta y los componentes están en `.agentes/estilo/CENCORA-STYLE-GUIDE.md`; **no se leen enteras salvo que haga falta un componente o un caso que aquí no está**. Esto es lo que se cumple siempre.

## Reglas

1. **Una sola fuente de estilos**: `cencora-theme.css` (HTML, plantillas, React, Vue) o, si el proyecto usa **Bootstrap 5.3**, `cencora-bootstrap.css` cargado **después** de `bootstrap.min.css`. Nunca los dos. **No se editan**: están en `.agentes/estilo/` y el validador rechaza una copia modificada. Lo propio de la aplicación va en un CSS aparte.
2. **Colores solo con tokens**: `var(--cen-*)` (o las variables `--bs-*` ya mapeadas con Bootstrap). Prohibido `#hex`, `rgb()`, `hsl()` y nombres de color en los archivos de la aplicación.
3. **Arial en todo.** Sin Inter, Roboto, Calibri, Aptos ni fuentes remotas (`@font-face`, Google Fonts).
4. **Paleta fría**: blanco, violeta `#461E96`, cian, grises. Sin beige, crema ni neutros cálidos. Contenido sobre blanco; títulos violeta en peso regular (H3 en negrita) y sin subrayado.
5. **Sobrio**: esquinas de 4 a 8 px (nunca más de 12), sombras suaves, sin animaciones decorativas ni emojis.
6. **Un único botón primario por vista** (`.cen-btn` o `.btn-primary`); el resto, secundarios.
7. **Accesibilidad AA**: etiqueta en cada campo, foco visible (`--cen-focus`; nunca `outline: none` sin sustituto), navegación por teclado, `alt` en las imágenes, `lang` en `<html>`, texto oscuro `#00263A` (no blanco) sobre cian o ámbar.
8. **Responsive** desde el móvil (`meta viewport`, comprobar a 640 px) y `prefers-reduced-motion` respetado.
9. **El logotipo no se inventa ni se redibuja**: asset oficial del proyecto o, si no existe, el texto «cencora» como marcador.

## Instalar el tema

`py -3 tools/check_estilo.py --instalar <carpeta de estáticos>` (con `--bootstrap` para `cencora-bootstrap.css`). Copia el original sin pasar por el modelo y dice cómo enlazarlo. Carpeta habitual:

| Proyecto | Estáticos | Enlace |
|---|---|---|
| Spring Boot con Thymeleaf | `src/main/resources/static/css/` | `th:href="@{/css/cencora-theme.css}"` |
| Python (Flask, Django, FastAPI con plantillas) | `static/css/` | la función de estáticos del framework |
| React, Vue, Tailwind | la que use el proyecto | `import` una vez en la entrada; con Tailwind o un tema de framework, **mapear los tokens** en su configuración en vez de copiar valores |

**APEX no usa estos CSS por defecto**: el estándar de desarrollo de Alliance manda el tema AH-APEX y sus pantallas plantilla. Solo se aplican a una aplicación APEX si el usuario lo decide y lo deja escrito en el `CLAUDE.md` del proyecto.

## Quién hace qué

- **Diseñador de interfaz** (cuando el desarrollo tiene pantallas relevantes): escribe la especificación visual en `doc/interfaz/<nombre>.md` antes de fasear y revisa la interfaz al cerrar la fase. Solo escribe en `doc/interfaz/`.
- **Programador frontend:** implementa las pantallas con las clases del tema (`.cen-*`, `.btn`, `.card`…) y las reglas de `frontend.instructions.md` y `frontend-seguridad.instructions.md`. Antes de dar la tarea por hecha, `py -3 tools/check_estilo.py` y `py -3 tools/check_frontend.py` sobre lo tocado, sin errores (los avisos se justifican en la ficha). Los programadores de servidor (Java, Python) dan los datos y no tocan las pantallas.
- **Probador funcional:** en pantallas añade casos manuales de teclado, foco y 640 px (sección 7 de la guía).

## Especificación de interfaz (`doc/interfaz/<nombre>.md`)

Lo que cada pantalla necesita para que el programador no improvise. Sin código de lógica ni colores: se nombran componentes del tema.

````markdown
# Interfaz: <nombre>

- **Análisis de origen:** doc/analisis/<…>.md
- **Estilo:** cencora-theme | cencora-bootstrap | APEX AH-APEX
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
