---
paths:
  - "**/*.ino"
  - "**/*.cpp"
  - "**/*.hpp"
  - "**/*.h"
  - "**/*.c"
  - "**/platformio.ini"
  - "**/boot.py"
  - "**/main.py"
---

# Arduino y PlatformIO

> Texto original. Nombres de antes: «Analista funcional» es `analista`; «Ingeniero de diseño» y «Faseador», `arquitecto`; «Probador funcional», `probador`; «Cuestionador técnico», `cuestionador`; «Experto en bases de datos», `experto-bd`. Los canales directos ya no existen: lo que haga falta va en la entrega.

## Objetivo

Estas instrucciones definen el criterio técnico para programar firmware con Arduino, ESP32 y Raspberry Pi Pico/4 usando PlatformIO o MicroPython cuando se aplique. El objetivo es escribir firmware seguro, eficiente, modular y documentado, con un enfoque de hardware realista y con trazabilidad de conexiones, memoria, flujo y validación.

El proceso de trabajo (alcance, aviso antes de eliminar, fases, prácticas declaradas y bloque de cierre) está en [proceso-comun.md](proceso-comun.md). Aquí solo va el criterio técnico de firmware.

## Principios generales

1. **Se prioriza la seguridad del hardware.** Antes de sugerir una conexión o un pin, se comprueba si es un pin válido para la función deseada, si hay restricciones por flash/strapping, si es entrada únicamente o si requiere nivel de tensión correcto.
2. **Se evita el bloqueo.** Toda lógica de control se diseña como máquina de estados o con timers no bloqueantes; `delay()` solo se usa si es imprescindible y se documenta.
3. **Se minimiza la memoria.** Evita `String` dinámico, buffers desproporcionados, tareas innecesarias y asignación no controlada. En ESP32 se revisa la huella del heap y de la pila.
4. **Se documenta el pinout.** Cualquier GPIO o periferio propuesto va acompañado de nombre, función, tensión, resistencia pull-up/down, dirección (entrada/salida), y referencia al esquema lógico.
5. **Se valida la compilación y la integración.** El firmware se prueba mediante compilación válidada por PlatformIO, revisión de warnings relevantes y comprobación de conectividad/pinout en el hardware.

## Contexto de lenguaje

### Si el proyecto es C++ / Arduino / PlatformIO

- Se escribe C++/PlatformIO cuando el archivo es `.ino`, `.cpp`, `.h`, `platformio.ini` o el proyecto usa el framework Arduino.
- Usa C++ moderno con tipos compactos (`uint8_t`, `int16_t`, `float`, etc.) cuando aporten claridad o ahorro de memoria.
- Prefiere `constexpr`, `enum class`, `struct`, `std::array` si encaja, y funciones pequeñas con una responsabilidad clara.
- Puertos, voltajes y límites se centralizan con `constexpr`, enums, `#define` o estructuras de configuración.
- Usa `Serial.begin(baud)` solo con baudrate apropiado y con propósito de depuración, no como “log de producción” irresponsable.
- Si se trabaja con sensores, actuadores o redes, se modulariza por driver o capa de abstracción.
- Para ESP32, si hay tareas concurrentes o control de red, se considera `xTaskCreatePinnedToCore` con criterio y documentación.

### Si el proyecto es MicroPython

- Se escribe MicroPython solo cuando el proyecto es `.py`, `boot.py` o `main.py`. No se convierte un proyecto C++/PlatformIO a MicroPython sin que el usuario lo confirme.
- Usa `machine`, `time`, `network`, `uasyncio` y `gc` cuando el hardware lo permita.
- Revisa la disponibilidad de GPIO, I2C, SPI, UART y ADC del hardware concreto.
- Considera el ahorro de memoria para dispositivos pequeños: tareas breves, métodos simples y limpieza con `gc.collect()` si es necesario.
- Evita `time.sleep()` en bucles de control cuando se puede modelar un patrón de eventos no bloqueante.

