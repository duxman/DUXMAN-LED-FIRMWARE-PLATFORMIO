# Documento funcional: DUXMAN LED

- **Estado:** borrador
- **Fecha:** 2026-11-29
- **Versión documentada:** 1.0.0-beta1 (commit `b36faff`)
- **Fuentes:** código de `firmware/src/` (commit `b36faff`), `doc/diseno/firmware-duxman-led.md` (inventario del Ingeniero inverso), `README.md`, `docs/wiki/`, `doc/analisis/2026-11-28-efectos-y-gpio.md` (cambios pendientes), `doc/decisiones-arquitectura.md`. El informe de pruebas funcionales (`doc/pruebas/`) no existe todavía: lo probado se apoya en la memoria del proyecto (`docs/MEMORIA_PROYECTO.md`, pruebas de 2026-11-07 y 2026-11-08) y en `tools/test-api.py`.
- **Cubre:** estado actual del firmware. No hay documento de tareas; las mejoras del análisis de 2026-11-28 no están construidas y no se describen como hechas.

## 1. Para qué sirve

DUXMAN LED es un controlador autónomo para tiras de luces LED direccionables. Corre en una placa ESP32 y no necesita nube ni aplicación propia: se configura desde el navegador de cualquier dispositivo o por la API. Puede reaccionar a la música con un micrófono conectado a la placa, o mostrar la imagen que le envía otro programa (LedFx) o un nodo DUXMAN.

Para quién: personas que montan iluminación para sí mismas o para otros, y quien integra la placa en un sistema domótico o de espectáculo.

Estado probado: la única placa probada en hardware es la ESP32 DevKit (`esp32dev`). Las placas ESP32-C3 SuperMini y ESP32-S3 compilan, pero no se han probado en placa.

## 2. Qué hace y qué no hace

**Sí hace:**
- 22 efectos: 13 visuales y 9 que reaccionan al audio. Lista en la sección 4 de `doc/tecnica/diseno-duxman-led.md`.
- Brillo, color, velocidad y número de secciones del efecto. Transición entre efectos: `fade` o `wipe`, de 0 a 1500 ms.
- Hasta 4 salidas LED. Cada una tiene pin, número de LEDs (1 a 1500), tipo de tira y orden de color.
- Perfiles de hardware: integrados (uno por defecto y uno para el controlador Gledopto GL-C-017WL-D) y hasta 8 de usuario. Se aplican sin reiniciar.
- Paletas de color integradas y de usuario.
- Secuencia de efectos con duración por efecto, y efecto de arranque.
- Límite de corriente por software (ver regla R3 en la sección 5).
- Streaming de entrada por DDP (puerto 4048) y E1.31 (puerto 5568) desde LedFx.
- Sincronización entre nodos DUXMAN (modo clúster).
- Interfaz web embebida y API HTTP `/api/v1` con descripción OpenAPI. Mismas órdenes por puerto Serie.
- Métricas de render: FPS, tiempo por frame, memoria libre.

**No hace:**
- No tiene nube, cuentas de usuario ni aplicación propia.
- No se actualiza por Wi-Fi (sin OTA). La actualización es por USB.
- No tiene FFT. El «espectro» de los efectos de audio son bandas de nivel, no un análisis de frecuencias. Ver la sección 10.
- No corrige la caída de tensión ni baja el brillo según la escena real. El límite de corriente es una escala fija (ver regla R3).
- No habla MQTT ni el protocolo nativo de WLED.
- No tiene autenticación en la API (ver sección 7).

## 3. Quién lo usa

- **Usuario final.** Enciende, apaga, cambia el efecto, el brillo y las transiciones desde la web o la API.
- **Integrador.** Define las salidas, los pines, el micrófono y los perfiles. Lo hace por la API o por la web de configuración.
- **Mantenedor.** Compila el firmware, lo sube por USB, consulta `/api/v1/metrics` y ejecuta las pruebas de API.
- **Emisor de streaming.** LedFx u otro nodo DUXMAN envía imágenes por DDP o E1.31 (modo cliente) o de sincronía de clúster.

## 4. Qué se puede hacer

**Cambiar el efecto con transición.** Un usuario fija `effectTransitionMs` a 1000 y elige otro efecto. La tira mezcla el efecto anterior con el nuevo durante 1 segundo. Si `effectTransitionMs` es 0, el cambio es directo. Si el efecto pedido no existe, la placa usa el efecto fijo.

