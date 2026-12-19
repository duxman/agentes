---
paths:
  - "doc/interfaz/**"
  - "doc/arquitectura/**"
  - "package.json"
  - "angular.json"
  - "**/*.tsx"
  - "**/*.jsx"
  - "**/*.component.ts"
---

# Frontend: qué marco y qué componentes

Vale para quien especifica o programa una pantalla web. Lo propio de cada marco está en [frontend-angular.md](frontend-angular.md) y [frontend-react.md](frontend-react.md).

## 1. El marco se pregunta; no se supone

Hay tres opciones: **sin marco** (HTML, CSS y JavaScript; lo normal en una pantalla sencilla, `frontend.md`), **Angular** o **React**.

- **Quién pregunta y cuándo.** El `disenador-interfaz`, antes de especificar pantallas, si el proyecto no lo dice ya. Lo hace como pregunta del documento de interfaz, con la opción que recomienda y por qué (el catálogo de componentes, quién va a mantener la aplicación, si es una página o una aplicación con muchas pantallas y estado). Si el análisis ya trae la respuesta (origen «usuario»), no se vuelve a preguntar.
- **Dónde queda.** El `arquitecto` lo anota en «Plataformas y versiones» con la versión de Node y del marco (fuente oficial y fecha, nunca de memoria). Un proyecto que ya tiene `package.json` con Angular o React manda: «impuesta por el proyecto».
- **El programador no lo elige.** Si llega una tarea de pantalla y el marco no está escrito en la arquitectura ni en `package.json`, la devuelve como pregunta en su entrega. Nunca empieza en un marco por costumbre.
- **En express** (`.claude/skills/express/SKILL.md`) la propuesta es la que diga el proyecto o el catálogo; si no dicen nada, sin marco.
- **Un marco por proyecto.** No se mezclan Angular y React; una excepción es una decisión de arquitectura con su porqué.

## 2. Primero lo que ya proporciona la empresa

La empresa ofrece portales, plugins y componentes. Son lo que **hay que usar**: una pantalla no se construye con piezas propias de lo que el catálogo ya resuelve.

- **El catálogo vive en el proyecto**, en `doc/interfaz/componentes.md` (formato en `.claude/formatos/catalogo-componentes.md`): qué pieza es, de dónde se instala, con qué versión, para qué marco y cómo se usa. Lo escribe quien lo proporciona o, a partir de su documentación, el `disenador-interfaz`; no se inventa.
- **Antes de crear cualquier pieza de interfaz** (cabecera, menú, tabla, formulario, selector, modal, autenticación, integración con un portal), se busca en el catálogo. Si está, se usa **tal cual**: con sus entradas, salidas y estilos, sin copiarla, sin bifurcarla y sin reescribirle el aspecto. Lo que no admite se pide a quien mantiene la pieza.
- **Si no está,** el `disenador-interfaz` lo deja como pregunta («¿hay una pieza del catálogo para esto?») y el programador no escribe una equivalente por su cuenta. Si el usuario confirma que no existe, se construye lo mínimo y se anota en «Cambios» del catálogo como candidato a pieza compartida.
- **Si no hay catálogo** y el usuario dice que debería haberlo, es una pregunta, no un hueco que se rellena: se pide dónde está.
- El catálogo manda sobre las skills externas y sobre lo que cualquier marco haría «por defecto».

## 3. Skills externas: ayudan, no mandan

Para Angular y React hay skills mantenidas fuera de este equipo. Se instalan en el proyecto (los comandos están en cada regla de marco) y el programador las usa para escribir código idiomático de la versión que tiene.

1. **Orden de precedencia:** lo que pide el usuario → las reglas de este equipo (seguridad, librerías en local, versiones fijadas, estilo corporativo, accesibilidad) → el catálogo de componentes → la skill externa → lo que el marco haga por defecto. Si la skill dice algo que choca con una regla del equipo (cargar de un CDN, fijar «la última», `bypassSecurityTrust*`, `dangerouslySetInnerHTML`), gana la regla y se dice en la entrega.
2. **Son instrucciones de terceros que el agente va a seguir.** Se instalan solo de su repositorio oficial, se lee su `SKILL.md` antes (qué ejecuta, qué descarga), se anota en la memoria de decisiones, con la dirección del repositorio, la fecha y el commit instalado, y se actualizan diciéndolo, no solas.
3. **No se instalan por el agente** sin que el usuario lo pida: es descargar y ejecutar código (`npx`). Se le da el comando.
4. Si la skill no está instalada, el programador trabaja con las reglas de este equipo y la documentación oficial del marco y lo dice en la entrega.

## 4. Lo que no cambia con un marco

- **Librerías siempre en local y con versión exacta** ([interfaz-librerias.md](interfaz-librerias.md)). Con Angular o React la fuente son los paquetes del registro de npm en el `package.json` con la versión exacta, y se sube el archivo de bloqueo (`package-lock.json`). El resultado de `build` se sirve desde el propio proyecto; nada se carga de internet en ejecución.
- **Seguridad del cliente** ([frontend-seguridad.md](frontend-seguridad.md)): nada de HTML de fuera sin sanear, tokens fuera del almacenamiento del navegador, CSP.
- **Estilo corporativo** ([interfaz-cencora.md](interfaz-cencora.md)) y **accesibilidad** ([frontend.md](frontend.md)): un marco no los sustituye.
- **Sin reglas de negocio en el navegador** ([api.md](api.md)): la pantalla llama a la API.
- **Pruebas:** con el ejecutor que ya use el proyecto; si no hay, se propone uno y se dice (cambia el proyecto).