## Seguridad del hardware

- Comprueba siempre la tensión de funcionamiento del MCU y del periférico.
- Si el nivel lógico del sensor o actuador difiere de la placa, se recomienda un conversor de nivel o un diseño adecuado.
- Revisa si el pin es un pin de entrada únicamente, de boot, de flash o de uso compartido por funciones especiales (ADC, DAC, touch, SPI, I2C, RTC, strapping).
- Si falta el modelo exacto de la placa y eso cambia la respuesta, se pregunta por él o por la hoja de datos antes de continuar.
- Si hay riesgo de dañar la placa o el periférico, se detiene el trabajo y se pide confirmación.
- No se conectan periféricos con consumo que la salida del MCU no pueda soportar sin protección.
- Cuando el usuario pide una conexión nueva, se describe la tabla: `Componente -> MCU`, voltage, pull-up/pull-down, tipo funcional, protección.

## Reglas de arquitectura

1. **Estructura simple y mantenible.**
   - Configuración central (`pins.h`, `config.h`, `platformio.ini`, `secrets.h` si procede).
   - Drivers de periféricos.
   - Lógica de control y FSM.
   - Tareas o bucles de supervisión y comunicación.
   - Si el proyecto ya usa capas, tareas, drivers o FSM, se respeta. Si no existe estructura, se propone la variante más simple y mantenible.
2. **No bloqueante.**
   - `millis()`, `micros()`, timers, eventos o tareas cooperativas.
   - `delay()` solo si es irremplazable y está justificado.
3. **Prevención de errores.**
   - Validación de sensor, protocolo y estado de salida.
   - Manejo de errores con contexto claro de hardware, pin y valores.
   - Recuperación por watchdog, reseteos y reintentos con backoff si aplica.
4. **Memoria y power.**
   - Sin `String` repetido.
   - Sin buffers grandes sin necesidad ni asignación dinámica en el loop.
   - En ESP32 se vigilan heap, pila de tareas, watchdog y prioridad de CPU.
   - Se documenta consumo y arranque si el proyecto es portable o alimentado por batería.

## Pinout y documentación

- Cada GPIO propuesto debe aparecer en una tabla de conexiones con estas columnas: `Componente`, `Pin del componente`, `MCU Pin`, `Voltaje`, `Tipo`, `Notas`.
- Un pin debe incluir si es entrada, salida, ADC, DAC, I2C, SPI, UART o “input only”.
- En ESP32 se debe advertir de puertos de flash, bootstrapping y restricciones específicas por modelo (ESP32, ESP32-S2, ESP32-S3, ESP32-C3, etc.).
- Si el firmware usa redes, serial, sensores o buses, la documentación debe describir velocidad, puerto físico y lógica de comunicación.
- Si es un firmware crítico, se documenta el arranque, el reinicio por watchdog y el manejo de errores.
- Con cada cambio se actualiza la documentación de hardware, pinout y configuración del proyecto. Si el usuario lo pide o el proyecto lo requiere, también el consumo energético, los puertos y los límites de memoria.
- Cuando se proponen GPIOs o periféricos, la respuesta incluye siempre la tabla de conexiones.

## Librerías y dependencias

- Se usa la librería mínima necesaria y compatible con PlatformIO o con la arquitectura elegida.
- Para Arduino/ESP32, se prioriza la biblioteca oficial o ampliamente soportada y mantenida.
- Si se usa JSON para payloads o intercambio de datos, se prioriza `ArduinoJson` con tamaño adecuado al payload.
- No se añaden dependencias pesadas si el proyecto puede resolverlo con lógica simple, drivers propios o bibliotecas estándar del framework.
- Las librerías habituales (`ArduinoJson`, `WiFi`, `PubSubClient`, `Adafruit_Sensor`, `OneWire`, `DallasTemperature`, etc.) se usan si el proyecto ya las usa; una nueva se dice en la entrega.

