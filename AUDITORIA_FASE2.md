# Auditoría Profunda — Segunda Fase (HGDoll Rebuilt v2.2)

Este informe documenta los hallazgos reales detectados al auditar línea por línea el proyecto completo, las correcciones aplicadas y las comprobaciones que **no pudieron ejecutarse en este entorno**.

## 1. Errores críticos y medios encontrados y corregidos

1. **[3D / GLB — CRÍTICO] Caras invertidas (winding horario) en `headset_band_mesh`, `headset_led_l_mesh` y `headset_led_r_mesh`:**
   - La auditoría matemática detectó **1,080 triángulos invertidos** (100% de la diadema y los dos anillos LED cian). Al tener `GL_CULL_FACE` activo en OpenGL ES 3.0, esas piezas se habrían renderizado invisibles o al revés en un teléfono real.
   - **Corrección:** se añadió `ensure_ccw_winding()` en `tools/generate_hgdoll_glb.py`, se regeneró `hgdoll_avatar.glb` y se añadió validación permanente de normales, índices y orientación CCW en `verify_source.py`. Resultado verificado: **`0` normales inválidas, `0` índices fuera de rango, `0` triángulos invertidos**.

2. **[Rendimiento / Batería — CRÍTICO] Compresión JPEG en cada fotograma del juego (`ImageReader`):**
   - `OnImageAvailableListener` creaba bitmaps `ARGB_8888`, los escalaba y comprimía a JPEG en **cada frame renderizado (30–60 FPS)** aunque el análisis solo corre cada `>= 15 s` (~600–1,200 MB/s de presión de memoria y sobrecalentamiento en un Redmi Note 12 Pro 4G).
   - **Corrección:** throttling estricto (`MIN_FRAME_CAPTURE_INTERVAL_MS = 2_500L`, `0` capturas cuando está silenciada), validación defensiva de `rowStride`/`pixelStride`/`buffer.remaining()` con `rewind()`, reciclado seguro en bloques `try/finally` y reutilización de `jpegOutputStream`.

3. **[3D / Gráficos — ALTO] Normales distorsionadas por escala no uniforme:**
   - Los párpados (`eyelid_l`/`eyelid_r`) y la boca (`mouth_inner`/`mouth_lower`) usan escala no uniforme al parpadear y hablar; `mat3(uModel) * aNormal` deformaba el sombreado.
   - **Corrección:** cálculo de matriz normal 3×3 inversa-transpuesta por cofactores (`uNormalMatrix`) en `AvatarSceneRenderer.kt` y pools de matrices preasignadas (**cero asignaciones heap por fotograma**).

4. **[3D / Estabilidad — ALTO] Limpieza de frame y tamaño ajustable:**
   - Al despertar tras un silencio largo no se reiniciaba `lastFrameMs` y podía quedar un fotograma residual antes de dormir el hilo GL.
   - **Corrección:** `resetFrameClock()` al reanudar, limpieza transparente antes de aparcar el hilo, protección frente a revocación en vivo de `SYSTEM_ALERT_WINDOW`/`BadTokenException` y nuevo control deslizante de **tamaño del avatar 3D (`84..156 dp`)** en vivo en `MainActivity.kt` y `FloatingAvatarController.kt`.

5. **[Concurrencia / Red — ALTO] Solicitud HTTPS pendiente tras pulsar Detener y pérdida de conexión:**
   - Detener el servicio no cancelaba la llamada HTTP en curso hacia Gemini; tampoco había detección de pérdida de red (`offline`).
   - **Corrección:** `aiClient.cancelAll()` (cancela el dispatcher y limpia el pool TLS al instante), permiso normal `ACCESS_NETWORK_STATE` e `isNetworkAvailable()` con estado `SIN RED` y reanudación automática al recuperar conectividad.

6. **[Voz / Cadencia — MEDIO] Silencio falso si `TextToSpeech.speak()` fallaba + colisión de `utteranceId`:**
   - Se actualizaba `lastSpokenAtMs` y el historial antes de confirmar que `engine.speak()` devolvía `SUCCESS`; los IDs usaban `currentTimeMillis()`.
   - **Corrección:** confirmación de `speak() == SUCCESS` antes de avanzar el cooldown/historial, contador `AtomicLong` para IDs únicos, protección para que la prueba de voz no corte un comentario en vivo y consulta a Gemini únicamente cuando ya venció el intervalo completo (`>= 15 s`).

7. **[Personalidad / Política — MEDIO] Filtro de frases robóticas y limpieza de `CommentPolicy`:**
   - Se eliminó una entrada duplicada en `STOP_WORDS`, se amplió el historial reciente a 8 comentarios y se añadió `GENERIC_FILLER_PHRASES` para bloquear clichés de asistente como `"se observa que"` o `"como inteligencia artificial"`.

## 2. Estado real del modelo 3D

`app/src/main/assets/models/hgdoll_avatar.glb` es un **modelo 3D real glTF 2.0 binario**, **provisional y procedural** (35 nodos, 32 mallas, 8,224 triángulos, 13 materiales PBR, animaciones `Idle` y `Talk`, `194,928 bytes`). Está listo para reemplazarse por un modelo definitivo de artista conservando los nombres de nodos documentados en `NOTAS_TECNICAS.md`.

## 3. Pruebas ejecutadas vs. pendientes (honestidad total)

### Ejecutadas y aprobadas en este entorno
- `python3 HGDoll_Rebuilt/verify_source.py`:
  - `minSdk = 31`, `SYSTEM_ALERT_WINDOW`, `ACCESS_NETWORK_STATE`, `RECORD_AUDIO`, `FOREGROUND_SERVICE_MEDIA_PROJECTION`, OpenGL ES 3.0.
  - Cero `MediaRecorder.AudioSource.MIC`, cero `SpeechRecognizer`, cero `trustAllCerts`, `store: false`, `cancelAll()` conectado, throttling de 2.5 s, `uNormalMatrix`, `maximumObscuringOpacityForTouch`, `setSizeDp()`.
  - 11 archivos XML válidos.
  - 17 archivos Kotlin con delimitadores balanceados.
  - Auditoría matemática del `.glb`: **`0` normales inválidas, `0` índices fuera de rango, `0` triángulos invertidos**.
- `unzip -t HGDoll_Rebuilt_Android.zip`: integridad del archivo ZIP comprobada sin errores y cero archivos vacíos.

### Pendientes (NO ejecutadas por falta de JDK 17 / Gradle / Android SDK / teléfono)
- Compilación Gradle y generación del APK (`./gradlew assembleDebug` / `Build APK(s)` en Android Studio).
- Ejecución de las pruebas JUnit (`./gradlew test`, incluyendo `skipsGenericRoboticAssistantPhrases`).
- Instalación real en Xiaomi Redmi Note 12 Pro 4G (Android 13, ARM64) y las 12 pruebas de uso real en dispositivo.
- Prueba de estabilidad térmica, memoria RAM y batería de 30 minutos continuos.
- Validación real con clave API de Gemini en red móvil/Wi-Fi y juegos concretos con `AudioPlaybackCapture`.
