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
  - "**/*.ftl"
  - "**/*.jsp"
  - "**/templates/**"
  - "**/static/**"
  - "package.json"
---

# Frontend en este repositorio

> Texto original. Nombres de antes: «Analista funcional» es `analista`; «Ingeniero de diseño» y «Faseador», `arquitecto`; «Probador funcional», `probador`; «Cuestionador técnico», `cuestionador`; «Experto en bases de datos», `experto-bd`. Los canales directos ya no existen: lo que haga falta va en la entrega.

El proceso de trabajo está en [proceso-comun.md](proceso-comun.md). El estilo visual (colores, Arial, tema) está en [interfaz-cencora.md](interfaz-cencora.md) y la **seguridad** en [frontend-seguridad.md](frontend-seguridad.md): se leen las dos siempre. Aquí va lo propio del frontend.

## Premisas

- **Documentación en código.** [documentacion-codigo.md](../formatos/documentacion-codigo.md): JSDoc en cada función y módulo de JS o TS (qué hace y para qué sirve), y en HTML y CSS un comentario de sección donde la estructura no se explique sola.
- **Cabecera de archivo** en JS y TS (versión, fecha y hora, función, último cambio): como en el resto del equipo, la estampa `python tools/check_cabecera.py --git --estampar`. HTML y CSS no la llevan.
- **Las herramientas del proyecto mandan**: el empaquetador, el linter (ESLint), el formateador (Prettier), Stylelint y el marco de pruebas que ya use. No se cambia su configuración ni se introduce otra sin decirlo.
- **Versiones fijadas.** Navegadores objetivo, Node y cada dependencia se declaran en `package.json` (`engines`, `browserslist`) y no se cambian sin decirlo. La versión de una librería se consulta en su fuente oficial cuando se elige, con fecha. **Nunca de memoria.** Una dependencia nueva se justifica por escrito (qué problema resuelve, tamaño, mantenimiento, licencia) y pasa por el Cuestionador.
- **Sin framework si no hace falta.** HTML, CSS y JS de navegador resuelven la mayoría de las pantallas de un entorno empresarial. Angular o React solo si la arquitectura lo decidió (`doc/arquitectura/`): el marco se pregunta, nunca se supone, y antes se usa lo que ya ofrece la empresa ([frontend-marco.md](frontend-marco.md), [frontend-angular.md](frontend-angular.md), [frontend-react.md](frontend-react.md)). Vue u otro, solo por decisión de arquitectura.
- **El navegador no es de fiar.** Todo lo que valida el cliente se vuelve a validar en el servidor. La validación del cliente es solo ayuda al usuario.
- **El servidor manda en la seguridad** (cabeceras, cookies, CSRF, autorización): el frontend se adapta y lo comprueba, no lo sustituye.

## HTML

- **Semántico.** `header`, `nav`, `main` (uno), `section`, `article`, `aside`, `footer`; un único `h1` y los niveles sin saltos; listas para listas, `table` con `th` para datos tabulares (nunca para maquetar), `button` para acciones y `a` para navegar. `div` y `span` solo cuando nada más sirve.
- `<!doctype html>`, `lang` correcto, `meta charset`, `meta viewport` y un `title` que diga dónde está el usuario.
- Cada campo con su `label` (`for`/`id` o envolviéndolo), el tipo y el `autocomplete` correctos (`email`, `tel`, `current-password`, `new-password`, `one-time-code`), `required` y `inputmode` donde ayuden. Los botones llevan `type` (`button`, `submit`).
- Sin manejadores en línea (`onclick=…`), sin `style=` salvo valores calculados que no puedan ir a una clase, sin etiquetas obsoletas (`center`, `font`).

## CSS

- Las variables del tema (`var(--cen-*)`) para color, espacio y radio: ningún valor suelto (`interfaz-cencora`). Nombres de clase que digan **qué es**, no cómo se ve (`.alerta-error`, no `.rojo`). Una convención (BEM o la del proyecto) y la misma en todo el código.
- Móvil primero, `rem` para texto y espaciado, Flexbox y Grid para maquetar (nada de tablas ni `float` para maquetar). Sin `!important` salvo para vencer una librería, y dicho en el comentario.
- Selectores cortos y poco específicos; sin `#id` para dar estilo.

