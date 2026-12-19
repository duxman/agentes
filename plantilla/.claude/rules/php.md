---
paths:
  - "**/*.php"
  - "**/*.phtml"
  - "**/composer.json"
  - "**/composer.lock"
  - "**/phpunit.xml"
  - "**/phpunit.xml.dist"
  - "**/.htaccess"
---

# PHP (pila LAMP) en este repositorio

Estas reglas aplican al crear o modificar PHP en una pila **LAMP** (Linux, Apache, MySQL o MariaDB, PHP). No se relajan por prisa ni por un pedido amplio. El proceso de trabajo (escala del cambio, alcance, aviso antes de eliminar, fases atómicas, prácticas declaradas, firma y bloque de cierre) está en [proceso-comun.md](proceso-comun.md). Aquí solo va lo propio de PHP; la seguridad está en [php-seguridad.md](php-seguridad.md) y la base de datos en [php-mysql.md](php-mysql.md).

## Premisas

- **Manda el proyecto.** Antes de escribir se lee la versión de PHP que declara (`require.php` de `composer.json`, `.php-version`, la imagen o el servidor), su `composer.json`, sus herramientas y el estilo del código que ya hay. Para un proyecto antiguo se escribe para su PHP: **nada que esa versión no tenga**. Si el servidor tiene una versión y el `composer.json` otra, es una pregunta.
- **Versión.** La propone el `arquitecto` en «Plataformas y versiones», con fuente oficial y fecha (php.net dice qué ramas tienen soporte), nunca de memoria. No se escribe código nuevo para una versión sin soporte; migrar un proyecto es un cambio de riesgo.
- **Tipos y estrictos.** En código nuevo, `declare(strict_types=1);` en la primera línea, tipos en parámetros, retornos y propiedades, y `?` o uniones solo cuando el valor puede faltar de verdad. En un archivo heredado no se añade `strict_types` de paso: cambia cómo se convierten los valores (cambio de riesgo).
- **Estructura.** Solo la carpeta pública (`public/`, `htdocs/`) la sirve Apache; el código, la configuración, los registros y los archivos subidos privados viven **fuera** de ella. Un punto de entrada (`public/index.php`), clases con carga automática de Composer (PSR-4), una responsabilidad por clase. No hay `include` de rutas armadas con datos de fuera.
- **Sin lógica en las plantillas.** Una vista imprime lo que se le da, con escape (`php-seguridad.md`); consultas y reglas de negocio no viven en ella.
- **Errores.** Excepciones, no valores mágicos. En producción `display_errors` apagado y `log_errors` encendido, con el registro fuera de la carpeta pública; el usuario ve un mensaje genérico y el detalle va al registro (`observabilidad.md`). Un `catch` vacío o un `@` delante de una llamada no pasan: ocultan el fallo.
- **Configuración y secretos.** Fuera del código y del repositorio: variables de entorno o un archivo de configuración fuera de la carpeta pública y fuera del control de versiones, con un ejemplo sin valores (`config.example.php`). Nunca contraseñas en el código.
- **Documentación en código.** [documentacion-codigo.md](../formatos/documentacion-codigo.md) con PHPDoc (`/** … */` con `@param`, `@return` y `@throws`) en toda clase y método público salvo los triviales, y comentarios que dicen qué hace cada bloque y para qué sirve. `check_documentacion_codigo.py` **no** lee PHP: lo revisa el `revisor`.
- **Documentación del proyecto.** Con cada desarrollo, `CHANGELOG`, `README` y la memoria de decisiones, en la medida que fija la escala del cambio.
- **Dependencias.** Todas en `composer.json` con versión acotada, y `composer.lock` en el repositorio. Antes de añadir un paquete se pregunta si PHP o veinte líneas propias bastan (`criterios-ingenieria`, criterio 15); su versión se consulta en Packagist con fecha, nunca de memoria. En producción, `composer install --no-dev` desde el `composer.lock`, nunca `update`. Añadir o subir una dependencia se dice en la entrega.
- **Cambios de riesgo.** A efectos del punto 4 del proceso común: cambiar la firma de un método público, un formato de entrada o salida o de una URL, el esquema de la base de datos (`php-mysql.md`), un paquete de Composer, la versión de PHP o `strict_types` en un archivo existente.
- **No se moderniza de paso.** Código heredado que funciona no se reescribe a PHP moderno por iniciativa propia (`proceso-comun.md`, punto 1).

