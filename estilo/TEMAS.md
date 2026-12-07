# Temas de color con modo claro y oscuro

Añadidos el 2026-12-07 a petición del usuario: cinco temas de distinto color, cada uno con modo claro y oscuro, para los proyectos que **no llevan la marca Cencora**. El estilo por defecto sigue siendo el de Cencora (`cencora-theme.css`): un tema de color se usa solo si el proyecto lo declara, en su `CLAUDE.md` o en «Estilo» de la especificación de interfaz.

Para verlos: abre `muestra-temas.html` en el navegador (está en esta carpeta) y cambia de tema y de modo con sus dos desplegables.

## Los cinco temas

| Tema | Archivo | Primario (claro / oscuro) | Acento (claro / oscuro) | Para qué encaja |
|---|---|---|---|---|
| Océano | `tema-oceano.css` | azul `#1d4ed8` / `#60a5fa` | turquesa `#0e7490` / `#22d3ee` | Aplicaciones de gestión, lo más neutro |
| Bosque | `tema-bosque.css` | verde `#047857` / `#34d399` | ámbar `#b45309` / `#fcd34d` | Operaciones, almacén, medio ambiente |
| Atardecer | `tema-atardecer.css` | naranja `#c2410c` / `#fb923c` | índigo `#4338ca` / `#a5b4fc` | Herramientas internas que deben distinguirse de las demás |
| Cereza | `tema-cereza.css` | frambuesa `#be185d` / `#f472b6` | violeta `#6d28d9` / `#c4b5fd` | Producto con carácter propio |
| Grafito | `tema-grafito.css` | gris `#27272a` / `#e4e4e7` | verde azulado `#0f766e` / `#2dd4bf` | Paneles técnicos, mucho dato y poco color |

Los colores de estado (éxito, aviso, error, información) son los mismos en los cinco.

## Cómo se usan

Son dos hojas: `tema-base.css` trae los componentes y no tiene ningún color; `tema-<nombre>.css` trae solo los colores.

```
python tools/check_estilo.py --instalar <carpeta de estáticos> --tema oceano
```

Copia las dos sin pasar por el modelo y dice cómo enlazarlas:

```html
<link rel="stylesheet" href="…/tema-base.css">
<link rel="stylesheet" href="…/tema-oceano.css">
```

- **No se editan** (el validador rechaza una copia modificada). Lo propio de la aplicación va en un CSS aparte, con los tokens.
- **Uno solo por página**, y nunca junto a `cencora-theme.css`.
- Cambiar de tema es cambiar la segunda hoja: las clases y los tokens son los mismos en los cinco.

## Claro y oscuro

- Sin hacer nada, la página **sigue al sistema** (`prefers-color-scheme`).
- Para fijar el modo: `<html data-theme="light">` o `<html data-theme="dark">`.
- Si la aplicación ofrece un interruptor, pone o quita ese atributo desde un archivo JS (sin scripts en línea) y guarda la preferencia como dato de interfaz. `muestra-temas.js` es el ejemplo.
- **Todo color sale de un token.** Un color escrito a mano no cambia con el modo: por eso en un tema con modo oscuro la regla «colores solo con tokens» no admite excepciones.

## Clases y tokens

Las clases son las de `cencora-theme.css` (`.cen-container`, `.cen-header`, `.cen-hero`, `.cen-btn`, `.cen-card`, `.cen-field`, `.cen-input`, `.cen-table`, `.cen-badge`, `.cen-alert`, `.cen-footer` y sus variantes), y lo que dice `CENCORA-STYLE-GUIDE.md` sobre composición vale igual. Los tokens de tipografía, espaciado y forma (`--cen-font`, `--cen-fs-*`, `--cen-s1`…`--cen-s8`, `--cen-radius`, `--cen-focus`) también.

Los tokens de color tienen nombre por su función, no por su color:

| Token | Para qué |
|---|---|
| `--cen-primary`, `--cen-primary-hover` | Botón primario, borde superior de tarjeta, bloque destacado |
| `--cen-on-primary` | Texto sobre el primario |
| `--cen-primary-soft` | Fondo suave: fila al pasar el ratón, insignia |
| `--cen-heading` | Títulos, etiquetas y texto del botón secundario |
| `--cen-accent`, `--cen-accent-hover`, `--cen-on-accent` | Foco, botón de acento, variante de tarjeta, y el texto sobre él |
| `--cen-header-bg`, `--cen-on-header` | Cabecera, cabecera de tabla y portada, y el texto sobre ellas |
| `--cen-link` | Enlaces |
| `--cen-text`, `--cen-gray` | Texto de cuerpo y texto secundario (también el borde de los campos) |
| `--cen-bg`, `--cen-bg-alt`, `--cen-surface` | Fondo de página, fondo alterno y fondo de tarjetas y campos |
| `--cen-gray-300` | Bordes |
| `--cen-success`, `--cen-warning`, `--cen-danger`, `--cen-info` | Estados, como texto o borde |
| `--cen-success-soft`, `--cen-warning-soft`, `--cen-danger-soft`, `--cen-info-soft` | Fondo de cada estado |
| `--cen-shadow`, `--cen-shadow-lg`, `--cen-grad-hero` | Sombras y degradado de la portada |

Diferencias con el tema de Cencora:

- `--cen-purple`, `--cen-purple-700`, `--cen-purple-100`, `--cen-cyan` y `--cen-cyan-700` existen como alias del primario y del acento, para que el código escrito con esos nombres sirva igual. En código nuevo se usan los nombres de la tabla.
- **Para texto sobre el fondo de la página no se usa el primario, sino `--cen-heading`:** en modo oscuro el primario es un tono claro pensado para rellenos.
- `--cen-white` no existe: para un fondo, `--cen-surface`; para texto sobre el primario, `--cen-on-primary`. Tampoco `--cen-magenta`, `--cen-green` ni `--cen-amber`, que son de la marca.

## Qué reglas cambian y cuáles no

De `interfaz-cencora.md`, con un tema de color:

- **Cambian** la 1 (se cargan `tema-base.css` y `tema-<nombre>.css` en lugar de `cencora-theme.css`) y la 4 (la paleta es la del tema; puede ser cálida).
- **Siguen igual** todas las demás: colores solo con tokens, Arial, sobrio, un único botón primario por vista, accesibilidad AA, responsive, y las librerías en local (`interfaz-librerias.md`).

## Contraste

Cada tema, en claro y en oscuro, cumple AA: 4,5:1 en todo el texto (cuerpo, secundario, títulos, enlaces, texto sobre botones y cabecera, estados sobre su fondo) y 3:1 en el primario, el acento y el borde de los campos contra el fondo. Lo comprueba `pruebas/test_temas.py` del paquete leyendo los propios archivos, así que un cambio de color que lo rompa no pasa.

## Lo que no hay

- **Capa para Bootstrap ni para APEX.** Estos temas son para HTML, plantillas de servidor y React o Vue sin Bootstrap. Con Bootstrap o con APEX, hoy solo existe el estilo de Cencora.
- **Tema propio de un proyecto.** Para otro color se añade un tema al paquete: copiar un `tema-<nombre>.css`, cambiar sus valores (los dos bloques del modo oscuro, iguales), añadir el nombre a `TEMAS_COLOR` en `tools/check_estilo.py` y a las listas de `muestra-temas.html` y `muestra-temas.js`, y pasar las pruebas (`python pruebas/test_temas.py`): miden el contraste del tema nuevo sin tocar nada más.
