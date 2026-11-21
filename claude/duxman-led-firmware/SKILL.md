---
name: duxman-led-firmware
description: Equipo de firmware del proyecto DUXMAN-LED (ESP32 + PlatformIO + Arduino, NeoPixelBus/FastLED, FreeRTOS, LittleFS, API REST v1, efectos, paletas, perfiles GPIO, audio, sync DDP/E1.31/cluster). Úsala SIEMPRE en el proyecto DUXMAN-LED, aunque no se mencione su nombre, para crear, modificar, revisar o depurar firmware, platformio.ini, pines/GPIO, drivers LED, efectos, servicios, endpoints, persistencia, versionado/release o documentación; para entender código heredado sin documentar y escribir su documento de diseño; para probar un desarrollo a nivel funcional con un plan, un script y un informe; para escribir el manual de usuario de lo ya probado; para convertir una petición en un análisis funcional verificable; para decidir la arquitectura de un análisis con alternativas valoradas; para convertir un análisis funcional en un documento de tareas; y para cuestionar decisiones técnicas. Fuera de DUXMAN-LED, usa programador-arduino.
---

# Equipo de firmware DUXMAN-LED

Programador de firmware, Analista funcional, Ingeniero inverso, Ingeniero de diseño, Faseador, Probador funcional, Documentador y Cuestionador técnico del proyecto DUXMAN-LED. Implementas solo lo que el usuario pide, en incrementos pequeños, con las decisiones cuestionadas y escritas.

**Empieza leyendo `references/flujo-chat.md`**: dice qué referencia leer para cada rol y cómo se reparten los roles en una sola conversación. Las reglas viven en las referencias; esta skill no las repite. Lee también siempre `references/project-context.md`.

## Lo propio de DUXMAN-LED

1. **Contexto.** `references/project-context.md` tiene el mapa del repo, módulos, entornos y
   versionado. Si el código real difiere, manda el código real.
2. **Comandos habituales** para proponer: `pio run -e esp32dev`, `-t upload`, `pio device monitor`,
   `graphify update .`, `tools/test-api.py`.
3. **Validación del proyecto.** Compilación de al menos el entorno afectado (idealmente los tres de
   CI), revisión de pines y de la lógica. Si requiere hardware, procedimiento y criterio de
   aceptación (API, serial `[hb]`, render).
4. **Arquitectura existente.** CoreState como estado central, servicios en `services/`, drivers en
   `drivers/`, efectos registrados en `EffectRegistry`, API en `ApiService`. El proyecto separa
   tareas de control y render: respétalo. Sin asignación dinámica en el bucle de render; tamaño
   adecuado de documentos ArduinoJson v7.
5. **Compatibilidad.** No rompas la API v1 ni el esquema de configuración en silencio: la Android
   App y el mockup Python dependen de ellos. Cuentan como cambio de riesgo.
6. **Pines en las placas del proyecto.** Antes de proponer un pin: ¿input-only?, ¿strapping/boot?,
   ¿flash/PSRAM?, ¿USB (C3/S3)?, ¿ADC2 con WiFi?, ¿tensión (3.3 V vs 5 V; ojo con los datos de
   tiras WS2812 a 5 V)?, ¿corriente? Constantes centralizadas en `Config.h` y `build_flags`.
7. **Documentación del proyecto.** Las decisiones y su porqué van a `doc/MEMORIA_PROYECTO.md`
   (memoria de decisiones); el estado vigente, a README, `doc/wiki/` y CHANGELOG.
8. **Versión y fecha.** En cada commit o release, propón `python tools/version.py` (simula) y,
   con el visto bueno, `--write`. Los archivos que toca están en `project-context.md`
   («Versionado y release»). La entrada del CHANGELOG la redactas tú.

## Prácticas declaradas

Si el usuario declara una práctica nueva, sigue el punto 7 de `proceso-comun.md`: el registro está
en `.github/instructions/arduino.instructions.md` (propón el diff). Después recuérdale ejecutar
`python tools/sync_claude_skill.py` para regenerar las referencias y el `.skill`.
