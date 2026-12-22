---
paths:
  - "angular.json"
  - "**/*.component.ts"
  - "**/*.component.html"
  - "**/*.service.ts"
  - "**/app.config.ts"
---

# Frontend: Angular

Solo si la arquitectura (o el `package.json`) dice Angular ([frontend-marco.md](frontend-marco.md)). Mandan, por este orden: las reglas del equipo, el catálogo de componentes de la empresa y la skill de Angular.

## Skill recomendada

**`angular-developer`**, del equipo de Angular (repositorio `angular/skills`, la lista oficial está en angular.dev/ai/agent-skills; consultada el 2026-12-19). Cubre componentes, servicios, HTTP, reactividad con signals, formularios, inyección de dependencias, rutas, SSR, accesibilidad, animaciones, estilos, pruebas y la CLI, y carga sus guías por partes según la tarea. Para empezar un proyecto, la misma fuente ofrece `angular-new-app`.

**El paquete lleva una copia** (`skills/externas/angular/`, con su origen y commit en `ORIGEN.md`) y `instalar.py --frontend` la instala en `.claude/skills/`; VS Code con GitHub Copilot también las lee de ahí. Se actualiza con `python actualizar_skills.py --solo angular` leyendo el cambio antes de aceptarlo (`skills/externas/ACTUALIZAR.md`). Vía sin el paquete, a cargo del usuario:


```
npx skills add https://github.com/angular/skills
```

También existe la forma `npx -y skills add angular/skills --skill angular-developer --agent claude-code`, que la deja en `.claude/skills/` del proyecto. No se ha ejecutado desde este paquete: se prueba en una sesión real y se anota el commit instalado ([frontend-marco.md](frontend-marco.md), punto 3).

## Cómo se trabaja

1. **Primero la versión.** Se lee la de Angular del proyecto (`package.json`, `angular.json`) y se escribe para esa versión: las prácticas cambian entre versiones, y el programador no usa APIs que su versión no tiene. La versión nueva o la subida la propone el `arquitecto` con fuente y fecha.
2. **Lo que pide el catálogo** (`doc/interfaz/componentes.md`) se usa antes que un componente propio: se importa tal cual, sin reescribirle estilos ni copiarlo.
3. **Una pantalla `PT-n`, una ruta** cargada bajo demanda cuando la aplicación tenga varias. La lógica y los datos viven en servicios que llaman a la API; el componente solo pinta y recoge.
4. **Estilo moderno de la versión:** componentes independientes, reactividad con signals donde la versión lo ofrezca, plantillas con el control de flujo de la versión y TypeScript en modo estricto. Lo que diga la skill para la versión del proyecto manda sobre esta línea.
5. **Seguridad ([frontend-seguridad.md](frontend-seguridad.md)):** nunca `bypassSecurityTrust*`; nunca `[innerHTML]` con datos de fuera salvo saneados (y la excepción pasa por el Cuestionador); tokens no en `localStorage`.
6. **Formularios:** cada mensaje de error es el exacto del documento de interfaz; los campos se etiquetan y se pueden usar con teclado (`frontend.md`).
7. **Compilación y servicio:** el resultado de `ng build` se sirve desde el propio proyecto; ninguna librería se carga de un CDN ([interfaz-librerias.md](interfaz-librerias.md)).
8. **Pruebas** con el ejecutor del proyecto y las arneses de componentes que su versión traiga; el `probador` las escribe en TDD.

## Antes de dar la tarea por hecha

Además de lo que ya pide `programador-frontend.md`: `ng build` sin errores ni avisos nuevos, el linter y las pruebas del proyecto. Lo que no se pueda ejecutar (sin Node en el equipo, por ejemplo) se dice como «no verificado».
