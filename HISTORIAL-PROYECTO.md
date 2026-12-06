# Equipo de agentes de programación · historial completo y traspaso

**Cierre del proyecto de Claude «Agentes»:** 2026-11-21
**Última versión del paquete:** `1.9.0-home` + parche acumulado «Power Automate y comité» + modo ligero (este último **sin empaquetar**; ver §7)
**Desde aquí se continúa en:** el repositorio de GitHub del usuario

Este documento resume todo lo que se hizo en el proyecto «Agentes» de claude.ai (sus 4 documentos, la memoria del proyecto y las conversaciones) para seguir trabajando solo desde el repositorio. Va pensado para dejarlo en la raíz del repo (`doc/HISTORIAL-PROYECTO.md` o junto a `REESTRUCTURACION.md`) y para que lo lea cualquier persona o IA que retome el trabajo.

---

## 1. Qué es, en diez líneas

1. Un **enjambre de agentes de IA para programar sin «vibe coding»**: contratos entre agentes, contexto aislado, TDD con roles separados y validación por scripts en cada transición de fase.
2. Funciona en **Claude Code** (terminal y extensión de VS Code) y en **VS Code con GitHub Copilot**. Las reglas tienen una sola fuente y valen para los dos.
3. El **arnés determinista** (`tools/guardia.py`, hooks PreToolUse/PostToolUse) decide si cada herramienta se permite, se pregunta o se bloquea según `.agentes/politica.json`.
4. Tecnologías: **Java, Python, Arduino/ESP32, Oracle (PL/SQL, APEX 26.1 con APEXlang, ORDS) y Power Automate** (flujos en la nube). Para el modo ligero, también **HTML con JSON embebido**.
5. Hay dos modos, **instalados siempre juntos y elegidos en la sesión con la barra**: **`/orquestador`** (equipo completo, con fases, comité y cierre de fase) y **`/poc`** (un solo agente para pruebas de concepto, con las mismas tecnologías y sin el protocolo). Sin modo, el arnés solo deja leer (2.6.0).
6. Entorno objetivo: **Windows nativo**, `cmd`, **PowerShell bloqueado**, Python con `py -3`, **sin MCP**.
7. Todo en **español**. Cada agente firma `**[Rol · modo]**`.
8. Se probó en Linux con repositorios de ejemplo y en **dos sesiones reales con Claude Code en Windows** (proyecto `Esp32-gif-visualizer`).
9. **No hay datos reales** de consumo de tokens, del harness Copilot, del comité con voces reales ni del modo ligero.
10. Lo siguiente es **verificar con datos reales** (§7, prioridad 1).

---

## 2. Línea de tiempo