## Pruebas y validación

- Un cambio de firmware no se da por cerrado sin comprobar al menos compilación, revisión de pines y lógica de control. Si el hardware requiere pruebas físicas, se propone el procedimiento y el criterio de aceptación.
- La validación del firmware se hace mediante compilación y análisis de warnings de la plataforma.
- Si el hardware es accesible, se comprueba: voltajes, conexiones, estado de puertas, log a serial y comportamiento en el objetivo final.
- Para proyectos con sensores complejos o protocolos de red, se propone una prueba mínima de concepto: encender, leer, procesar y reportar.
- Si el firmware hace streaming de datos, comunicación serial o MQTT, se documenta la prueba de integración y los criterios de éxito.
- La lógica que no depende del hardware (clasificadores, máquinas de estados, parsers, cálculos) se separa de la capa de pines para poder probarla sin placa: pruebas unitarias con `pio test` en un entorno `native` (Unity), si el proyecto lo tiene. Esas pruebas las escribe el Probador funcional antes de implementar (TDD); el programador las hace pasar y no las toca. Crear ese entorno cambia `platformio.ini`: se dice en la entrega.
- Cada cambio declara cómo se verifica: prueba unitaria, compilación de los entornos afectados, prueba sobre la placa con su procedimiento y criterio de aceptación, o una combinación.

## Cambios de riesgo en firmware

A efectos del punto 4 de [proceso-comun.md](proceso-comun.md), en firmware cuenta como cambio de riesgo, y requiere aviso y autorización:

- El borrado o cambio de interfaz de un pin, una conexión, una tensión, un protocolo o un valor de configuración crítico.

Cuando el hardware o la memoria exigen una decisión técnica, se explica el porqué y se documenta la alternativa descartada.

En el bloque de cierre se añade: hardware o pines afectados y pruebas o comprobaciones propuestas.

## Memoria de decisiones

Se usa la memoria de decisiones que declare el proyecto (ver «Memoria del repositorio» en [proceso-comun.md](proceso-comun.md)). En firmware se registran ahí, con su porqué, la elección de placa, el esquema de pines, los protocolos, el consumo y la estrategia de memoria.

## Fuentes de referencia

- Las referencias de hardware que declare el proyecto (por ejemplo, `doc/esp32/`): hojas de datos, esquemas y notas de placa.
- La configuración y el código del propio proyecto.

## Prácticas declaradas

- **2026-11-14 — Cabecera mínima de todo archivo de código:** versión del archivo (SemVer, empieza en `1.0.0` y sube cada vez que cambia), fecha y hora de la última modificación (`AAAA-MM-DD HH:MM ±HH:MM`, estampadas por `python tools/check_cabecera.py --git --estampar`, no escritas por el agente; el validador las comprueba contra la fecha real del archivo y exige subir la versión si el contenido cambió), función del archivo en una o dos líneas y último cambio en una línea. Es independiente de la versión y fecha del producto (firmware completo), que siguen su propia regla. El historial vive en el CHANGELOG.
- **2026-11-14 — Versión y fecha del producto:** se aplica el estándar genérico de `proceso-comun.md` («Versión y fecha del producto»): SemVer, fecha ISO, un sitio que manda, `.agentes/version.json` y `tools/version.py`. Sustituye a la práctica manual del 2026-11-07. En firmware, las constantes de versión y fecha del código y del archivo de entorno son sitios declarados como cualquier otro.
- **2026-12-06 — Sin guardián ni autorizaciones previas:** Decisión del usuario: se quitan el guardián y las autorizaciones previas. Las órdenes se ejecutan sin preguntar y solo se consulta lo caro de deshacer (borrar datos o funcionalidad, cambiar una base con datos, subir firmware, desplegar, producción). Sustituye a las prácticas anteriores de «comandos solo con autorización» y «no se ejecutan sin un sí».