## Servidor Apache y entorno

- Lo que el proyecto ya configure (`.htaccess`, un `VirtualHost`, `php.ini`) manda. Un cambio en ellos es de riesgo y se dice: afecta a todas las rutas.
- `DocumentRoot` apunta a la carpeta pública; los directorios con datos no se listan (`Options -Indexes`) y los archivos que no son públicos (`.env`, `.git`, copias `.bak`, `composer.*`) no se sirven. Las reglas de reescritura mandan todo a `index.php`.
- Lo que cambia entre desarrollo y producción (errores visibles, credenciales, HTTPS) vive en la configuración, no en `if` repartidos por el código.
- El **despliegue a producción lo hace el usuario**; el programador deja listo qué copiar y qué migraciones aplicar, y lo dice en la entrega.

## Herramientas

Se usan las que el proyecto ya tenga. Si no hay ninguna, se proponen y se dice (cambia el proyecto):

| Para | Herramienta |
|---|---|
| Sintaxis | `php -l archivo` |
| Análisis estático | PHPStan o Psalm, con el nivel que fije el proyecto |
| Estilo | PHP_CodeSniffer o PHP CS Fixer, con la configuración del proyecto (PSR-12 si no hay otra) |
| Pruebas | PHPUnit (`vendor/bin/phpunit`) |
| Dependencias | Composer; `composer audit` mira avisos de seguridad de lo que usa el proyecto |

## Pruebas

Las escribe el `probador` en TDD (`tools/tdd.py`); el programador las hace pasar sin tocarlas. Se prueba el comportamiento. Lo que toca la base de datos se prueba contra una base de **pruebas** propia (nunca la de desarrollo con datos reales, jamás la de producción), con su esquema creado y vaciado en cada ejecución; lo que llama a otros sistemas se aísla. Lo que no se automatiza se propone aparte con escenario y criterio.

## Frameworks

Si el proyecto usa Laravel, Symfony u otro, se sigue **su** estructura y su documentación oficial, y estas reglas solo añaden lo que él no cubra. No se introduce un framework en un proyecto que no lo tiene sin decirlo (decisión de arquitectura).

## Skills externas: ayudan, no mandan

No hay una skill oficial de PHP (ni de la PHP Foundation ni de php.net) que se haya podido encontrar. El paquete lleva `php-best-practices` (de `asyrafhussin/agent-skills`, MIT; comprueba la versión de PHP del proyecto antes de sugerir nada) y, para la base de datos, `mysql` (de `planetscale/database-skills`, MIT; de PlanetScale, no de Oracle). Se instalan con `--php` en `.claude/skills/`; VS Code con GitHub Copilot también las lee de ahí. Ver `php-mysql.md`.

**Precedencia:** lo que pide el usuario → las reglas de este equipo → `composer.json` y el PHP del proyecto → la skill externa. Si la skill propone algo que el PHP del proyecto no tiene o que choca con una regla, gana la regla y se dice. Son instrucciones de un tercero: se leyeron al incorporarlas y se actualizan con `actualizar_skills.py` leyendo el cambio antes de aceptarlo.

## Prácticas declaradas (registro)

| Fecha | Práctica declarada | Dónde vive la regla |
|---|---|---|
| 2026-12-19 | Se añade PHP con MySQL o MariaDB (pila LAMP) como tecnología del equipo, con las prácticas generales (documentar siempre, avisar antes de eliminar, fases atómicas, versiones fijadas, pruebas en TDD) y la revisión de vulnerabilidades del `revisor`. **Pendiente de que el usuario las revise.** | Este archivo, [php-seguridad.md](php-seguridad.md) y [php-mysql.md](php-mysql.md) |

## Fuentes de referencia

Se consultan solo si hace falta, citando la fuente; no sustituyen a estas instrucciones.

- Lenguaje: el manual de PHP (php.net/manual) de la versión que usa el proyecto; versiones con soporte en php.net.
- Estilo: PSR-12 y PSR-4 (php-fig.org).
- Dependencias y avisos: Packagist y `composer audit`.
- Servidor: la documentación de Apache HTTP Server de la versión instalada.