**Ver un efecto con música.** Con el micrófono I2S conectado y activado, un efecto de audio sigue el volumen. Sin micrófono, el nivel de audio es 0 y el efecto queda en su estado de silencio.

**Recibir imagen de LedFx.** La placa pasa a modo cliente (`role: client`, `inputProtocol: ddp` o `e131`). Mientras llegan datos, la placa deja de usar su micrófono y sus efectos y muestra solo la imagen recibida. Si el emisor deja de enviar, la placa vuelve a su comportamiento local. Modo servidor: el micrófono y los efectos siguen activos.

**Configurar las salidas.** Un integrador envía `PATCH /api/v1/config/gpio` con las salidas. Si todo es válido, responde `ok: true`. Si algo no es válido, responde HTTP 400 con un código, por ejemplo `invalid_pin_output_0`, y no cambia nada de esa sección.

**Ejemplo de error de brillo.** `PATCH /api/v1/state` con `brightness: 500` responde HTTP 400 con `invalid_parameter`. Ningún otro campo de esa petición se aplica.

**Guardar un perfil de hardware.** `POST /api/v1/profiles/save` guarda la configuración de red, salidas, micrófono y general como perfil de usuario (hasta 8). `POST /api/v1/profiles/apply` lo aplica sin reiniciar.

**Secuencia de efectos.** `POST /api/v1/effects/sequence/add` con `{"durationSec":30}` añade el efecto actual a la secuencia.

## 5. Reglas de negocio explicadas

**R1. Brillo.** Va de 0 a 255. Se aplica dentro de cada efecto. Ejemplo: con brillo 128, un color rojo `FF0000` sale a la mitad de intensidad.

**R2. Transiciones.** Duración de 0 a 1500 ms. Estilo `fade` (mezcla de colores) o `wipe` (un color barre la tira). Ejemplo: con `wipe` de 1000 ms y 60 LEDs, la mitad de la tira cambia en 500 ms.

**R3. Límite de corriente (escala fija).** Si está activado, la placa calcula una escala una sola vez al configurar. Fórmula: `límite de corriente total ÷ (número de LEDs × mA por LED)`, con un valor entre 0,02 y 1.
- Ejemplo 1: 2000 mA, 60 LEDs y 20 mA por LED. Son 1200 mA como máximo: la escala es 1 y no se limita nada.
- Ejemplo 2: 2000 mA, 120 LEDs y 20 mA por LED. Son 2400 mA: la escala es 0,83 y todos los colores se reducen a ese porcentaje.
La escala supone que todos los LEDs están al blanco total. No mira la escena que se ve. Es una protección de software, no sustituye a un fusible.

**R4. Número de salidas y LEDs.** De 1 a 4 salidas. De 1 a 1500 LEDs por salida. Un pin de `-1` significa salida sin pin (desactivada). Ejemplo: una tira de 300 LEDs en una salida es válida; 1501 LEDs no.

**R5. Errores al guardar.** Si una sección de la configuración no es válida, se rechaza la petición entera. No se guarda una parte. Ejemplo: `pin: 200` en una salida no se guarda; la sección gpio queda como estaba.

**R6. Valores fuera del rango del tipo.** Hoy, en la configuración de salidas y de red, un número fuera del rango de su tipo se ignora sin error. Ejemplo: `pin: 200` responde `ok: true, updated: false` y el pin no cambia. Es un comportamiento actual que se conoce y no es el deseado (ver la sección 10).

**R7. Al arrancar.** Si una sección de `/config.json` no es válida, esa sección vuelve entera a sus valores por defecto y la placa avisa por el puerto Serie. Ejemplo: una salida inválida hace que las cuatro salidas vuelvan a los valores por defecto. Un perfil de usuario no válido se descarta. Si era el perfil de arranque, arranca el perfil por defecto. Este comportamiento es el que el usuario quiere mantener.

**R8. Efectos de audio y brillo.** En los efectos de audio, el color se multiplica por una ganancia que depende del volumen. Hoy esa ganancia puede llegar a 2,4 veces el brillo elegido, así que el resultado puede superar el brillo ajustado. Es un comportamiento actual que está en revisión (sección 10).

