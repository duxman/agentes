# Equipo de agentes de programación · estado final y punto de partida (v2.4.0 · 2026-11-22)

Este documento es el **punto final y la memoria de dónde estamos**: lo que hay, lo que se decidió, lo que falta y cómo retomar. Detalle en `GUIA-REVISION.md` (cómo revisar), `REESTRUCTURACION.md` (historial por fases, 1 a 27), `INSTALACION-MANUAL.md` y `VERIFICACION-ENTORNO-REAL.md`.

## 1. Qué es

Un equipo de **17 agentes** con un **arnés determinista** (`tools/guardia.py`, hook PreToolUse y PostToolUse) para Claude Code y VS Code (harness Local y Copilot), en Windows nativo (cmd; Python con `py -3`; sin PowerShell). Java, Python, Arduino/ESP32 y Oracle (PL/SQL, **APEX 26.1 con APEXlang**, ORDS). Todo en español; cada agente firma `**[Rol · modo]**`. **Sin MCP** (cualquier `mcp__*` se bloquea).

Roles: Orquestador, Analista funcional, Diseñador de interfaz, Ingeniero de diseño, Ingeniero inverso, Faseador, Programador Java / Python / Frontend / Arduino / Oracle / Power Automate, Probador funcional, Documentador, Cuestionador técnico, Voz del comité y Presidente del comité.

## 2. Flujo

Clasificar → código existente (Ingeniero inverso) → análisis funcional → arquitectura (con «Plataformas y versiones») → fases y tareas → plan de pruebas adversario → tareas una a una con TDD → cierre de fase (pruebas, documentación, decisiones automáticas presentadas) → entrega. Cada paso lo valida un script. El Cuestionador es obligatorio en lo relevante (dos rondas máximo).

## 3. Lo que impone el arnés

| Control | Cómo |
|---|---|
| Zonas de escritura por rol | `politica.json`; protegidos, secretos y `dist/releases/**` |
| Órdenes | las de solo lectura dentro del repositorio no preguntan (`comandos.autorizar_lectura`), aunque vayan encadenadas; el resto pregunta salvo lo autorizado o el perfil del proyecto; lo peligroso siempre pregunta; sin credenciales en la orden |
| Rol de cada llamada | lo dice el harness (`agent_type` en la carga del hook), no la orden del hook: el hook global también se dispara dentro de los subagentes |
| Contratos JSON ENCARGO/ENTREGA | `contratos.py`; error exacto; 2 reintentos; al tercero **se corta el circuito de ese agente** y se pregunta al usuario; reabre solo el usuario |
| Canales directos (7) | rondas limitadas, referencia, confirmación configurable |
| TDD con otro rol | el Probador escribe, el programador no toca las pruebas (huella SHA-256); revisión previa del programador **comprobada en el registro** |
| Tareas | `gestor_tareas.py` (estado, criterios, «Ejecución», fase) con rol y transición; control por campo como defensa; escrituras cruzadas con los «Archivos» de la tarea en curso (pregunta) |
| Decisiones automáticas | `decision_auto.py`: carril síncrono (arquitectura, dependencias, seguridad, irreversible: ratifica el usuario) y asíncrono (se presenta al cerrar fase); no se cierra fase con pendientes |
| Versión del producto | SemVer + fecha ISO + CHANGELOG; `version.py` con `.agentes/version.json` |
| Cabecera de archivo | versión, fecha y hora, función; `check_cabecera.py` la verifica y **estampa la hora del sistema** |
| Probador adversario | 5 clases de casos, R1–R7, 111 valores hostiles, fuzzing con semilla |

## 4. Decisiones del usuario (vigentes)

