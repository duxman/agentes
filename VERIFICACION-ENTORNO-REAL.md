# Verificación en un entorno real (Windows nativo)

Lo probado hasta ahora es lógica con repositorios de ejemplo en Linux. Lo que solo se ve en tu máquina está aquí. Hazlo sobre un clon de un proyecto mediano (mejor con código y base de datos) antes de fiarte del arnés. Cada punto dice qué hacer, qué debe pasar y qué anotar.

## 1. Instalación y Python

1. Sigue `INSTALACION-MANUAL.md` en el clon. Con `py -3 --version` debe salir la versión del proyecto.
2. `py -3 tools/revisar_paquete.py` (en el paquete) y `py -3 tools/test_guardia.py` (en el clon): todo en verde. **Anota** cualquier fallo con su línea.

## 2. Latencia de los hooks

`py -3 tools/medir_hooks.py` en el clon. Cada llamada de herramienta paga un arranque de Python: en Linux sale en torno a 35 ms; en Windows con antivirus puede ser mucho más.
- **Bien:** mediana por debajo de ~300 ms. **Atención:** más de ~1 s: el trabajo se nota lento; prueba excluir la carpeta del proyecto del análisis en tiempo real o usar un Python instalado fuera de perfiles de red.
- **Anota** mediana, p95 y máximo de lectura y de orden.

## 3. Concurrencia del registro

La misma herramienta lanza guardianes a la vez y comprueba el registro. Debe decir «OK: una línea válida por llamada». Si dice FALLO, no uses subagentes en paralelo hasta resolverlo. Repite con `--paralelo 16`.

## 4. Hooks reales en Claude Code y VS Code

1. Claude Code: pide a un agente que lea un archivo, que escriba en su zona y que escriba fuera de ella. Lo último debe bloquearse con el motivo en pantalla.
2. Pide una orden de pruebas: debe preguntar (o ejecutarse, si el proyecto activó el perfil).
3. VS Code (harness Copilot): `py -3 tools/verificar_vscode.py` y repite el punto 1.
4. **Anota** si en cmd aparece alguna ventana, retraso o texto raro en la salida de los hooks.

## 5. Encadenado de herramientas

Encarga una tarea real de principio a fin: Orquestador → Probador (pruebas) → revisión previa del programador → rojo → implementación → verde → cierre.
- El rojo debe rechazarse si no consta la revisión (`tdd.py` lo comprueba en el registro).
- Una entrega mal formada debe volver con el error exacto; a la tercera se corta el circuito de ese agente.
- Un archivo fuera de «Archivos» de la ficha debe preguntar.
- `check_cabecera.py --git --estampar` y después `hecha` en `gestor_tareas.py`.

## 6. Qué traer de vuelta

Una nota con: latencias, resultado de concurrencia, qué falló (con el mensaje) y qué fue incómodo. Con eso se ajusta la política (`archivos_fuera`, `contratos.corte`, límites de tarea) antes de generalizar el uso.

## 7. Resultados de la primera sesión real (2026-11-14)

Equipo: Windows, Claude Code 2.1.325 (extensión de VS Code y terminal), hooks ejecutados por Git Bash con `python3`. Repositorio dentro de una carpeta de OneDrive.

| Punto | Resultado |
|---|---|
| 1. Instalación | El repositorio tenía archivos de la 1.4.0 y el instalador no los actualizó: guardián antiguo con política nueva. Corregido en 1.8.2 (aviso y `--forzar`). `claude` instalado con winget no quedaba en el PATH. |
| 2. Latencia | Sin medir con `medir_hooks.py`. Orientativo: 26 pruebas en 8,9 s. |
| 3. Concurrencia | **Fallaba**: 17 de 137 líneas del registro perdidas. Con el candado de la 1.8.2, 0 pérdidas en la sesión siguiente. |
| 4. Hooks reales | Se disparan y bloquean con el motivo en pantalla. El hook del agente principal también corre dentro de los subagentes (corregido: rol tomado de `agent_type`). `SubagentHandback` no estaba reconocida (corregido). |
| 5. Encadenado | Orquestador → Ingeniero inverso → entrega: funciona con la 1.8.2. Una entrega mal formada volvió rechazada por el PostToolUse. TDD completo, sin probar. |
| Incómodo | Preguntaba por cada orden de exploración y por toda orden encadenada (corregido: `autorizar_lectura`). |

Sin probar todavía: harness Copilot de VS Code, Windows con cmd y `py -3` (equipo de empresa), un ciclo TDD completo.
