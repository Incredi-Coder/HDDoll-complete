# HGDoll Rebuilt — Proyecto Android nativo (v2.2)

> **Aviso honesto sobre el APK:** el entorno donde se reconstruyó este proyecto **no dispone de JDK 17, Gradle ni Android SDK 35**, por lo que **no fue posible compilar ni instalar un archivo `.apk` aquí**. Tampoco se ha probado todavía en un teléfono físico. En su lugar, se entrega el **proyecto Android nativo completo, revisado y listo para compilar**, junto con el modelo 3D real en formato `.glb` y el verificador estático `verify_source.py`.

## Qué incluye esta versión

- **Aplicación Android nativa en Kotlin + Jetpack Compose** (no es una web ni una maqueta).
- **Compatible con Android 12 (API 31) o superior** (`minSdk = 31`, `compileSdk = 35`, `targetSdk = 35`, filtros ABI `arm64-v8a` y `armeabi-v7a` — preparada para **Xiaomi Redmi Note 12 Pro 4G / Android 13 / ARM64**).
- **Modelo 3D real flotante (`hgdoll_avatar.glb`, glTF 2.0 binario)**:
  - Renderizado con **OpenGL ES 3.0** sobre `TextureView` transparente (`TYPE_APPLICATION_OVERLAY`).
  - Ubicado en la **esquina inferior izquierda** mientras HGDoll habla mediante TTS y se oculta suavemente al terminar.
  - Animaciones discretas: respiración, movimiento/asentimiento de cabeza, parpadeo aleatorio, pulso LED en audífonos y **sincronización labial en español** (`UtteranceProgressListener.onRangeStart` + respaldo silábico).
  - Respeta la regla de **Android 12/13+ para toques no confiables**: limita `params.alpha` a `InputManager.maximumObscuringOpacityForTouch` (`0.80`) con `FLAG_NOT_TOUCHABLE` para que los toques pasen directo al juego.
  - Se puede activar/desactivar desde la app o desde la notificación persistente.
  - *Nota:* el archivo `app/src/main/assets/models/hgdoll_avatar.glb` es un **modelo 3D procedural provisional** (reproducible mediante `tools/generate_hgdoll_glb.py`) listo para reemplazarse por un modelo artístico definitivo.
- **Captura nativa de pantalla y audio interno**:
  - `MediaProjection` + `ImageReader` en un `HandlerThread` dedicado (con adaptación al rotar la pantalla).
  - `AudioPlaybackCaptureConfiguration` filtrado exclusivamente a `USAGE_GAME` y `USAGE_MEDIA`. **Nunca abre el micrófono físico ni la cámara, ni usa ASR.**
  - Si un juego bloquea el audio interno, continúa automáticamente solo con análisis visual.
- **Gemini Interactions API (`v1beta/interactions`)**:
  - `store: false`, `Api-Revision: 2026-05-20`, solo HTTPS con validación TLS estándar.
  - Modelos seleccionables: `gemini-helium` (recomendado), `gemini-3.5-flash-lite` y `gemini-3.8-flash`.
  - Redacción de claves API en logs y mensajes de error; manejo de `400/401/403/404/429/5xx` con backoff y `Retry-After`.
- **Personalidad natural y ritmo moderado**:
  - Tono cálido, tranquilo y natural en español mexicano (sin exageraciones robóticas ni excesiva euforia).
  - Intervalo mínimo de **15 segundos** entre comentarios normales (ajustable de `15 s` a `45 s`).
  - Responde `[SILENCIO]` cuando no hay nada interesante o durante diálogos/cinemáticas relevantes.
- **Privacidad y seguridad**:
  - Clave API cifrada con **AES-256-GCM en Android Keystore**.
  - Sin almacenamiento en disco de capturas ni fragmentos de audio (solo en memoria RAM temporal que se limpia al detener).
  - Respaldo automático desactivado (`allowBackup="false"`).

## Requisitos para compilar el APK

- **Android Studio** reciente (Ladybug/Meerkat o superior).
- **JDK 17**.
- **Android SDK 35** y **Build Tools 35.0.0**.
- Conexión a internet para descargar dependencias Maven (Compose, OkHttp, JUnit) y Gradle 8.11.1.

## Cómo generar el APK instalable

1. Descomprime `HGDoll_Rebuilt_Android.zip`.
2. Abre la carpeta **`HGDoll_Rebuilt`** en Android Studio.
3. Espera a que Gradle sincronice automáticamente (usa AGP `8.9.0`, Gradle `8.11.1` y Kotlin `2.0.21`).
   - *Si prefieres terminal:* ejecuta `gradle wrapper --gradle-version 8.11.1` dentro de `HGDoll_Rebuilt` y luego `./gradlew assembleDebug` (o `./gradlew test` para correr las pruebas unitarias).
4. En Android Studio selecciona **Build > Build Bundle(s) / APK(s) > Build APK(s)**.
5. El APK debug se genera en:
   `HGDoll_Rebuilt/app/build/outputs/apk/debug/app-debug.apk`
6. Transfiere el `.apk` a tu Xiaomi Redmi Note 12 Pro 4G e instálalo (permite instalar apps de origen desconocido para tu gestor de archivos).

## Configuración en el Redmi Note 12 Pro 4G (MIUI / HyperOS, Android 13)

1. Abre **HGDoll Rebuilt**.
2. Pega tu **clave API de Gemini** y pulsa **Guardar cifrada**.
3. Pulsa **Permitir** en la tarjeta de *Modelo 3D flotante* para conceder **Mostrar sobre otras apps** (`SYSTEM_ALERT_WINDOW`).
4. Pulsa **Probar voz y avatar 3D** para comprobar la voz en español mexicano y ver el modelo 3D aparecer en la esquina inferior izquierda.
5. (Recomendado en Xiaomi) Ve a **Ajustes > Apps > HGDoll Rebuilt > Ahorro de batería** y elige **Sin restricciones** para evitar que MIUI cierre el servicio en segundo plano mientras juegas.
6. Pulsa **Iniciar**, concede `RECORD_AUDIO` (necesario en Android para capturar audio interno de juegos; **no** usa el micrófono físico), notificaciones y el permiso de compartir pantalla.
7. Cambia a tu juego. La notificación persistente te permite **Silenciar**, **Ocultar 3D** o **Detener** al instante.

## Cómo reemplazar el modelo 3D provisional

Coloca tu archivo definitivo glTF 2.0 binario en:
`HGDoll_Rebuilt/app/src/main/assets/models/hgdoll_avatar.glb`

Si conservas los nombres de nodos `torso`, `head`, `eyelid_l`, `eyelid_r`, `mouth_lower`, `mouth_inner`, `mouth_upper`, `brow_l`, `brow_r` y `hair_ponytail`, las animaciones de respiración, cabeza, parpadeo y sincronización labial seguirán funcionando automáticamente.

## Verificación estática local

Desde la carpeta `HGDoll_Rebuilt`, puedes ejecutar en cualquier equipo con Python 3:

```bash
python3 verify_source.py
```

Para regenerar el archivo 3D provisional `.glb`:

```bash
python3 tools/generate_hgdoll_glb.py
```
