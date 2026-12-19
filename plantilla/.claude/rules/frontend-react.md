---
paths:
  - "**/*.tsx"
  - "**/*.jsx"
  - "vite.config.*"
  - "next.config.*"
---

# Frontend: React

Solo si la arquitectura (o el `package.json`) dice React ([frontend-marco.md](frontend-marco.md)). Mandan, por este orden: las reglas del equipo, el catálogo de componentes de la empresa y las skills de React.

## Skills recomendadas

No hay una skill de React mantenida por el propio equipo de React; la más usada y de una fuente de peso es la de Vercel, **`vercel-labs/agent-skills`** (licencia MIT, consultada el 2026-12-19):

| Skill | Para qué |
|---|---|
| **`react-best-practices`** | Reglas de rendimiento de React ordenadas por impacto: cascadas de peticiones, tamaño del paquete, re-renderizados, patrones avanzados. Escrita para React y Next.js: **lo que es solo de Next.js (servidor, caché) se ignora si el proyecto no usa Next.js**. |
| **`composition-patterns`** | Cómo diseñar la API de los componentes para que escalen: componentes compuestos, no acumular `props` booleanas. |
| **`web-design-guidelines`** | Revisión de la interfaz contra más de cien reglas de accesibilidad, rendimiento y usabilidad. Útil para el `revisor`; la accesibilidad de este equipo (`frontend.md`) manda si difieren. |

**El paquete lleva una copia** (`skills/externas/react/`, con su origen y commit en `ORIGEN.md`) y `instalar.py --frontend` la instala en `.claude/skills/`; VS Code con GitHub Copilot también las lee de ahí. Se actualiza con `python actualizar_skills.py --solo react` leyendo el cambio antes de aceptarlo (`skills/externas/ACTUALIZAR.md`). Vía sin el paquete, a cargo del usuario:


```
npx skills add vercel-labs/agent-skills
```

o, una a una y para Claude Code: `npx -y skills add vercel-labs/agent-skills --skill react-best-practices --agent claude-code`. No se ha ejecutado desde este paquete: se prueba en una sesión real y se anota el commit instalado ([frontend-marco.md](frontend-marco.md), punto 3). La skill `vercel-optimize` y las de despliegue en Vercel **no** se instalan: son para una plataforma que este equipo no usa.

## Cómo se trabaja

1. **Primero la versión** de React, del empaquetador (Vite, Next u otro) y de TypeScript del proyecto; se escribe para ellas y no se usan APIs que no tengan. Una versión nueva o una subida la propone el `arquitecto` con fuente y fecha.
2. **Lo que pide el catálogo** (`doc/interfaz/componentes.md`) se usa antes que un componente propio, sin copiarlo ni reescribirle el estilo.
3. **Componentes de función y Hooks**, TypeScript en modo estricto, estado lo más cerca posible de donde se usa, y datos del servidor por la capa de acceso a la API del proyecto (no `fetch` suelto por los componentes).
4. **Seguridad ([frontend-seguridad.md](frontend-seguridad.md)):** nunca `dangerouslySetInnerHTML` con datos de fuera salvo saneados (excepción por el Cuestionador); enlaces con destino validado; tokens no en `localStorage`.
5. **Componentes de servidor (RSC) y Next.js** solo si la arquitectura los decidió.
6. **Accesibilidad:** elementos semánticos antes que `div` con `onClick`; etiquetas en todo campo; foco visible y gestionado en modales ([frontend.md](frontend.md)).
7. **Compilación y servicio:** el resultado de `build` se sirve desde el propio proyecto; ninguna librería se carga de un CDN ([interfaz-librerias.md](interfaz-librerias.md)).
8. **Pruebas** con el ejecutor del proyecto; el `probador` las escribe en TDD.

## Antes de dar la tarea por hecha

Además de lo que ya pide `programador-frontend.md`: `build` sin errores, comprobación de tipos (`tsc --noEmit` o el equivalente del proyecto), linter y pruebas. Lo que no se pueda ejecutar se dice como «no verificado».
