# Guía de estilo Cencora para agentes de programación (aplicaciones web)

> Colocar este fichero como `CLAUDE.md` / `AGENTS.md` (o referenciarlo desde él) junto a `cencora-theme.css`.
> Los agentes DEBEN seguir estas reglas en toda interfaz que generen.

## 1. Reglas obligatorias

1. Importar `cencora-theme.css` y usar sus variables CSS (`var(--cen-*)`). **No hardcodear colores** fuera de los tokens.
2. Fuente: **Arial en todo** (títulos y cuerpo). Prohibido Inter, Roboto, Calibri, Aptos u otras fuentes.
3. Paleta fría: blanco, violeta, cian y grises. **Prohibidos** beige, crema o neutros cálidos.
4. Fondo de contenido blanco; títulos en violeta `#461E96` con peso regular; texto de cuerpo `#3B3B3B`.
5. Sobrio y corporativo: esquinas 4–8 px, sombras suaves, sin efectos llamativos ni emojis decorativos.
6. Sin subrayado bajo los títulos: la separación se hace con espacio en blanco.
7. Accesibilidad WCAG AA: contraste suficiente, foco visible (`--cen-focus`), etiquetas en formularios, navegación por teclado.
8. Responsive (mobile first); respetar `prefers-reduced-motion`.

## 2. Paleta

| Rol | Token | Hex | Uso |
|---|---|---|---|
| Primario | `--cen-purple` | `#461E96` | Títulos, cabecera, botón primario, cabeceras de tabla |
| Acento | `--cen-cyan` | `#00B4E6` | Foco, divisores, botón de acento, resaltados |
| Acento puntual | `--cen-magenta` | `#E6008C` | Máx. un detalle por vista; gradientes de portada |
| Éxito | `--cen-green` / `--cen-success` | `#00DC8C` / `#00A86B` | Estados correctos (usar el oscuro para texto) |
| Aviso | `--cen-amber` / `--cen-warning` | `#FFA400` / `#B87400` | Advertencias |
| Error | `--cen-danger` | `#C4126B` | Errores y validación |
| Texto | `--cen-text` | `#3B3B3B` | Cuerpo |
| Texto secundario | `--cen-gray` | `#6E6E6E` | Ayudas, metadatos |
| Fondo alterno | `--cen-bg-alt` | `#F5F5F5` | Secciones, filas pares |
| Enlace | `--cen-link` | `#0073BE` | Hipervínculos |

Reparto recomendado: ~70 % blanco/gris, ~20 % violeta, ~10 % cian/magenta/semánticos.

## 3. Tipografía (Arial)

| Elemento | Tamaño | Peso | Color |
|---|---|---|---|
| H1 | 36 px | Regular | Violeta |
| H2 | 28 px | Regular | Violeta |
| H3 | 20 px | Bold | Violeta |
| Cuerpo | 16 px | Regular | `#3B3B3B` |
| Auxiliar | 14 px / 12 px | Regular | Gris |
| Sobre fondo violeta/gradiente | — | — | Blanco |

## 4. Composición de pantallas

- **Cabecera**: barra violeta, wordmark "cencora" en minúsculas a la izquierda, navegación en blanco; elemento activo con subrayado cian.
- **Hero / portada**: gradiente violeta → magenta (`--cen-grad-hero`) con texto blanco. Variante azul: `--cen-grad-blue`.
- **Contenido**: fondo blanco, contenedor máx. 1200 px, rejilla de tarjetas con borde superior violeta (cian para variantes).
- **Llamadas destacadas**: bloque violeta o cian con texto blanco (`.cen-card--highlight`).
- **Tablas**: cabecera violeta con texto blanco, filas alternas blanco/`#F5F5F5`.
- **Pie**: gris claro con texto "Confidential" y fecha, tamaño 12 px.
- **Botones**: un único botón primario por vista (`.cen-btn`); secundarios con `.cen-btn--secondary`.

## 5. Componentes disponibles (`cencora-theme.css`)

`.cen-container`, `.cen-section(--alt)`, `.cen-grid`, `.cen-header`, `.cen-logo`, `.cen-hero`, `.cen-btn(--secondary|--accent)`, `.cen-card(--accent|--highlight)`, `.cen-field`, `.cen-label`, `.cen-input|select|textarea`, `.cen-error`, `.cen-table`, `.cen-badge(--success|warning|danger)`, `.cen-alert(--success|warning|danger)`, `.cen-footer`.

Si el proyecto usa Tailwind, React o similar, mapear estos tokens a `tailwind.config` / tema del framework en lugar de duplicar valores.

## 6. Prohibiciones

- Colores o fuentes fuera de los tokens.
- Beige/crema, degradados arcoíris, sombras pesadas, bordes muy redondeados (>12 px), animaciones decorativas.
- Reproducir o inventar el logotipo oficial de Cencora: usar el asset oficial proporcionado; si no existe, un marcador de texto "cencora".
- Texto blanco sobre cian o ámbar sin verificar contraste (usar texto oscuro `#00263A`).

## 7. Checklist de verificación antes de entregar

- [ ] Todo el texto en Arial.
- [ ] Solo variables `--cen-*` para color.
- [ ] Títulos violeta (o blancos sobre fondo oscuro).
- [ ] Sin tonos cálidos de fondo.
- [ ] Un único botón primario por vista.
- [ ] Foco visible y contraste AA.
- [ ] Correcto en móvil (≤ 640 px) y escritorio.

## 8. Prompt reutilizable para el agente

> Diseña la aplicación web siguiendo `CENCORA-STYLE-GUIDE.md` y usa `cencora-theme.css` como única fuente de estilos. Arial en todo, paleta violeta `#461E96` + cian `#00B4E6`, fondo blanco, estilo corporativo sobrio y accesible. No introduzcas colores ni fuentes fuera de los tokens. Al terminar, verifica el checklist de la sección 7.
