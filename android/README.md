# MusicAMO Android 0.1.0 (desarrollo)

Primera adaptación nativa independiente del ejecutable Windows. ID: com.desarrollamo.musicamo. Android 10+ (API 29), arm64-v8a y x86_64. No requiere Termux.

## Compilar

JDK 17+ (JBR de Android Studio), Android SDK 35, Gradle 8.11.1, Android Gradle Plugin 8.10.1. Configurar ANDROID_HOME y JAVA_HOME; ejecutar desde android: gradle :app:assembleDebug. El APK de prueba se genera en app/build/outputs/apk/debug/app-debug.apk.

## Alcance

- Recepción de videos individuales autorizados vía Compartir > MusicAMO, entrada de enlaces e importación TXT.
- Cola persistente con ID de video normalizado; evita volver a añadir videos ya presentes o descargados.
- Motor youtubedl-android 0.18.1 con yt-dlp, Python y FFmpeg; actualización manual del motor.
- Conversión a MP3, metadatos y miniatura, opciones 128/192/256/320 kbps, almacenamiento MediaStore Music/MusicAMO.
- Biblioteca, favoritos y playlists locales, historial, reproductor con portada y desplazamiento, importación MP3 y exportación mediante selector de carpeta Android.

## Límites y publicación

APK debug exclusivamente de prueba. No se ha instalado ni ejecutado en un dispositivo Android. No se ha comprobado la descarga de YouTube, portadas ni reproducción en Android. Las playlists de YouTube, reproducción robusta en segundo plano, servicio foreground de descargas, limpieza de duplicados por hash, exportación sin duplicados y actualización de la app aún no se han portado. El botón de la extensión Chrome de Windows se sustituye por Compartir de Android. Android y Windows conservan bibliotecas separadas.

Antes de publicar: validar descarga y reproducción de contenido autorizado en dispositivo real; permisos, ciclo de vida, firma de distribución estable y verificación StoreAMO. La biblioteca youtubedl-android tiene licencia GPL-3.0; revisar y cumplir licencias de todas las dependencias, publicar el código correspondiente cuando se distribuya el APK, con avisos y fuentes exigibles. No declarar StoreAMO Verified hasta superar las comprobaciones oficiales. El manifiesto raíz está en estado development, sin enlace de APK ficticio.

Fuentes de dependencias: https://github.com/yausername/youtubedl-android y https://github.com/yt-dlp/yt-dlp .