| Fecha | Hito |
|---|---|
| 2026-11-12 | Arranca el proyecto. El usuario sube `duxman-agentes-instrucciones-skill.zip` con los agentes de Copilot «Programador Java», «Programador Arduino» y «Arduino y platform io agent local», sus instrucciones (`java-*`, `arduino`, `graphify`) y la skill de Claude `duxman-led-firmware`. Se acuerda revisarlos y mejorarlos. |
| 2026-11-12 | Reestructuración por fases: sin duplicados, se borra «Arduino y platform io agent local», memoria unificada, escala del cambio, `applyTo`, versiones. Toda la documentación va a `doc/` (`docs/` era una errata). |
| 2026-11-12/13 | Se crean el **Analista funcional** (a partir de la plantilla INPUT_TEMPLATE del usuario), el **Programador Oracle**, el **Cuestionador técnico** (paso obligatorio), el **Faseador**, el **Ingeniero inverso**, el **Probador funcional** («un zarpas»: límites y datos hostiles), el **Ingeniero de diseño**, el **Documentador** y el **Programador Python**. |
| 2026-11-13 | En otro chat se diseña el **flujo de seis fases** (Análisis, Arquitectura y diseño, Tareas y tests, Implementación, Pruebas funcionales, Documentación y cierre) y la guía de instalación de VS Code. Se publican como documentos de Claude Docs (se quedaron en la 1.5.0). |
| 2026-11-13/14 | Revisión externa y adopción de B1–B4: auditoría de decisiones automáticas, circuito de contratos, gestor de tareas y revisión previa de pruebas. B5 (sub-enjambres) queda **descartada**. Versiones 1.5.1 a **1.8.0**. |
| 2026-11-14 | **Primera sesión real** en Windows con Claude Code 2.1.325 sobre `Esp32-gif-visualizer`: hallazgos H1–H12 y versión **1.8.2**. El usuario pide menos interrupciones («es imposible trabajar»), lo que da la **1.8.3**, **1.8.4** (`autorizar_todo`) y **1.8.5** (zonas de escritura rebajadas). |
| 2026-11-15 | **1.8.6**: contratos mínimos y ahorro de tokens (`model:`/`effort:` por agente, contrato corto, `/clear` entre fases, `medir_tokens.py`). Se escribe `hoja-de-ruta.md`. |
| 2026-11-18 | **Fase 33**: seguridad mínima empresarial (ASVS 5.0, L1 por defecto y **siempre preguntada**, L2/L3 elegibles), prueba de humo, `check_seguridad_codigo.py` y catálogo de ataques. También el estándar de **documentación en el código**, el **Documentador con tres salidas**, el **Cuestionador crítico con solución obligatoria** y el **historial tipo chat** entre agentes. |
| 2026-11-18/19 | La versión se fija como **1.9.0-home**, no 1.8.7, porque se mezclará con otra que el usuario tiene en el trabajo. |
| 2026-11-19/20 | **Programador Power Automate** y **comité de decisión** (seis voces y un presidente). Se entrega el parche acumulado `equipo-agentes-1.9.0-home-parche-power-automate-y-comite.zip`: 19 archivos nuevos, 43 modificados y `revisar_paquete.py` con 51/51. |
| 2026-11-21 | **Modo ligero** (`programador-ligero`): montado y verificado con 53 comprobaciones del paquete y 46 pruebas del guardián, **sin empaquetar**. |
| 2026-11-21 | Cierre del proyecto de claude.ai. Se continúa desde GitHub. |
| 2026-11-21 | **Cambio de decisión:** el Programador Oracle pasa de APEX 24 a **APEX 26.1 con APEXlang**, la versión preparada para que los agentes de IA generen y modifiquen aplicaciones. Aplicado en la **2.3.0** (§7, prioridad 0 bis). |
| 2026-11-21 | Prioridad 0 hecha: el repositorio está en la **2.1.0** (mezcla con la rama del trabajo, con Power Automate y comité) y **no tenía el modo ligero**. Se rehace sobre la 2.1.0 → **2.2.0**: 61 comprobaciones y 48 pruebas del guardián. |
| 2026-11-28 | El usuario pide un arnés «express» que pase por todo y no pare salvo en el push (que hace él), con un informe final de lo cambiado; que el Faseador genere antes todas las tareas para elegir qué se hace; que pase por todas las fases (Cuestionador, comité, Probador, Documentador, TDD), y que se mezcle en el paquete: **2.9.0** (fase 49). |

### 2.1 Versiones del paquete