**R9. Efecto desconocido.** Un nombre de efecto que no existe se trata como el efecto fijo.

## 6. Qué datos maneja

**Entran:**
- Órdenes HTTP o Serie en formato JSON.
- Frames de streaming DDP o E1.31 (3 bytes por píxel).
- Audio del micrófono I2S (solo se usa el nivel de volumen y los golpes).

**Se guardan en la placa** (memoria LittleFS, escritura diferida para no gastar la memoria flash):

| Archivo | Qué guarda |
|---|---|
| `/config.json` | Red, salidas LED, micrófono, general y sincronización. Incluye la contraseña Wi-Fi. |
| `/state.json` | Estado visual: encendido, brillo, efecto, velocidad, colores. |
| `/profiles.json` | Perfiles de usuario (hasta 8). |
| `/startup-profile.json` | Perfil que se aplica al arrancar. |
| `/effects-persistence.json` | Efecto de arranque y secuencia. |
| `/user-palettes.json` | Paletas de color de usuario. |

Los datos no caducan. Permanecen hasta que el usuario los cambia o borra. No hay copia de seguridad automática: se hace exportando `GET /api/v1/config/all`.

## 7. Quién puede hacer qué y cómo se protege

- **No hay usuarios ni roles.** Cualquiera que llegue a la API en la red de la placa puede leer y cambiar cualquier ajuste.
- **La contraseña Wi-Fi se devuelve en claro** por `GET /api/v1/config/network`. Es decisión del usuario (2026-11-28, ver `doc/decisiones-arquitectura.md`).
- **No hay sesiones ni inicio de sesión.** Por Serie solo puede escribir quien tenga el cable USB.
- **No hay límite de peticiones.** Un cliente puede enviar órdenes en bucle.
- **Protección ante bloqueos:** un reinicio automático si el firmware se queda parado más de 5 segundos.
- **Registro:** la placa escribe trazas por el puerto Serie. No se guarda quién cambió qué.
- **Validación:** las órdenes se validan antes de aplicarse (sección 5, R5).

Recomendación práctica: usar la placa en una red de confianza.

## 8. Casos especiales y límites

- **Pin no válido o fuera de rango:** ver R5 y R6.
- **Configuración inválida tras una actualización:** la sección vuelve a sus valores por defecto al arrancar (R7). Una tira que funcionaba puede apagarse. El aviso solo sale por Serie.
- **Cambiar el pin mientras llega streaming:** puede dar una imagen incorrecta. No se ha probado.
- **Cambiar la configuración de salidas durante una transición:** puede leer datos fuera de su sitio. Riesgo conocido; no está resuelto.
- **Streaming de LedFx con la placa en modo servidor:** el streaming no se recibe. La placa es emisor, no receptor.
- **Perfil integrado Gledopto:** se ofrece en todas las placas, aunque solo tiene sentido en ESP32 clásico.

## 9. Preguntas frecuentes

**¿Qué placas están soportadas?** Para uso real, la ESP32 DevKit. La ESP32-C3 SuperMini y la ESP32-S3 compilan, pero no se han probado en placa.

**¿Cuántas tiras puedo conectar?** Hasta 4 salidas, cada una con hasta 1500 LEDs.

**¿El «espectro» de audio es un analizador de frecuencias?** No. Son tres bandas de volumen (graves, medios y agudos), no una transformada de Fourier. La FFT no está implementada ni prevista.

**¿Puedo usar LedFx?** Sí. Con DDP o E1.31 en modo cliente. Ver la sección 4.

**¿Se actualiza por Wi-Fi?** No. Solo por USB.

**¿Hay copia de seguridad?** No automática. Se exporta con `GET /api/v1/config/all`.

**¿Por qué no se guardó mi cambio de pin?** Porque no era válido (R5). Consulta la respuesta de la API para ver el código de error.

**¿Por qué se apagó una salida tras actualizar?** Porque la configuración guardada no era válida y volvió a los valores por defecto (R7). Lo indica el puerto Serie.

## 10. Limitaciones conocidas

