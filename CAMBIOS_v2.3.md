# Cambios
- El avatar queda visible en reposo durante la sesión (también al silenciar); oculto/visible desde la app o la notificación.
- Render a ~20 FPS en reposo y ~30 FPS al hablar.
- El búfer de audio interno ya no incluye la voz de HGDoll mientras habla.
- Rotación: se reutiliza el VirtualDisplay (Android 14+ no permite crear otro en la misma sesión).

Verificado aquí: 11 pruebas JUnit de lógica, verify_source.py y revisión de sintaxis Kotlin.
No verificado: compilación Android, APK ni pruebas en teléfono.
