---
paths:
  - "**/*.pl"
  - "**/*.pm"
  - "**/*.t"
  - "**/*.psgi"
  - "**/cpanfile"
  - "**/cpanfile.snapshot"
  - "**/Makefile.PL"
  - "**/Build.PL"
---

# Perl en este repositorio

Estas reglas aplican al crear o modificar código Perl. No se relajan por prisa ni por un pedido amplio. El proceso de trabajo (escala del cambio, alcance, aviso antes de eliminar, fases atómicas, prácticas declaradas, firma y bloque de cierre) está en [proceso-comun.md](proceso-comun.md). Aquí solo va lo propio de Perl, y la seguridad en [perl-seguridad.md](perl-seguridad.md).

## Premisas

- **Manda el proyecto.** Se lee antes de escribir: la versión mínima de Perl que declara (`use v5.xx` en el código, `cpanfile`, `Makefile.PL` o `Build.PL`), su `cpanfile`, sus herramientas y el estilo del código que ya hay. Si el proyecto es antiguo, se escribe para su Perl mínimo: **nada que esa versión no tenga**, y un módulo nuevo no se usa sin decirlo.
- **Versión.** La propone el `arquitecto` en «Plataformas y versiones», con fuente oficial y fecha (perl.org y `perlpolicy` dicen qué ramas tienen soporte), nunca de memoria. Un proyecto existente manda: no se sube el Perl mínimo sin decirlo. Nunca una versión sin soporte para código nuevo.
- **Siempre `strict` y `warnings`.** En código nuevo y con Perl moderno, `use v5.36;` o superior si el mínimo del proyecto lo permite (activa `strict`, `warnings` y firmas de subrutinas); si no, `use strict; use warnings;` explícitos. Un archivo sin ellos que se toca los gana solo si el cambio no altera su comportamiento; si lo altera, se dice y se pregunta (es código heredado).
- **Lexical y explícito.** `my` en todo; variables globales (`our`) solo con motivo escrito. Manejadores de archivo léxicos y `open` de tres argumentos. Nada de prototipos, `local $_` ni `$&` sin motivo; nada de sintaxis indirecta de objetos (`new Foo(...)` → `Foo->new(...)`).
- **Errores que no se tragan.** Cada `open`, `close`, `system` y llamada que pueda fallar comprueba su resultado, o se usa `autodie`. `eval { … }` comprueba el error después (`$@` es frágil: se usa `Try::Tiny`, o `try/catch` si la versión mínima lo trae estable, y se consulta `perlsyn`). Nada de `eval` de una cadena construida con datos.
- **Subrutinas pequeñas**, con una sola responsabilidad y los argumentos con nombre cuando son más de tres. El contexto (lista o escalar) se decide a propósito: `wantarray` solo si está documentado.
- **Módulos.** Un paquete por archivo, `package` con su `our $VERSION` o la versión del proyecto, `1;` al final si la versión lo pide. POO con lo que el proyecto ya use (`bless` a pelo, `Moo` u otro); no se introduce otro sistema de objetos sin decirlo.
- **Documentación en código.** Estándar de [documentacion-codigo.md](../formatos/documentacion-codigo.md) adaptado a Perl: cabecera en comentarios `#`, y **POD** (`=head1 NAME`, `SYNOPSIS`, `DESCRIPTION`, y `=head2` por función pública) en todo módulo y script. Los comentarios internos dicen qué hace cada bloque y para qué sirve. `check_documentacion_codigo.py` **no** lee Perl: lo revisa el `revisor`.
- **Documentación del proyecto.** Con cada desarrollo, `CHANGELOG`, `README` y la memoria de decisiones, en la medida que fija la escala del cambio.
- **Dependencias de CPAN.** Todas en el `cpanfile`, con versión mínima o exacta; si el proyecto usa `Carton`, se sube `cpanfile.snapshot`. La versión de un módulo se consulta en MetaCPAN en ese momento, con fecha; nunca de memoria. Antes de añadir una, se pregunta si el núcleo de Perl o veinte líneas propias bastan (`criterios-ingenieria`, criterio 15). Añadir o subir una se dice en la entrega.
- **Cambios de riesgo.** A efectos del punto 4 del proceso común: cambiar la firma de una subrutina pública, lo que devuelve en lista o en escalar, un formato de entrada o salida, una consulta, una opción de línea de órdenes, un módulo del `cpanfile` o la versión mínima de Perl.
- **No se moderniza de paso.** El código que funciona no se reescribe a Perl moderno por iniciativa propia (`proceso-comun.md`, punto 1).

