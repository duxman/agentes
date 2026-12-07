---
paths:
  - "**/lwc/**"
  - "**/aura/**"
---

# Salesforce: Lightning Web Components

Lo nuevo se hace en LWC. Aura solo se toca para mantener lo que ya existe; no se crean componentes Aura nuevos salvo que la arquitectura lo pida y diga por qué.

## Primero, lo que ya da la plataforma

- **Siempre un componente base `lightning-*`** antes que HTML propio: `lightning-input` y no `<input>`, `lightning-button` y no `<button>`, `lightning-datatable` y no una tabla hecha a mano, `lightning-record-form` o `lightning-record-edit-form` antes que un formulario propio. Traen accesibilidad, validación, etiquetas traducidas y permisos de campo.
- **Lightning Data Service antes que Apex** para leer y escribir un registro (`lightning/uiRecordApi`, los formularios de registro): respeta permisos y comparte caché con el resto de la página. Apex solo cuando hace falta lógica, varios objetos a la vez o un volumen que LDS no cubre.
- Si ningún componente base sirve, se dice cuál se miró y por qué no vale, y el propio se construye con los patrones de SLDS.

## Estilo

- **Dentro de Lightning Experience manda SLDS**: clases `slds-*` y, para ajustar, los *styling hooks* (variables CSS `--slds-…`) con su valor de reserva. No se sobrescriben las clases internas de los componentes base ni se usan colores, medidas o tipografías fijas.
- El estilo corporativo ([interfaz-cencora.md](interfaz-cencora.md)) aplica solo donde `doc/interfaz/` lo pida (un portal o sitio con marca propia), y entonces a través de los *styling hooks* y del tema del sitio, no copiando su CSS dentro de cada componente.
- El CSS de un componente vive en su archivo `.css` y solo le afecta a él. Nada de estilos en línea.

## Plantillas

- Mostrar u ocultar con `lwc:if`, `lwc:elseif` y `lwc:else`. Las directivas `if:true` e `if:false` están en desuso (lwc.dev, consultada el 2026-12-07): no se escriben en código nuevo y se sustituyen al tocar una plantilla que las tenga.
- La plantilla no calcula: las expresiones son propiedades o *getters* de la clase.
- Listas con `for:each` y una `key` estable y única (el identificador del registro, nunca el índice).
- Para llegar a un elemento de la propia plantilla, `lwc:ref` y `this.refs`. No se manipula el DOM a mano (`innerHTML`, crear o mover nodos): se cambia el dato y la plantilla se repinta.

## JavaScript

- Datos del servidor por `@wire` cuando se leen (con Apex `@AuraEnabled(cacheable=true)`), y llamada imperativa cuando se escribe o hay que decidir el momento. Tras escribir se refresca lo leído (`refreshApex` o la notificación de cambio de registro de LDS).
- **Todo acceso al servidor trata sus tres estados**: cargando (`lightning-spinner`), error (mensaje al usuario, sin trazas) y dato. Un `@wire` sin rama de error no está terminado.
- Los campos y objetos se importan del esquema (`@salesforce/schema/…`), no se escriben como texto: así la plataforma avisa si alguien los renombra o borra. Los textos, de etiquetas personalizadas (`@salesforce/label/…`).
- La validación de formularios usa la de los componentes base (`reportValidity()`, `checkValidity()`), no una propia en paralelo.
- Avisos al usuario con `ShowToastEvent`; navegación con `NavigationMixin`. Ni `alert()` ni `window.location`.
- **Comunicación:** de padre a hijo, propiedades `@api`; de hijo a padre, `CustomEvent` con nombre en minúsculas y sin datos mutables compartidos; entre componentes sin parentesco, Lightning Message Service. Un hijo no modifica lo que recibe por `@api`.
- Lo que se abre se cierra: suscripciones y temporizadores creados en `connectedCallback` se liberan en `disconnectedCallback`.
- Nada de `eval`, ni HTML construido con datos del usuario, ni librerías externas cargadas desde internet: las de terceros van como recurso estático, en una versión concreta y anotada ([interfaz-librerias.md](interfaz-librerias.md)), y se dicen en la entrega ([frontend-seguridad.md](frontend-seguridad.md)).

## Archivos de un componente

`<nombre>/<nombre>.html`, `<nombre>.js`, `<nombre>.js-meta.xml` y, si hace falta, `<nombre>.css` y `__tests__/`. Carpeta y archivos en `camelCase`; en la plantilla de otro componente se escribe en `kebab-case` (`c-mi-componente`).

- El `.js-meta.xml` declara dónde se puede usar (`targets`) y qué propiedades puede configurar un administrador. Solo se exponen los destinos que la tarea pide.
- El `.js` lleva la cabecera de auditoría del equipo ([salesforce.md](salesforce.md)) y JSDoc en la clase y en lo público (`@api`).

## Accesibilidad

Lo que [frontend.md](frontend.md) dice de HTML accesible y de usabilidad aplica entero. Lo que más se olvida en LWC: toda entrada con su `label` (oculta con `variant="label-hidden"` si el diseño no la muestra, nunca ausente); todo icono que actúa, con `alternative-text`; el foco vuelve a un sitio con sentido al cerrar un modal; y nada se comunica solo con el color.
