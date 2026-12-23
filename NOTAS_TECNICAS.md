# Notas técnicas — HGDoll Rebuilt v2.2

## 1. Diagnóstico del paquete fuente original (`HGDoll_Rebuilt_Source_completo.md`)

Al auditar los archivos originales y el estado del repositorio se detectaron y corrigieron los siguientes problemas:

1. **`CaptureService.kt` vacío (0 bytes)** en el árbol reconstruido y `MainActivity.kt` ausente. Se implementaron ambos por completo.
2. **`minSdk = 29` en `app/build.gradle.kts`**: el requisito obligatorio es **Android 12 (API 31) o superior**. Se actualizó a **`minSdk = 31`**, `compileSdk = 35`, `targetSdk = 35`, con soporte explícito `arm64-v8a` para Xiaomi Redmi Note 12 Pro 4G (Android 13).
3. **Permiso `SYSTEM_ALERT_WINDOW` faltante** en `AndroidManifest.xml` y ausencia total del sistema de modelo 3D flotante. Se añadió el permiso, la característica OpenGL ES 3.0 y todo el módulo `com.beatnik.hgdoll.avatar`.
4. **Frecuencia mínima de 6 segundos** en el código original (rango `4..12s`). Se corrigió a **`15 segundos` mínimo** (`15..45s`, predeterminado `15s`) mediante `CommentPolicy`, con pausa `[IMPORTANTE]` separada y deduplicación por similitud Jaccard.
5. **Personalidad demasiado efusiva** en el prompt original (exclamaciones repetidas, jerga exagerada como "es fuego" o "obra maestra"). Se migró a `GeminiPersona.SYSTEM_INSTRUCTION` con tono natural, cálido y moderado en español mexicano.
6. **Envío de `thinking_level` fijo y riesgo de `optString("output_text") == "null"`** en `org.json` de Android. Ahora `thinking_level` se define por modelo (`gemini-helium`: `"low"`, `gemini-3.5-flash-lite`: `"minimal"`, `gemini-3.8-flash`: omitido), se añade `store: false`, `Api-Revision: 2026-05-20`, validación segura de JSON nulo y sanitización de claves API en mensajes de error.
7. **API obsoleta `defaultDisplay.getRealMetrics()`** en `CaptureService` original. Reemplazada por `WindowManager.currentWindowMetrics` (API 31+) con reconstrucción automática del `VirtualDisplay` al rotar pantalla (`onConfigurationChanged`).
8. **Falta de control de volumen TTS, silenciamiento temporal, botón de prueba y manejo de estado compartido**. Se implementaron `CaptureState` (StateFlow), `AppPreferences`, volumen TTS ajustable (`20%–100%`), silenciamiento rápido, notificación persistente con acciones (**Silenciar/Reactivar**, **Ocultar 3D/Mostrar 3D**, **Detener**) y prueba local de voz + avatar 3D.
9. **Seguridad de `overlay` en Android 12/13+ (`Untrusted touch`)**: si un `TYPE_APPLICATION_OVERLAY` usa `FLAG_NOT_TOUCHABLE` con opacidad > `0.8`, Android bloquea los toques hacia el juego. `FloatingAvatarController` consulta `InputManager.maximumObscuringOpacityForTouch` y aplica ese tope a `params.alpha` sin doble atenuación en el shader.
10. **Riesgo de saturar el hilo principal** al comprimir capturas JPEG. Se movió `ImageReader` a un `HandlerThread` dedicado (`HGDoll-Capture`) y el audio se mantiene en un buffer circular en RAM (`PcmRingBuffer`) de 5 segundos que se borra al detener el servicio.

## 2. Arquitectura del modelo 3D flotante (`assets/models/hgdoll_avatar.glb`)

Se optó por **OpenGL ES 3.0 nativo + cargador glTF 2.0 binario (`.glb`) propio** sobre `TextureView` con EGL14 transparente, en lugar de Filament, por tres razones técnicas concretas:
- **Peso mínimo del APK**: 0 MB de librerías nativas `.so` extra (Filament añade ~25–35 MB por ABI).
- **Transparencia confiable en MIUI/HyperOS (Redmi Note 12 Pro 4G)**: `TextureView` preserva el canal alfa en ventanas `TYPE_APPLICATION_OVERLAY` sin conflictos de Z-order.
- **Compatibilidad garantizada con Android 12+ SDK**: no depende de firmas nativas variables ni archivos `.ibl` precompilados; además el archivo `hgdoll_avatar.glb` es glTF 2.0 estándar y puede abrirse/editarse en Blender o reemplazarse por un modelo definitivo.

### Nodos animados requeridos si reemplazas `hgdoll_avatar.glb`
- `root` → `torso` (respiración)
- `head` (inclinación, giro y asentimiento al hablar)
- `eyelid_l`, `eyelid_r` (parpadeo aleatorio)
- `mouth_lower`, `mouth_inner`, `mouth_upper` (sincronización labial con `TextToSpeech` `onRangeStart` + respaldo silábico)
- `brow_l`, `brow_r` (micro-expresión sutil al hablar)
- `hair_ponytail` (inercia suave)

### Generación del archivo 3D provisional
`tools/generate_hgdoll_glb.py` genera el busto 3D provisional de forma reproducible (`194,928 bytes`, glTF 2.0 binario con normales suaves, materiales PBR y animaciones `Idle` y `Talk`).

## 3. Verificaciones ejecutadas vs. pendientes en hardware

### Ejecutadas en este entorno
- Generación y validación estructural del binario `hgdoll_avatar.glb` (magic `glTF`, versión `2.0`, chunks `JSON` + `BIN`, nodos y animaciones).
- Verificación estática con `python3 verify_source.py` (permisos, `minSdk = 31`, cero MIC/cámara/ASR, endpoint Gemini, `store: false`, cumplimiento `maximumObscuringOpacityForTouch`, parseo XML de todos los recursos y balance de delimitadores en todos los archivos Kotlin).
- Empaquetado ZIP del proyecto completo (`HGDoll_Rebuilt_Android.zip`).

### NO ejecutadas en este entorno (limitación del contenedor)
- **Compilación Gradle / generación de APK**: este contenedor no incluye JDK 17, Gradle ni Android SDK 35.
- **Pruebas unitarias JUnit (`./gradlew test`)**: escritas en `app/src/test/java/com/beatnik/hgdoll/`, pero no ejecutadas aquí.
- **Instalación y pruebas reales en Xiaomi Redmi Note 12 Pro 4G (Android 13)**: requieren compilar el APK en Android Studio o en una máquina con SDK 35.