1. MCP no permitido. 2. **APEX 26.1 con APEXlang** (2026-11-21; sustituye a «APEX 24 sin APEXlang»): el Programador Oracle edita los `.apx` con las skills oficiales de Oracle copiadas en el paquete, valida con `tools/apex_validar.py` e importar cuenta como desplegar; las funciones de IA de APEX, solo con decisión escrita. Se actualizará a 26.2 más adelante. **Estilo en APEX:** el de la empresa (o el que pase el usuario) como capa sin editar, igual que Bootstrap (2026-11-22). 3. Versiones de plataforma: **siempre la última LTS**, propuesta por el Ingeniero de diseño con fuente oficial y fecha; Python (sin LTS): última estable con soporte activo. 4. Cabecera mínima: versión del archivo, fecha y hora, función. 5. Tamaño de tarea configurable y por funcionalidad (5 archivos / 200 líneas orientativo). 6. Versión y fecha con estándar genérico, sin nombres de proyecto. 7. Se adoptan B1–B4 y las cuatro correcciones de la revisión externa de la 1.7.0; B5 (sub-enjambres) descartada. 8. La carpeta `doc/` del repositorio de firmware la renombra **el usuario a mano** (el paquete no hace nada).

## 5. Historial de versiones de esta etapa

1.5.1 correcciones Oracle (APEX 24, sin MCP, perfil sin SQLcl automático, TDD con contrato de interfaz) · 1.5.2 versiones por el arquitecto y cabecera mínima · 1.5.3 tamaño de tarea configurable · 1.6.0 versión/fecha genérica · 1.7.0 B1–B4 · **1.8.0** revisión externa: corte por agente, revisión comprobada, archivos de la tarea, cabecera estampada, medidor y checklist de entorno real · **1.8.1** guía de móvil y nube, corrección del ejemplo de instalación · **1.8.2** primera sesión real en Windows con Claude Code: rol del subagente tomado del harness, `SubagentHandback`, registro con candado, órdenes de solo lectura y encadenadas sin preguntar, avisos del instalador · **1.8.3** menos interrupciones: perfil de órdenes autorizado por defecto, `git init/add/commit` locales sin preguntar, canales directos sin confirmación, ediciones aceptadas por Claude Code (`defaultMode: acceptEdits`) y regla de órdenes sencillas · **1.8.4** modo opcional `comandos.autorizar_todo`: sin preguntar salvo borrar, commit, subir firmware y desplegar · **1.8.5** zonas de escritura rebajadas (documentación en `doc/**`, programadores en todo el repositorio salvo pruebas, documentos de otros roles y protegidos), lectura permitida de carpetas de herramientas fuera del repositorio y menos falsos bloqueos de `>` · **1.8.6** contratos mínimos: el encargo solo exige `objetivo` y la entrega `estado` y `resultado`; lo demás es opcional, se interpreta y queda como aviso en el registro. · **1.8.7** Analista funcional ampliado: tamaño XS/S/M/L, UAT con resultado en fallo, trazabilidad, AS-IS/TO-BE y riesgos en M y L, preguntas en tandas de tres con respuesta por defecto y suficiencia declarada; `check_analisis.py` lo valida · **1.8.7 (interfaz)** estilo corporativo Cencora: tema CSS y Bootstrap sin editar, `check_estilo.py` y rol Diseñador de interfaz; corrección de estados de tarea, de `||` en PowerShell y de UTF-8 en el guardián · **1.9.0** mezcla con la rama de casa: seguridad mínima ASVS (SEG-n, `check_seguridad_codigo.py`), documentación del código, Documentador con tres salidas, Cuestionador crítico con solución, historial en formato chat · **2.0.0** Programador frontend (seguridad del cliente, usabilidad y legibilidad), `check_frontend.py`, perfil de órdenes `frontend` y `aplicar_politica.py`; reúne las dos ramas, el estilo Cencora y el Diseñador de interfaz · **2.1.0** Programador Power Automate y comité de decisión · **2.2.0** modo ligero: `programador-ligero` como sesión principal (sin Orquestador, fases, contratos largos ni comité; Cuestionador y Probador solo si se invocan), solo Java, Python, Power Automate y HTML + JSON con sus reglas básicas, ficha de PoC validada por `check_poc.py`, ejemplo `ejemplos/poc-visor/` e instalación con `--claude --ligero` · **2.3.0** Programador Oracle en APEX 26.1 con APEXlang: `.apx` como código fuente editable, `apex validate` como puerta, importar como despliegue que pregunta, funciones de IA de APEX con SEG-n, sin MCP · **2.3.1** correcciones de la sesión real del panel APEX: la entrega se valida en `SubagentHandback`, el aviso de arranque en segundo plano no cuenta, el corte de circuito bloquea con el hook global, un solo guardián por llamada, actas enteras y menos falsos bloqueos de órdenes. · **2.4.0** APEX con skills oficiales de Oracle (26.1 y 26.2, `--oracle`), validación en Windows con `tools/apex_validar.py` (autorizada) y estilo de la empresa con `cencora-apex.css` sobre Universal Theme Vita, comprobado por `check_estilo.py`.