- **Sin FFT, ni implementada ni prevista.** El espectro de los efectos de audio son bandas de nivel. Pendiente: el README y `docs/wiki/` lo describen como FFT. Su corrección es el requisito RF-32 del análisis, que implementa `/express`.
- **Estela de los efectos visuales.** Gradient Meteor, Scanning Pulse y Triple Chase no mantienen la estela entre frames. La cola de Gradient Meteor se dibuja en cada frame.
- **Suma de color saturada mal.** Sumar 200 y 100 en un canal da 44 en lugar de 255. Afecta a Gradient Meteor y Scanning Pulse. Sin pruebas automáticas.
- **Desplazamiento de la luz en `blur`.** La luz se corre hacia índices menores de la tira.
- **Brillo de audio superior al elegido.** Ver R8.
- **Brillo en transiciones.** Con el límite de corriente activo, el brillo baja durante la transición y salta al final.
- **Audio Spectrum con 4 salidas.** En el modo A, la cuarta salida no se dibuja.
- **Sin corrección de gamma.** Los colores bajos no se ajustan a la percepción del ojo.
- **Límite de corriente fijo.** Ver R3. No se adapta a la escena.
- **Validación de pines incompleta.** Un valor fuera de rango se ignora (R6). No se detectan choques entre la salida LED y el micrófono. No se avisa de pines de arranque.
- **Errores de Serie.** Por el puerto Serie, `PATCH /state` no devuelve errores de validación.
- **Sin pruebas automáticas internas.** Solo existen las pruebas de API contra la placa (`tools/test-api.py`).
- **Solo ESP32 DevKit probada en placa.** C3 y S3 no se han probado.
- **Cambio de configuración durante el streaming.** Puede dar una imagen incorrecta (sección 8).

## 11. Glosario

- **API:** interfaz de programación. Aquí, las órdenes HTTP en `/api/v1`.
- **Clúster:** varias placas DUXMAN que comparten efecto y reloj.
- **DDP y E1.31 (sACN):** protocolos que envían imágenes de píxeles por red.
- **Efecto de audio:** efecto que cambia con el volumen del micrófono.
- **FFT:** análisis de frecuencias. No implementado.
- **Gamma:** corrección de la curva de brillo para la percepción del ojo. No aplicada.
- **I2S:** conexión digital para el micrófono.
- **LedFx:** programa externo que envía audio y efectos a las tiras.
- **LittleFS:** sistema de archivos de la memoria flash de la placa.
- **Perfil:** conjunto guardado de salidas, red, micrófono y general.
- **Salida:** una tira LED conectada a un pin.
- **Streaming:** imágenes que llegan en tiempo real desde otro programa.
- **Transición:** cambio suave entre dos efectos.

## 12. Trazabilidad

| Sección | Funcionalidades y reglas (diseño) | Casos de prueba que la respaldan |
|---|---|---|
| 1. Para qué sirve | F-1, F-15 | Memoria 2026-11-08 (ESP32 DevKit a 62 FPS) |
| 2. Qué hace y qué no hace | F-2 a F-17 | `tools/test-api.py` (38 pruebas, 38/38 en placa el 2026-11-08) |
| 3. Quién lo usa | M-14, M-17 | Sin caso propio |
| 4. Qué se puede hacer | F-3, F-9, F-10, F-13, F-14, F-17 | `tools/test-api.py` (pruebas de `/state`, `/profiles`, `/effects`) |
| 5. Reglas de negocio | R-1 a R-22 (R-14, R-7, R-19, R-21 para R5 a R7) | Parcial: R-7 y R-10 sin prueba propia |
| 6. Qué datos maneja | Flujo 4, `StorageService` | Memoria 2026-11-07 (migración de configuración) |
| 7. Quién puede hacer qué | Z-15, Z-12 | Sin caso propio |
| 8. Casos especiales | Z-5, Z-9, Z-11 | Sin caso propio |
| 9. Preguntas frecuentes | Discrepancias de la sección 2 y 10 de `doc/tecnica/diseno-duxman-led.md` | Sin caso propio |
| 10. Limitaciones conocidas | Z-1 a Z-5, Z-8, Z-9, Z-11, Z-14, Z-18 | Sin caso propio (C-1 a C-16 propuestas, no ejecutadas) |
| 11. Glosario | No aplica | No aplica |

## 13. Cambios

| Fecha | Versión documentada | Cambio |
|---|---|---|
| 2026-11-29 | 1.0.0-beta1 (`b36faff`) | Creación del documento. FFT descrita como no implementada y no prevista (decisión del usuario, 2026-11-29). |
