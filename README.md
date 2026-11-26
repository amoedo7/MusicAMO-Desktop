# MusicAMO Desktop

Aplicación independiente de DesarrollAMO para descargar y convertir a MP3 contenido de YouTube propio, libre o autorizado. Sin cuentas ni servidores propios.

## Windows 10/11 x64

Descargá MusicAMO.exe desde Releases, abrilo y pegá un enlace por línea o importá linksmusica.txt. Elegí la carpeta MP3 y pulsá Descargar MP3. En el primer uso instala yt-dlp, FFmpeg/FFprobe y Deno en tu carpeta personal; requiere internet. La biblioteca predeterminada se guarda en %LOCALAPPDATA%/MusicAMO/MP3 y la lista en %LOCALAPPDATA%/MusicAMO/linksmusica.txt. Las descargas de herramientas se verifican con SHA256 publicado por GitHub. El ejecutable no está firmado digitalmente.

## Linux/macOS/Termux (experimental)

Descargá el código, ejecutá bash instalar.sh y luego bash musicamo.sh --cli. En escritorio con Tkinter podés ejecutar bash musicamo.sh sin --cli. Por defecto se usa ~/Music/MusicAMO/linksmusica.txt y ~/Music/MusicAMO/MP3. Para Termux, puede requerirse termux-setup-storage y seleccionar --output ~/storage/music/MusicAMO. Node.js es alternativa a Deno.

## Reproductor y biblioteca

Selecciona un archivo descargado en Descargas o Biblioteca MP3 y pulsa Reproducir. Incluye pausa, avance y volumen. En Linux/macOS, para la interfaz grafica instala pygame-ce en el entorno virtual (pip install pygame-ce). La CLI no necesita pygame. El reproductor de Windows incluye pygame-ce (LGPL), SDL y sus dependencias. Codigo fuente de pygame-ce: https://github.com/pygame-community/pygame-ce/tree/2.5.8 .

## Biblioteca

Se guardan MP3 con el ID de YouTube en el nombre para reconocer archivos existentes, incluso si cambia el título. Si borrás un MP3, se vuelve a descargar al procesar su enlace. No renombres el sufijo [ID]. Las listas y los archivos quedan localmente. No incluye torrents ni música. No utiliza cookies del navegador.

## Código y pruebas

python -m unittest -v test_core
python -m pip install --target .builddeps pygame-ce==2.5.8
python -m PyInstaller --onefile --windowed --paths .builddeps --collect-all pygame --name MusicAMO app.py

Dependencias externas: yt-dlp, FFmpeg, Deno o Node.js. Sus licencias respectivas se aplican. Usar respetando los derechos de autor y las condiciones de los sitios de origen.