## 6. Pendiente

**Tuyo:** (a) crear `.agentes/version.json` con los sitios reales de cada proyecto; (b) renombrar `doc/` a mano donde haga falta; (c) completar la verificación en un entorno real (hecha la primera sesión con Claude Code en Windows; faltan `py -3 tools/medir_hooks.py`, el harness Copilot y el equipo de empresa con cmd); (d) reinstalar con `--forzar` los repositorios que tengan una versión anterior (el instalador ya avisa si quedan mezclados); (e) tras eso, ajustar la política (`archivos_fuera`, `contratos.corte`, límites de tarea); (f) confirmar que la instancia APEX de la empresa está en 26.1 y que SQLcl es 26.1 o posterior (APEXlang no existe en 24.2).

**Hecho en la 2.3.1 (fase 42, sesión real del 2026-11-21):** quitado el hook por agente de `.claude/agents/*.md` · la ENTREGA se valida en `SubagentHandback` · el aviso de arranque en segundo plano ya no cuenta como entrega · el corte de circuito bloquea de verdad con el hook global · actas enteras en `.agentes/registro/actas/`.

**Abierto (decidir con datos reales):** comprobar en Claude Code que `SubagentHandback` trae el texto de la entrega · `tareas.json` como fuente en vez de Markdown, solo si hay roturas · bloquear (y no solo preguntar) las escrituras fuera de la ficha · un hook de Git para la cabecera si el entorno lo permite · documentos en Claude Docs (guía y fases) siguen en la versión 1.5.0 y deben rehacerse desde este resumen.

## 7. Límites conocidos

Probado con repositorios de ejemplo en Linux (37 pruebas del guardián, 24 comprobaciones del paquete; ~45 ms por llamada y 64 guardianes simultáneos sin pérdida de registro) y en **una sesión real con Claude Code 2.1.325 en Windows** (hooks por Git Bash con `python3`): rol del subagente, entrega y registro con candado confirmados. **No** probado: el harness Copilot de VS Code, Windows con cmd y `py -3`, ni la latencia en Windows. El análisis de órdenes encadenadas es conservador: ante variables de shell, `$(…)`, bucles o `<` pregunta. El `--rol` de `gestor_tareas` y `decision_auto` lo declara el agente y el guardián solo comprueba que coincide con el que llama. El registro es la prueba de las revisiones: si alguien lo borrara, `tdd.py` lo notaría (no consta); está protegido contra escritura de agentes, no del usuario.

## 8. Cómo retomar

1. Descomprimir `equipo-agentes-2.4.0.zip` en un directorio nuevo; `py -3 tools/revisar_paquete.py` no debe dar ningún fallo.
2. Instalar según `INSTALACION-MANUAL.md` (`tools/instalar_agentes.py`, con `--claude` y/o `--vscode`; sobre una versión anterior, con `--forzar`). Con Claude Code: `claude --agent orquestador` o el campo `agent` de `.claude/settings.json` (la extensión de VS Code no tiene selector de agente).
3. Seguir `VERIFICACION-ENTORNO-REAL.md` y traer resultados para la siguiente ronda.