| Versión | Contenido |
|---|---|
| 1.0.x–1.5.0 | Construcción inicial: nueve agentes, luego doce, el flujo de fases, el guardián, los contratos y el instalador. Detalle en `REESTRUCTURACION.md`, fases 1–15 en adelante. |
| 1.5.1 | Correcciones de Oracle: APEX 24, sin MCP, perfil sin SQLcl automático y TDD con contrato de interfaz. |
| 1.5.2 | Las versiones de plataforma las fija el arquitecto (última LTS). Cabecera mínima de archivo. |
| 1.5.3 | Tamaño de tarea configurable. |
| 1.6.0 | Estándar genérico de versión y fecha (SemVer, fecha ISO y CHANGELOG), sin nombres de proyecto. |
| 1.7.0 | B1–B4. |
| 1.8.0 | Revisión externa: corte por agente, revisión comprobada, archivos de la tarea, cabecera estampada, medidor y checklist de entorno real. |
| 1.8.1 | Guía de móvil y nube. |
| 1.8.2 | Primera sesión real: el rol se toma del harness (`agent_type`), `SubagentHandback`, registro con candado y órdenes de lectura sin preguntar. |
| 1.8.3 | Menos interrupciones: perfil autorizado, `git` local, canales sin confirmación y `acceptEdits`. |
| 1.8.4 | `comandos.autorizar_todo`: todo sin preguntar salvo commit, borrar, subir firmware y desplegar. |
| 1.8.5 | Zonas de escritura rebajadas, `lectura_fuera` y menos falsos bloqueos de `>`. |
| 1.8.6 | Contratos mínimos (fase 31) y ahorro de tokens (fase 32). |
| **1.9.0-home** | Fase 33: seguridad, humo, documentación en el código, Documentador ×3, Cuestionador crítico e historial tipo chat. |
| + parche | Programador Power Automate y comité de decisión. |
| + modo ligero | Programador ligero, `check_poc.py` y `CLAUDE-ligero.md`. **Sin zip.** |
| 2.3.0 | Programador Oracle en APEX 26.1 con APEXlang (fase 41 de `REESTRUCTURACION.md`). |
| 2.3.1 | Correcciones de la sesión real del panel APEX (fase 42): entrega validada en `SubagentHandback`, circuito que bloquea, un guardián por llamada, actas enteras. |
| 2.4.0 | APEX: skills oficiales de Oracle en el paquete, `apex_validar.py` para Windows y estilo de la empresa con `cencora-apex.css` (fase 43). |
| 2.5.0 | APEX entra en el modo ligero: PoC de APEX 26.1 con APEXlang, `--ligero --oracle` y `check_poc.py` admite «APEX» (fase 44). |
| 2.6.0 | Modos con barra: `/orquestador` y `/poc`, los dos instalados a la vez; el Programador ligero pasa a ser el agente **PoC** (`poc`), con las mismas tecnologías que el equipo completo (también ORDS, PL/SQL y Arduino); hook `sesion` y `tools/modo.py` (fase 45). |
| 2.7.0 | Acceso en la empresa (fase 46): Entra ID a través de SAP APIM, mínimo privilegio y aislamiento de datos por cliente y sección (`acceso-empresa.instructions.md`); solo bajo petición («Acceso de empresa: sí»); 13.ª área SEG y `check_seguridad_codigo.py --acceso-empresa`. |
| 2.8.0 | Experto en bases de datos (fase 47): `experto-bd`, instrucciones `datos-modelado`, `datos-nosql`, `datos-series-temporales` y `datos-versionado` (Liquibase), `check_modelo_datos.py`, `tools/linea_base.py` (línea base de solo estructura, solo por petición expresa) y canal `consulta-datos`; la base existente no se reestructura. Después, `PLAN-ESTABILIZACION.md`: congelación de funciones hasta la prueba real. |
| 2.8.1 | Salida en UTF-8 en Windows (fase 48): los scripts que imprimen fuera de cp1252 fallaban con la salida en una tubería; primera corrección del uso real tras la congelación. |
| 2.9.2 | **Skill caveman** (fase 51): voz breve para lo que no se guarda, copiada sin cambios (v4.0.1, Apache 2.0), sin su instalador ni su MCP; regla «datos grandes, con un filtro». **context-mode** se descarta: es un servidor MCP con hooks propios. |
| 2.9.1 | **Reparto de modelos por coste** (fase 50), con el consumo medido en `DUXMAN-LED-FIRMWARE-PLATFORMIO` (unos 81 $ de API, el 71 % en opus): Orquestador y PoC en sonnet por `settings.json`, Cuestionador e Ingeniero inverso de opus a sonnet (esfuerzo alto), comité (voces y presidente) en haiku. Ahorro estimado sobre lo medido: unos 23 $ (29 %). |
| 2.9.0 | **Modo express** (fase 49), por petición expresa del usuario durante la congelación: `/express` planifica con todo el flujo, el usuario elige tareas y se ejecutan sin parar; solo frena el push; flujo comprobado por el arnés e informe final (`EXPRESS.md`). |

---

## 3. Decisiones del usuario (vigentes)

Son decisiones del usuario. No se reabren sin que él lo pida.

**Entorno**
- MCP **no permitido**: no proponer servidores MCP, ni siquiera el de SQLcl.
- Oracle con **APEX 26.1 y APEXlang** (decidido el 2026-11-21; sustituye a «APEX 24 sin APEXlang»). El agente trabaja sobre los archivos `.apx` de APEXlang; la exportación y la importación se hacen con SQL Developer para VS Code o con SQLcl a mano, nunca por MCP.
- Windows nativo con `cmd`. PowerShell cerrado por política. Python con `py -3`.
- Power Automate: flujos en la nube, con conectores premium en un entorno aislado. Hoy los crea a mano y nunca ha importado flujos.
- Editor preferido: **Visual Studio Code**.
- Sus aplicaciones serán casi siempre de **entorno empresarial**.