## JavaScript y TypeScript

- Módulos ES (`type="module"`), `'use strict'`, `const` por defecto y `let` si cambia; nunca `var`. `===` siempre. Funciones pequeñas con un solo propósito y nombres que se lean como frases (`mostrarErrorDeCampo`, no `fnErr2`). Sin números ni textos mágicos: constantes con nombre.
- **TypeScript** si el proyecto ya lo usa: `strict` activado, sin `any` (usa `unknown` y se acota).
- El DOM se toca poco y en un solo lugar: el estado se guarda en una variable, y el DOM se pinta a partir de él. Los datos del servidor se pintan con `textContent` o creando nodos.
- **Asincronía:** `async/await` con `try/catch` en cada llamada de red; un tiempo máximo (`AbortController`) y un mensaje claro al usuario si falla. Nada de `.then` sin `.catch`.
- Eventos con `addEventListener` y delegación cuando hay listas; se limpian los que se crean y se destruyen.
- Sin `console.log`, `alert`, `debugger` ni código comentado en la entrega.

## Usabilidad

- **Cada acción responde** a tiempo: estado de carga visible (y botón desactivado para evitar el doble envío), de éxito, de error y de vacío. Ninguna pantalla en blanco.
- **Errores que ayudan:** dicen qué pasó y qué hacer, junto al campo y también como resumen (`role="alert"`), sin códigos ni trazas. El texto que escribió el usuario no se borra al fallar.
- **Confirmación en lo destructivo**, con el nombre de lo que se borra; y deshacer cuando sea posible.
- **Formularios cortos y ordenados**: una columna, etiquetas visibles (no solo `placeholder`), validación al salir del campo y al enviar, y el primer error enfocado.
- **Textos en el idioma del usuario**, claros y consistentes: el mismo verbo para la misma acción en toda la aplicación.
- **Teclado y lectores de pantalla:** todo se usa sin ratón, el foco es visible y sigue un orden lógico, los diálogos atrapan y devuelven el foco, `aria-live` para mensajes dinámicos, `aria-*` solo cuando el HTML no basta. Objetivos táctiles de al menos 44 px. Contraste AA.
- **Móvil primero** y comprobado a 640 px; sin desplazamiento horizontal.

## Rendimiento

- Imágenes con `width`/`height`, `loading="lazy"` fuera de la primera pantalla y formatos modernos; scripts con `defer` o `type="module"`; sin librerías enteras por una función.
- Peticiones que se pueden evitar, se evitan (caché del servidor, `debounce` en búsquedas). Listas largas paginadas, nunca todo el contenido de golpe.
- Sin bloquear el hilo principal: trabajo pesado fuera (Web Worker) o por trozos.

## Pruebas

Las pruebas las escribe el Probador funcional (TDD, `tareas.md`); el programador de frontend no las crea ni las toca. Lógica de JS con Vitest o Jest; recorridos de usuario con Playwright si el proyecto lo usa. Antes de dar la tarea por hecha:

1. `python tools/check_frontend.py <archivos o carpetas tocados>` sin errores.
2. `python tools/check_estilo.py <los mismos>` sin errores.
3. El linter, el formateador y las pruebas del proyecto (`npm test`, `npm run lint`) en verde.
4. Lo que no puede comprobar una herramienta (contraste real, foco, 640 px, lector de pantalla) queda en la ficha como «no verificado» para que lo revise una persona.

## Dependencias y publicación

- `npm ci` (instalar lo que fija el archivo de bloqueo) se ejecuta. Añadir o subir una dependencia se justifica antes por escrito, con la versión oficial y la razón (cadena de suministro), y se dice en la entrega.
- Los binarios se ejecutan del proyecto (`npx --no-install …`), nunca descargando de internet un paquete al vuelo.
- Las librerías de CSS y JavaScript (Bootstrap, jQuery o similares) se descargan en una versión concreta, se anotan y se usan desde el proyecto; nunca desde un CDN ni otra dirección de internet: [interfaz-librerias.md](interfaz-librerias.md).
- `package-lock.json` en el repositorio; `npm audit` lo revisa una persona antes de liberar, y los avisos altos o críticos se corrigen o se justifican.
- Los mapas de código (`*.map`) no se publican; el código de producción va minificado y sin comentarios de desarrollo.