## Herramientas

Se usan las que el proyecto ya tenga. Si no hay ninguna, se proponen y se dice (cambia el proyecto):

| Para | Herramienta |
|---|---|
| Comprobar la sintaxis | `perl -wc archivo` |
| Estilo y malas prácticas | `perlcritic` (Perl::Critic) con el nivel que fije el proyecto |
| Formato | `perltidy` con el `.perltidyrc` del proyecto |
| Pruebas | `prove -l t/` ([Test::More](https://perldoc.perl.org/Test::More) del núcleo, o Test2 si el proyecto ya lo usa) |
| Cobertura | `Devel::Cover`, si el proyecto la mide |
| Dependencias | `cpanfile`, y `Carton` o `cpanm` si ya los usa |

## Pruebas

Las escribe el `probador` en TDD (`tools/tdd.py`); el programador las hace pasar sin tocarlas. Un programa por prueba en `t/*.t`, que dice cuál falla con lo esperado y lo obtenido. Se prueba el comportamiento, no los detalles internos; los accesos a base de datos, a archivos y a la red se aíslan para poder probar sin ellos. Lo que no se automatiza se propone aparte con escenario y criterio, nunca se omite en silencio.

## Skills externas: ayudan, no mandan

No hay una skill de Perl oficial (ni de perl.org ni de la Perl Foundation) que se haya podido encontrar. Las más usadas y mantenidas son de `affaan-m/everything-claude-code`, licencia MIT (consultadas el 2026-12-19):

| Skill | Para qué |
|---|---|
| **`perl-patterns`** | Perl moderno (5.36 en adelante): idiomas, Moo, manejo de errores, `perltidy`, `perlcritic`, `cpanfile` y Carton. Úsala solo en la parte que permita el Perl mínimo del proyecto. |
| **`perl-testing`** | Pruebas con Test2::V0 y Test::More, TDD y cobertura con Devel::Cover. |
| **`perl-security`** | Seguridad en Perl. Lo que choque con [perl-seguridad.md](perl-seguridad.md) se resuelve con esta. |

**El paquete lleva una copia** (`skills/externas/perl/`, con su origen y commit en `ORIGEN.md`) y `instalar.py --perl` la instala en `.claude/skills/`; VS Code con GitHub Copilot también las lee de ahí. Se actualiza con `python actualizar_skills.py --solo perl` leyendo el cambio antes de aceptarlo (`skills/externas/ACTUALIZAR.md`). Vía sin el paquete, a cargo del usuario:


```
npx skills add affaan-m/everything-claude-code --skill perl-patterns
```

y lo mismo con `--skill perl-testing` y `--skill perl-security`. Para código anterior a Perl 5.36 hay una alternativa con base 5.30, `perl-development` de `Jamie-BitFlight/claude_skills`; y `sota-perl` de `mimi1vx/ocskillz` empieza por leer el `cpanfile` y el Perl mínimo declarado. No se han ejecutado desde este paquete: se prueban en una sesión real.

**Precedencia:** lo que pide el usuario → las reglas de este equipo → el `cpanfile` y el Perl mínimo del proyecto → la skill externa. Si la skill propone algo que el Perl mínimo no tiene, o que choca con una regla del equipo, gana la regla y se dice. El agente no las instala ni las actualiza.

## Prácticas declaradas (registro)

| Fecha | Práctica declarada | Dónde vive la regla |
|---|---|---|
| 2026-12-19 | Se añade Perl como tecnología del equipo, con las prácticas generales (documentar siempre, avisar antes de eliminar, fases atómicas, versiones fijadas, pruebas en TDD) y la revisión de vulnerabilidades de `revisor`. | Este archivo y [perl-seguridad.md](perl-seguridad.md) |

## Fuentes de referencia

Se consultan solo si hace falta, citando la fuente; no sustituyen a estas instrucciones.

- Lenguaje y núcleo: perldoc.perl.org, de la versión que usa el proyecto (`perlsyn`, `perlfunc`, `perlsec`, `perlpolicy`).
- Módulos: MetaCPAN (metacpan.org), con su versión.
- Estilo: la documentación de Perl::Critic y de Perl::Tidy.