**Método**
- Evitar el vibe coding: arneses, contratos, contexto aislado y validación automática por fase.
- Los agentes se llaman entre sí para ahorrar tokens, **controlados y sin autonomía**. Hay autonomía graduada y una escalera de desacuerdos.
- TDD con las pruebas escritas antes y por **otro rol**.
- Contratos JSON validados, pero **mínimos**: solo lo imprescindible es obligatorio y el receptor interpreta lo que sobre o falte.
- Control de tareas por campo en `doc/tareas`.
- Tamaño de tarea **configurable** (unos 5 archivos o 200 líneas, orientativo) y dividido por funcionalidad.
- Cada fase cerrada ejecuta el proceso completo con su documentación, que crece poco a poco y deja claro dónde quedó el trabajo. Al cerrar fase: resumen y `/clear`. **Nunca** `/clear` dentro de una fase.
- UAT completa solo en las fases con entregable funcional.
- Si el guardián no puede ejecutarse, lo decide cada proyecto: bloquear o seguir con la capa nativa.
- La autorización de comandos la decide cada proyecto. En el suyo: todo autorizado **salvo** `git commit`, borrar, subir firmware y desplegar.
- Versión de plataforma: **siempre la última LTS**, propuesta por el Ingeniero de diseño con fuente y fecha. Python, que no tiene LTS, usa la última estable con soporte.
- Cabecera mínima en todo archivo de código: versión, fecha y hora de modificación y función. La versión y la fecha siguen un estándar genérico, igual para firmware y programas. Las reglas usan nombres genéricos, sin referencias a sus proyectos.
- **Documentación en el código obligatoria**: Javadoc, docstrings y PLDoc, con comentarios internos que digan qué hace y para qué sirve cada pieza.
- El Documentador entrega tres documentos (diseño, funcional y usuario) en lenguaje humano.
- El Cuestionador es **crítico**: no aplaude, y cada problema trae su solución. Un problema sin solución no vale y queda anotado.
- **Historial tipo chat** de las conversaciones entre agentes, para revisar el flujo.
- **Seguridad siempre preguntada**: L1 por defecto, hasta L3, adaptada a Java, Python y Oracle. El firmware queda fuera.
- **Comité de decisión** en el análisis inicial con seis voces independientes, sin réplica entre ellas (la opción barata): negativista, conservador con soluciones, optimista de futuro, tecnólogo complicado, operador y negocio. Un presidente sintetiza y **decide el usuario**.
- Modelos: programadores en `opus`. Reducir el consumo de tokens.
- **Modo PoC** (antes «modo ligero») para PoC y desarrollo pequeño: un agente, **sin comité**, y el Cuestionador o el Probador **solo si se invocan** (2026-11-21). Puede hacer **lo mismo que el equipo completo, sin su protocolo**: las mismas tecnologías, con sus reglas básicas (2026-11-22).
- **Nombres que no se confunden:** los modos se invocan siempre con la barra, `/orquestador` y `/poc`, y los dos están instalados a la vez (2026-11-22).

**Mantenimiento**
- Versión del paquete: `1.9.0-home`.
- La carpeta `doc/` del repositorio de firmware la renombra **el usuario a mano**. El paquete no la toca.
- **No generar el paquete (zip) hasta que el usuario lo ordene.**
- La documentación del equipo también se usará como material de un **curso**, mostrando la evolución.

**Descartado:** MCP · B5 (sub-enjambres) · renombrar `doc/` desde el paquete. (APEX 24 sin APEXlang queda sustituido por APEX 26.1.)

**Preferencias de trato:** menos preguntas; decidir con criterio y avisar; preguntar solo lo irreversible o caro. Lo que vaya a terceros, claro para no técnicos. Una pregunta retórica es conversación, no encargo: **no implementar nada que no pida**.

---

## 4. Arquitectura actual

### 4.1 Roles

