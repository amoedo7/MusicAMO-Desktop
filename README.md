# MusicAMO 1.3.2 — DesarrollAMO

Gestor local de descargas MP3 para contenido propio, libre o autorizado.

## Windows x64

Abre installerMusicamo.exe e instala MusicAMO en tu cuenta de Windows. No requiere administrador ni Python instalado. Si quieres evitar instalarlo, usa MusicAMO-1.3.2.exe. La instalacion conserva archivos, listas e historial. El ejecutable no esta firmado digitalmente.

Los datos se guardan en %LOCALAPPDATA%/MusicAMO. Selecciona otra carpeta MP3 si lo deseas. En el primer uso, Actualizar / reparar instala las dependencias faltantes y actualiza yt-dlp desde sus releases oficiales comprobando SHA256. El panel muestra versiones que responden, no garantiza que cada enlace sea descargable.

## Uso
- Pega, arrastra o importa enlaces TXT; descarga el contenido autorizado y elige 128, 192, 256 o 320 kbps (solo nuevas descargas).
- Los MP3 nuevos incluyen metadatos y portada si el origen la ofrece. Los dispositivos antiguos pueden ignorarla.
- Reproduce desde Descargas o Biblioteca MP3, usa pausa, avance y volumen.
- Guarda favoritos y playlists; selecciona una playlist para exportarla a un USB.
- Limpiar duplicados compara SHA256 y mueve las copias exactas a Duplicados-recuperables tras confirmacion; nunca borra automaticamente.
- El historial registra resultados de nuevos trabajos locales.

## Extension Chrome / Edge (experimental)
Pulsa Agregar extension al navegador y elige Chrome o Edge. MusicAMO prepara la carpeta local, abre la pagina de extensiones y copia la ruta. Habilita modo desarrollador y pulsa Cargar descomprimida; pega la ruta. Si ya la cargaste, pulsa Recargar en la ficha MusicAMO. La vinculacion es automatica por dispositivo; no se necesita copiar ningun codigo. La pagina de opciones permite comprobar la conexion. Mantiene el puente local activo al abrir MusicAMO si la extension fue preparada. Usa el icono de la extension o + MusicAMO en YouTube. El boton verde indica que el enlace ya esta en la lista o descargado, y evita agregarlo nuevamente. No solicita cookies, cuentas ni historial general. Solo recibe enlaces YouTube mediante 127.0.0.1 con un token privado generado en el equipo, no incluido en el repositorio. Aun no se distribuye mediante Chrome Web Store.

## Actualizaciones
Al abrir, MusicAMO consulta el ultimo release de amoedo7/MusicAMO-Desktop. Si existe una version superior con instalador y digest SHA256 de GitHub, ofrece descargarla e instalarla tras confirmacion. Hasta que se publique un release, no hay canal remoto disponible. La reparacion de yt-dlp funciona independientemente.

## Linux / macOS / Termux
CLI experimental: bash instalar.sh; bash musicamo.sh --cli --quality 192K. Para GUI en escritorio instala pygame-ce y tkinterdnd2 en el entorno virtual; requiere Tk y plataforma compatible. No se verifico en estos sistemas.

## Desarrollo y dependencias

Los directorios build, .builddeps y los archivos .spec se regeneran con los comandos siguientes. dist conserva solo el ejecutable vigente y el instalador.
python -m unittest -v test_core test_browser_state
python -m pip install pyinstaller==6.19.0
python -m pip install --target .builddeps pygame-ce==2.5.8 tkinterdnd2==0.7.0
python -m PyInstaller --onefile --windowed --paths .builddeps --collect-all pygame --collect-all tkinterdnd2 --add-data "assets;assets" --add-data "extension;extension" --icon assets/icon.ico --name MusicAMO-1.3.2 app.py
python -m PyInstaller --onefile --windowed --add-data "dist/MusicAMO-1.3.2.exe;payload" --icon assets/icon.ico --name installerMusicamo installer.py

Dependencias externas: yt-dlp, FFmpeg, Node.js/Deno; pygame-ce (LGPL), SDL, tkinterdnd2 (MIT). Consulta sus licencias y fuentes oficiales: https://github.com/pygame-community/pygame-ce , https://github.com/Eliav2/tkinterdnd2 , https://github.com/yt-dlp/yt-dlp . Distribucion publica pendiente de revisar obligaciones de redistribucion. Respeta los derechos de autor y condiciones de origen.
