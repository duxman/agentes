# Catálogo de componentes de la empresa

Lo que la empresa proporciona para construir pantallas: portales, plugins y componentes. Vive en `doc/interfaz/componentes.md` y es lo primero que se mira al diseñar o programar una pantalla (`rules/frontend-marco.md`).

No lo inventa el equipo: lo escribe quien lo proporciona, o se copia de su documentación y se dice de dónde (campo «Fuente»). Una pieza que no está aquí no se da por existente.

## Estructura

````markdown
# Catálogo de componentes

- **Fuente:** <dónde está la documentación oficial y quién lo mantiene>
- **Actualizado:** AAAA-MM-DD

## Piezas

| ID | Pieza | Tipo | Marco | Origen de instalación | Versión | Para qué sirve | Cómo se usa |
|---|---|---|---|---|---|---|---|
| CC-1 | … | portal / plugin / componente | Angular / React / sin marco | paquete, repositorio o enlace oficial | X.Y.Z | … | entradas, salidas y un ejemplo mínimo, o el enlace a su documentación |

## Cambios
````

- **Versión:** exacta, de tres cifras. La fija el catálogo; el programador no la cambia.
- **Marco:** para cuál está hecha. Una pieza de Angular no se usa en un proyecto React: se pregunta si hay equivalente.
- **Cómo se usa:** lo que el programador necesita sin abrir otra cosa: nombre, entradas, salidas, eventos y si necesita autenticación o permisos.
- **Cambios:** lo que se añade, sube o retira, con fecha. Una pieza nueva que se construye porque el catálogo no la tenía entra aquí como candidata a compartirse.