| Rol | Hace | Modelo (Claude Code) |
|---|---|---|
| Orquestador | Agente principal. Clasifica, encarga, autoriza y cierra fases. **Único que habla con el usuario** en el equipo completo. | sonnet (`model` de `settings.json`; medido en opus hasta la 2.9.1) |
| Analista funcional | Petición → análisis verificable, con la tanda de seguridad. | sonnet |
| Comité · voz (6 modos) | Negativista, conservador, optimista, tecnólogo, operador y negocio. Escribe en `doc/comite/<tema>/`. | haiku |
| Comité · presidente | Acta con acuerdos, choques y 2–3 opciones. No opina ni recomienda. | haiku |
| Ingeniero de diseño | Arquitectura con alternativas y versiones LTS. | opus (alto) |
| Ingeniero inverso | Documenta código heredado y pregunta lo que no entiende. | sonnet (alto) |
| Faseador | Análisis → tareas atómicas por fases. | sonnet |
| Programador Java / Python / Arduino / Oracle / Power Automate | Una tarea cada vez, sin tocar las pruebas. El de Oracle trabaja con APEX 26.1 y APEXlang. | opus (medio) |
| Probador funcional | Pruebas adversarias y unitarias (rojo del TDD), humo y ataques contra el entorno de pruebas. | sonnet |
| Documentador | Documentos funcional (`doc/funcional/`), de diseño (`doc/tecnica/`) y de usuario (`doc/usuario/`). | haiku (bajo) |
| Cuestionador técnico | Solo lectura. Obligatorio en lo relevante, dos rondas como máximo, solución obligatoria. | sonnet (alto) |
| **PoC** (`poc`) | Modo `/poc`: un solo agente, sin Orquestador. Sesión principal. | el de la sesión: sonnet por defecto (`/model` para cambiarlo) |

### 4.2 Flujo del equipo completo

Clasificar → (código heredado: Ingeniero inverso) → análisis funcional con seguridad → **comité** → arquitectura → fases y tareas → plan de pruebas adversario → tareas una a una con TDD → **cierre de fase** (Cuestionador en modo verificar, regresión, humo, documentación ×3, bitácora, `estado.py`, decisiones automáticas presentadas, resumen en `doc/ESTADO.md` y `/clear`) → entrega. Con un entregable funcional se añade la UAT con aceptación expresa.

### 4.3 Modo PoC (`/poc`)

- **Hecho en la 2.2.0** como «modo ligero» (fase 40); **renombrado y abierto a todas las tecnologías en la 2.6.0** (fase 45): Java, Python, Power Automate, HTML + JSON, frontend, APEX, Oracle (PL/SQL, ORDS, migraciones) y Arduino/ESP32, cada una con su parte básica.
- **Cómo se elige:** en la sesión, `/poc <petición>` o `/orquestador <petición>`. En Claude Code la barra ejecuta `tools/modo.py`, que escribe `.agentes/modo.json`; el hook global `guardia.py sesion` lo liga al `session_id` de la primera llamada y juzga el hilo principal con ese rol. Otra sesión (o tras `/clear`) vuelve a pedir la barra. Sin modo, solo lectura. En Copilot son prompts (`.github/prompts/`) que abren el agente.
- Se instala siempre con el equipo completo. Desde la 2.5.x: `--forzar` (aparta los archivos viejos con `.antes`) y `aplicar_politica.py` (renombra `programador-ligero` → `poc`).
- Lleva una ficha de PoC de una página (`doc/poc/<nombre>.md`, con la plantilla `ejemplos/ficha-poc.md`) que valida `tools/check_poc.py`. Usar datos reales da error. Caducar, pasar de 15 archivos o 1500 líneas, o que un archivo no lleve la marca PoC da aviso.
- **Se mantiene:** el guardián, `check_seguridad_codigo.py`, `check_flujo.py`, la documentación en el código y los mínimos de seguridad, como prohibiciones.
- **Se quita:** el Orquestador, los contratos, el análisis, el diseño, el comité, los tres documentos y el cierre de fase. El Cuestionador solo entra si el usuario lo pide.
- **Promoción:** si la PoC se queda, rompe un límite o la usa alguien más, pasa al equipo completo empezando por el análisis.
- Las reglas de HTML con JSON embebido se apoyan en `check_frontend.py` (CSP, XSS, SRI): datos en `<script type="application/json">`, lógica en un `.js` aparte, `</` escapado y pintar con `textContent`. Ejemplo en `ejemplos/poc-visor/`.
- Las llamadas a los ayudantes llevan el contrato mínimo (`objetivo`), para no tocar el guardián y que queden en el historial.

### 4.4 Arnés

