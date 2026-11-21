# Uso desde el móvil y en la nube (Claude Code en la web y en la app de Android)

Paquete 1.8.2 · 2026-11-14

Claude Code en el móvil no ejecuta nada en el teléfono. Abre una **sesión en la nube** (un Linux aislado) sobre un repositorio de GitHub. Esta guía explica cómo preparar el repositorio para que el equipo de agentes y su arnés funcionen allí. Las pantallas de la app pueden cambiar: ante una diferencia, manda la app.

## 1. Qué cambia respecto a Windows

| Tema | Windows (cmd) | Sesión en la nube |
|---|---|---|
| Orden de Python | `py -3` (el instalador cambia los hooks) | `python3`, tal como viene en el paquete |
| Instalación | `instalar_agentes.py ... --python "py -3"` | Sin `--python`: se dejan los hooks con `python3` |
| Repositorio | Carpeta local | Repositorio de GitHub, clonado en cada sesión |
| Persistencia | Tu disco | Solo lo que se envía al repositorio. El resto se pierde al acabar la sesión |
| Red | Libre | Limitada. El arnés ya bloquea `curl`, `wget` y `git push` al agente |

## 2. Preparar el repositorio (una vez, desde el PC)

1. Instala el paquete en un clon **sin** `--python`:
   ```
   py -3 "%PKG%\tools\instalar_agentes.py" "%REPO%" --claude
   ```
   Así `.claude\settings.json` y `CLAUDE.md` mantienen `python3`.
2. Si el repositorio ya tiene los hooks cambiados a `py -3`, vuelve a `python3` en una **rama aparte** (por ejemplo `nube`). No mezcles las dos formas en la misma rama: en Linux, `py -3` no existe y el guardián bloquearía todo.
3. Haz commit y `git push` tú, a mano. El agente no puede hacer `git push`.
4. En Claude, conecta GitHub (Configuración, Conectores) y da acceso a ese repositorio.

## 3. Primera sesión

1. En la app, abre Claude Code y elige el repositorio y la rama `nube`.
2. Pide: «Ejecuta `python3 tools/test_guardia.py` y `python3 tools/revisar_paquete.py` y dime el resultado».
3. Si el guardián da error al arrancar, no sigas: el arnés falla cerrado a propósito. Mira la causa (casi siempre Python o la ruta del hook).
4. Si todo pasa, trabaja como siempre: describe la necesidad y el Orquestador arranca el flujo de fases.

## 4. Qué sale de la sesión

- Lo que no esté en un commit o rama de la sesión se pierde al cerrarla.
- Revisa los cambios desde el PC antes de fusionar con `main`. El móvil sirve para pedir y revisar, no para aprobar cambios grandes.
- Las órdenes que quieras autorizar «para siempre» se editan en `.agentes/autorizados.json` desde el PC, nunca desde la sesión.

## 5. Límites

- Los agentes de VS Code con Copilot (`.github/agents/`) no se usan en el móvil.
- Oracle (SQLcl, APEX, ORDS) y Arduino/ESP32 necesitan herramientas y hardware que la nube no tiene. Desde el móvil limítate al análisis, el diseño, la documentación y las tareas Java o Python.
- Los skills de `claude/*.skill` se suben desde claude.ai. Sirven para conversar con los roles, pero no incluyen el arnés.
