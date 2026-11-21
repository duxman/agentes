# Instalar y trabajar con los agentes en Visual Studio Code

> **Anexo.** Copia del documento creado en el chat «Instrucciones para orquestador y agentes» (estado a 2026-11-13; original: https://claude.ai/artifact/Bufyu3d5yDtHJk5fKXtzco). Es **anterior al arnés** y no es la referencia de este paquete: para instalar, usa `INSTALACION-MANUAL.md`. Las diferencias están en `DIFERENCIAS.md`. El script `configurar-vscode.ps1`/`.sh` que menciona no se incluye: se creó en aquel chat y no está en este paquete.

2026-11-13 · Duxman

## Qué necesitas

El entorno son tres capas: Visual Studio Code, las extensiones que ejecutan a los agentes y las herramientas de cada lenguaje, que son las que usan las puertas.

| Pieza | Para qué | Requisito |
|---|---|---|
| Visual Studio Code | Editor | Versión 1.94.0 o posterior |
| Git | Control de cambios; el arnés lo usa para vigilar los tests | Cualquier versión reciente |
| Extensión Claude Code (`anthropic.claude-code`) | Ejecuta al Orquestador y a los subagentes de `.claude/agents/` | Suscripción de pago de Claude (Pro, Max, Team o Enterprise) o cuenta de Claude Console |
| Extensión GitHub Copilot Chat (`GitHub.copilot-chat`) | Ejecuta los agentes de `.github/agents/` | Suscripción de GitHub Copilot |

Las herramientas de lenguaje solo hacen falta para los lenguajes que uses:

| Lenguaje | Extensión de VS Code | Herramientas en el sistema |
|---|---|---|
| Java | `vscjava.vscode-java-pack` | JDK y Maven |
| Arduino | `platformio.platformio-ide` | PlatformIO (`pio`) |
| Python | `ms-python.python` y `charliermarsh.ruff` | Python, `mypy`, `ruff` y `pytest` |
| C# | `ms-dotnettools.csdevkit` | SDK de .NET |

La extensión de Claude Code trae su propia copia del programa para el panel de chat. Para escribir `claude` en el terminal integrado hace falta además la instalación independiente, que es opcional para este flujo.

## Instalación rápida con el script

El script deja un repositorio listo en un solo paso: instala las extensiones, copia el kit de agentes y crea la carpeta `doc/` con el perfil del repositorio. Hay dos versiones que hacen lo mismo: `configurar-vscode.ps1` para Windows y `configurar-vscode.sh` para macOS y Linux.

En Windows, desde PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File .\configurar-vscode.ps1 -Repo C:\proyectos\mi-app -Kit .\duxman-agentes-reestructurado.zip -Lenguajes java,arduino
```

En macOS o Linux:

```bash
chmod +x configurar-vscode.sh
./configurar-vscode.sh -r ~/proyectos/mi-app -k duxman-agentes-reestructurado.zip -l java,arduino
```

| Paso | Qué hace | Qué no hace |
|---|---|---|
| 1. Programas | Comprueba VS Code, Git y las herramientas de cada lenguaje | No instala compiladores ni SDK: lista los que faltan |
| 2. Extensiones | Instala Claude Code, Copilot Chat y las de cada lenguaje | No inicia sesión en ninguna cuenta |
| 3. Kit de agentes | Copia el kit a `.github/agents/`, `.github/instructions/`, `CLAUDE.md` y `.claude/` | No sobrescribe sin copia: lo anterior queda en `.respaldo-agentes-FECHA/` |
| 4. Perfil | Crea `doc/`, `doc/usuario/`, `doc/perfil.json` y `.vscode/extensions.json` | No toca esos archivos si ya existen |

Los lenguajes admitidos son `java`, `arduino`, `python` y `csharp`. Sin el parámetro del kit, el paso 3 se omite y el resto se ejecuta igual.

Los dos scripts están probados con un VS Code simulado y un kit de prueba; el de Windows, sobre PowerShell 7 en Linux, no en un Windows real. Tras la primera ejecución, revisa las rutas y comandos de `doc/perfil.json`: son los habituales de cada lenguaje, no los de tu proyecto concreto.

## Instalación manual

Son los mismos cuatro pasos del script, hechos a mano.

1. **Extensiones.** Abre la vista de extensiones con `Ctrl+Mayús+X` (`Cmd+Mayús+X` en Mac), busca «Claude Code» y «GitHub Copilot Chat» e instálalas. Añade las de tus lenguajes según la tabla de requisitos.
2. **Kit de agentes.** Descomprime el zip del kit y copia su contenido a la raíz del repositorio:
    - `copilot/agents/` a `.github/agents/`
    - `copilot/instructions/` a `.github/instructions/`
    - `claude-code/CLAUDE.md` a `CLAUDE.md`
    - `claude-code/.claude/` a `.claude/`
3. **Carpetas de documentación.** Crea `doc/` y `doc/usuario/`. Ahí escriben los agentes el análisis, el diseño, las tareas, los resultados de las pruebas y el manual.
4. **Perfil del repositorio.** Crea `doc/perfil.json` con un módulo por lenguaje, ajustando rutas y comandos a tu proyecto:

```json
{
  "version": 1,
  "modulos": [
    {
      "nombre": "java",
      "fuentes": "src/main/java",
      "tests": "src/test/java",
      "compilar": "mvn -q compile",
      "estilo": "mvn -q checkstyle:check",
      "probar": "mvn -q test"
    }
  ]
}
```

El perfil es lo que leerán las reglas del arnés cuando estén construidas; hasta entonces sirve de referencia a los agentes sobre qué comando ejecutar en cada puerta.

## Trabajar día a día

Tú hablas solo con el Orquestador, que es la conversación principal de Claude Code; él reparte el trabajo entre los subagentes y te trae las decisiones. Las fases que recorre cada cambio están en «Fases de desarrollo con agentes» (`fases-de-desarrollo.md`).

1. **Abre la carpeta del repositorio** en VS Code y confía en ella: la extensión no funciona en modo restringido.
2. **Abre el panel de Claude Code.** Pulsa el icono de la chispa arriba a la derecha del editor (solo aparece con un archivo abierto) o «Claude Code» en la barra de estado. La primera vez, inicia sesión.
3. **Empieza en modo Manual.** El indicador de modo está al pie del cuadro de texto. En Manual, cada edición se muestra como comparación y tú la aceptas o la rechazas.
4. **Escribe la petición en lenguaje normal.** El Orquestador la clasifica como trivial, normal o relevante y encarga el trabajo al subagente que toca.
5. **Autoriza el plan.** En un cambio relevante recibes el plan con el acta del Cuestionador antes de que se escriba código. Sin tu visto bueno no se implementa.
6. **Sigue a los subagentes.** Al pie del cuadro de texto aparece un contador de agentes; al pulsarlo se abre el mapa con el estado de cada uno, su encargo y sus llamadas a herramientas.
7. **Cierra el cambio.** Revisa el veredicto final, los resultados de las pruebas en `doc/` y el manual en `doc/usuario/`, y confirma el cambio con Git.

Un ejemplo de petición: «Añade exportación a CSV al listado de pedidos. Es un cambio relevante: quiero ver el plan y el acta antes de implementar».

Con GitHub Copilot el recorrido es el mismo, pero el relevo entre agentes lo haces tú: eliges el agente en el desplegable de agentes del chat y pasas la entrega de uno al siguiente. Tus agentes de Copilot están configurados para no invocarse solos.

Hoy las puertas se cumplen porque los agentes siguen sus instrucciones. La comprobación automática (rutas por rol, tests intocables, tamaño del cambio, tres intentos) queda pendiente de construir.

## Comprobar que funciona

Cuatro comprobaciones bastan para saber que el entorno está bien montado.

- [ ] En el panel de Claude Code, pregunta «¿Qué subagentes tienes disponibles?»: deben aparecer los programadores y el Cuestionador técnico.
- [ ] En el chat de Copilot, ejecuta «Chat: Open Customizations» desde la paleta de comandos y abre la pestaña de agentes: los de `.github/agents/` deben figurar sin errores.
- [ ] Lanza a mano en el terminal los comandos de compilar y probar de `doc/perfil.json`: deben ejecutarse, aunque los tests fallen.
- [ ] Pide un cambio trivial, por ejemplo corregir un comentario, y comprueba que el Orquestador lo delega en un programador en vez de hacerlo él.

| Problema | Solución |
|---|---|
| El script dice que no encuentra `code` | En VS Code, ejecuta «Shell Command: Install 'code' command in PATH» desde la paleta de comandos y abre un terminal nuevo |
| Windows no deja ejecutar el script | Lánzalo con `powershell -ExecutionPolicy Bypass -File .\configurar-vscode.ps1` |
| No aparece el icono de la chispa | Abre un archivo, comprueba que la carpeta es de confianza y ejecuta «Developer: Reload Window» |
| Claude Code no ve los subagentes | Cierra la conversación y abre una nueva: se cargan al iniciar la sesión |
| Copilot no lista un agente | Revisa que el archivo termina en `.agent.md` y que su cabecera no tiene errores |
| `claude` no existe en el terminal | Es normal: la extensión no lo añade. Solo hace falta la instalación independiente si quieres usar el terminal |

## Fuentes

- [Usar Claude Code en VS Code](https://code.claude.com/docs/en/vs-code): requisitos, instalación de la extensión, modos de permiso y mapa de agentes.
- [Custom agents in VS Code](https://code.visualstudio.com/docs/agent-customization/custom-agents): ubicación de los agentes de Copilot y cómo verificarlos.

Los identificadores de las extensiones de lenguaje y la estructura del kit no proceden de estas páginas: los primeros son los habituales del catálogo de VS Code y la segunda es la que se definió al reestructurar los agentes.