- **Zonas de escritura por rol.** Hay archivos protegidos (`.agentes/**`, `.claude/**`, `.github/{agents,instructions,hooks}/**`, `.vscode/**`, `.git/**`, `CLAUDE.md` y las herramientas del arnés) y secretos.
- **Órdenes:** las de lectura no preguntan, el perfil del rol se autoriza y las peligrosas se prohíben. Con `autorizar_todo` solo preguntan las de `siempre_preguntar_todo`.
- **Rol real:** lo da el harness (`agent_type`), no el texto del hook.
- **Contratos ENCARGO/ENTREGA** (`contratos.py`): 2 reintentos y al tercero se corta el circuito de ese agente. Solo lo reabre `reabrir_circuito.py`.
- **Siete canales directos** con rondas limitadas.
- **TDD** (`tdd.py`): huella SHA-256 de las pruebas y revisión previa comprobada en el registro.
- **Tareas y decisiones:** `gestor_tareas.py`, `check_tareas.py` y `decision_auto.py` (carril síncrono y asíncrono).
- **Calidad:** `check_cabecera.py` (estampa la hora), `check_documentacion_codigo.py`, `check_documento.py`, `check_acta.py`, `check_analisis.py` (seguridad), `check_seguridad_codigo.py`, `check_comite.py`, `check_flujo.py` (Power Automate) y `check_poc.py`.
- **Registro:** `.agentes/registro/guardia.jsonl` (con candado; leer con `utf-8-sig`) y `conversaciones.jsonl`, del que `historial.py` saca `doc/revision/historial-<fecha>.md` y un HTML de burbujas.
- **Límite:** el análisis de órdenes es por texto. Protege del descuido, **no de un agente hostil** que ofusque a propósito.

### 4.5 Mapa del paquete

`copilot/instructions/` es la **fuente única** de las reglas y `copilot/agents/` la de las fichas. `copilot/hooks/` → `.github/hooks/`. `claude-code/` contiene `CLAUDE.md`, `CLAUDE-ligero.md` y `.claude/agents` + `settings.json`. `raiz/` contiene `.agentes/politica.json`, `autorizados.json` y `.vscode/`. Además están `tools/`, `claude/` (skills de chat **generadas** por `sync_claude_skill.py`), `ejemplos/` y los documentos `LEEME`, `RESUMEN`, `INSTALACION-MANUAL`, `GUIA-MOVIL-NUBE`, `VSCODE-LOCAL`, `GUIA-REVISION`, `VERIFICACION-ENTORNO-REAL`, `REESTRUCTURACION` (bitácora por fases) y `VERSION`.

**Reglas de mantenimiento:** se edita siempre la fuente única. Después se pasan `sync_claude_skill.py`, `revisar_paquete.py` (0 fallos) y `test_guardia.py`. Hay que limpiar `__pycache__` antes de empaquetar. Si se renombra un `.instructions.md`, `revisar_paquete.py` fallará por las referencias.

---

## 5. Hallazgos de uso real (Windows, Claude Code 2.1.325)

| # | Hallazgo | Estado |
|---|---|---|
| H1 | El hook global se disparaba en los subagentes con el rol «orquestador». | Corregido (`agent_type`) y confirmado. |
| H2 | `SubagentHandback` no se reconocía. | Corregido. Desde la 2.3.1 (fase 42) la ENTREGA se valida ahí (falta confirmar en Claude Code que trae el texto). |
| H6 | El registro perdía líneas con dos guardianes a la vez. | Corregido con candado y confirmado. |
| H9 | Preguntaba por cada orden de exploración (14 en un encargo). | Corregido. |
| H11 | Cada llamada de un subagente paga dos guardianes (global y por agente); en la sesión del 2026-11-21, tres. | Corregido en la 2.3.1 (fase 42): solo el global. |
| H12 | Arnés mezclado: guardián 1.4.0 con política 1.8.1. | El instalador ya avisa. Usar `--forzar`. |
| — | Segunda sesión: 991 llamadas y 41 bloqueos. | Motivó las versiones 1.8.3–1.8.6. |
| — | `claude` instalado con winget no queda en el PATH. La extensión de VS Code no tiene selector de agente: hay que usar `"agent"` en `.claude/settings.json` o `claude --agent orquestador`. | Documentado. |

---

## 6. Verificación hecha y límites

- **Linux:** `revisar_paquete.py` da 51/51 con el parche y 53 con el modo ligero. `test_guardia.py` da 46 pruebas.
- **Windows real:** dos sesiones con la 1.8.2 y la 1.8.5/1.8.6.
- **Sin probar:**
  - el harness Copilot;
  - `cmd` con `py -3` de forma completa;
  - la latencia en Windows (`medir_hooks.py`);
  - el efecto real de `model:`/`effort:`;
  - `medir_tokens.py` con datos reales;
  - el comité con voces reales;
  - la importación de flujos de Power Automate;
  - el modo ligero con un agente real;
  - un ciclo TDD completo de principio a fin;
  - el Programador Oracle con APEX 26.1 y APEXlang.

---

## 7. Pendiente, por prioridad

### Prioridad 0 · Comprobar qué hay en GitHub — **hecha el 2026-11-21**

Resultado: repositorio en la 2.1.0 con Power Automate y comité; faltaba el modo ligero y se rehízo (2.2.0). Lo que sigue es la prioridad 1, empezando por el punto 7 (una PoC real en modo ligero).

Texto original:

Mira si el repositorio contiene **el parche de Power Automate y comité** y **el modo ligero**. Señales: `copilot/agents/programador-ligero.agent.md`, `copilot/instructions/poc.instructions.md`, `tools/check_poc.py`, `claude-code/CLAUDE-ligero.md`, `tools/check_comite.py` y `copilot/instructions/comite-decision.instructions.md`.

> ⚠️ El modo ligero **no se empaquetó ni se entregó** en la conversación. Si no está en el repo, solo existía en el espacio de trabajo de aquella sesión y habrá que rehacerlo con la §4.3 como especificación.

Después, desde el paquete: `py -3 tools\revisar_paquete.py` (0 fallos) y `py -3 tools\test_guardia.py`.

### Prioridad 0 bis · Programador Oracle a APEX 26.1 — **aplicada en la 2.3.0 (2026-11-21)**, salvo el punto 1, que es del usuario

1. **(Usuario)** Confirmar que la instancia APEX de la empresa (o el entorno de desarrollo) está en **26.1**. APEXlang no existe en 24.2: si la empresa sigue en 24.2, el agente no podrá usarlo allí.
2. Buscar en el paquete `APEX 24`, `24.2`, `APEXlang` y `26.x` (ficha `programador-oracle`, instrucciones de Oracle, Ingeniero de diseño, `politica.json` y `revisar_paquete.py`) y quitar las prohibiciones.
3. Reglas nuevas del agente: la aplicación vive en el repositorio como APEXlang (`.apx`), versionada en Git; el agente edita esos archivos; la exportación y la importación las hace el usuario o una orden autorizada con SQL Developer para VS Code o SQLcl, **sin MCP**; importar en un entorno compartido cuenta como desplegar y siempre pregunta.
4. Pasar `sync_claude_skill.py`, `revisar_paquete.py` y `test_guardia.py`, y anotar la fase en `REESTRUCTURACION.md`.

Hecho: puntos 2 a 4 (fase 41). El Ingeniero de diseño y `revisar_paquete.py` no tenían prohibiciones de APEX; sí la ficha, `oracle.instructions.md`, `oracle-apex.instructions.md`, `seguridad-minimos` y el comentario de `politica.json`.

### Prioridad 1 · Datos reales (desbloquea todo lo demás)

1. Reinstalar en un proyecto real con `py -3 tools\instalar_agentes.py "<proyecto>" --claude --vscode --python "py -3" --forzar`.
2. Comprobar que el Orquestador arranca solo, en el terminal y en la extensión.
3. Pasar `py -3 tools\medir_hooks.py`, que da la latencia.
4. Tras una o dos fases, pasar `py -3 tools\medir_tokens.py` y revisar el registro del arnés.
5. **Comité:** lanzarlo dos veces sobre un análisis real. Comprobar que las voces dicen cosas distintas y que el acta conserva las condiciones.
6. **Power Automate:** exportar un flujo mínimo (zip de solución) y probar la importación.
7. **Modo ligero:** una PoC pequeña de Power Automate o HTML con JSON, midiendo con `medir_tokens.py` frente al equipo completo.
8. Harness Copilot (`tools\verificar_vscode.py`) y el equipo de empresa con `cmd`.

### Prioridad 2 · Decidir con esos datos

- Quitar el hook por agente (H11).
- Validar ENTREGA en `SubagentHandback`.
- Bloquear, en vez de preguntar, las escrituras fuera de la ficha.
- Hook de Git para la cabecera.
- `tareas.json` como fuente, solo si el Markdown se rompe.
- `model:` en las fichas de Copilot, cuando se sepa qué modelos ofrece su suscripción.
- Afinar el reparto de modelos: ¿compensa `opus` en los programadores? (2.9.1: medir con `medir_tokens.py` tras la primera fase de código; Ingeniero de diseño y Experto en bases de datos siguen en opus a propósito.)

### Prioridad 3 · Tareas del usuario y documentación

- Crear `.agentes/version.json` con los sitios de versión reales de cada proyecto.
- Renombrar `doc/` a mano donde haga falta.
- **Mezclar la 1.9.0-home con la versión del trabajo.**
- **Responder la decisión pendiente sobre la skill de ESP32** (quedó abierta en la conversación).
- Rehacer los documentos de Claude Docs (guía y fases, que siguen en la 1.5.0) y el artefacto «Equipo de agentes» del curso (en la 1.8.0) a partir de `RESUMEN.md` y de este historial.
- Ampliar la guía para novatos con la extensión de VS Code y Copilot cuando estén verificados.

### Ideas no pedidas (no hacer sin orden)

- Paralelizar tareas independientes.
- Partir `proceso-comun.instructions.md` en un núcleo y anexos.
- Modo `aprendizaje` del arnés para herramientas nuevas.

---

## 8. Comandos de referencia (`cmd`)

| Para | Orden |
|---|---|
| Revisar el paquete | `py -3 tools\revisar_paquete.py` |
| Pruebas del guardián | `py -3 tools\test_guardia.py` |
| Instalar (equipo completo) | `py -3 tools\instalar_agentes.py "<repo>" --claude --vscode --python "py -3" [--simular] [--forzar]` |
| Elegir modo en la sesión | `/orquestador <petición>` o `/poc <petición>` |
| Ver el modo | `py -3 tools\modo.py ver` |
| Regenerar skills de chat | `py -3 tools\sync_claude_skill.py [--check]` |
| Siguiente tarea | `py -3 tools\check_tareas.py doc\tareas\<doc>.md --siguiente` |
| Estado | `py -3 tools\estado.py` |
| Gasto de tokens | `py -3 tools\medir_tokens.py [--dias 7] [--ultima] [--json]` |
| Latencia de hooks | `py -3 tools\medir_hooks.py` |
| Historial entre agentes | `py -3 tools\historial.py` |
| Validar PoC | `py -3 tools\check_poc.py doc\poc\<nombre>.md` |
| Reabrir circuito | `py -3 tools\reabrir_circuito.py` |
| Arrancar como Orquestador | `/orquestador` en la sesión (ya no hay agente fijo en `.claude/settings.json`) |

---

## 9. Cómo continuar desde GitHub

1. Deja este archivo en el repo y enlázalo desde `LEEME.md`.
2. Si trabajas con Claude Code sobre el repo, el `CLAUDE.md` **del repositorio del paquete** (no el que se instala en los proyectos) debería decir, al menos: «Lee `doc/HISTORIAL-PROYECTO.md` antes de tocar nada; edita solo las fuentes únicas; pasa `sync_claude_skill.py`, `revisar_paquete.py` y `test_guardia.py` tras cada cambio; no generes zips sin orden; todo en español».
3. En una sesión nueva, arranca con este prompt:

> Continúas el trabajo sobre un equipo de agentes de programación con arnés determinista (versión 1.9.0-home + Power Automate + comité + modo ligero) para Claude Code y VS Code, en Windows con `cmd` y `py -3`, sin MCP. Lee primero `doc/HISTORIAL-PROYECTO.md` entero y después `REESTRUCTURACION.md` desde la fase 31. Habla siempre en español, directo y breve. No generes paquetes sin mi orden. Tu primera acción es la prioridad 0 del §7: comprueba qué partes del paquete están en este repositorio y dime qué falta. Después aplica la prioridad 0 bis (Programador Oracle a APEX 26.1) y pídeme, en un único mensaje, los datos de la prioridad 1.

---

## 10. Dónde estaba cada cosa (proyecto de claude.ai, ya cerrado)

| Pieza | Dónde |
|---|---|
| Estado final 1.8.5 | Documento del proyecto `claude/estado-equipo-agentes.md` |
| Hoja de ruta 1.8.6 | `claude/hoja-de-ruta.md` (este historial la sustituye) |
| Hallazgos de la primera sesión real | `claude/hallazgos-entorno-real.md` (resumido en §5) |
| Checklist de verificación | `claude/verificacion-entorno-real.md` (también en el paquete como `VERIFICACION-ENTORNO-REAL.md`) |
| Paquetes 1.8.0–1.8.6 | Artefacto privado «Paquetes del equipo» |
| Guía para novatos | Artefacto privado «Instalar el equipo de agentes» |
| Flujo de fases y guía de VS Code (1.5.0) | Documentos de Claude Docs |
| Conversaciones | «Revisión de agentes de programación» (la principal), «Instrucciones para orquestador y agentes» (flujo) y «Configuración de agente en VS Code» |
