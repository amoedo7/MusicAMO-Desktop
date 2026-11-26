"""MusicAMO: local, authorized audio downloads."""
import os, re, sys, shutil, subprocess, tempfile, json, hashlib, urllib.request, zipfile
from pathlib import Path
from urllib.parse import urlsplit, parse_qs, quote

VERSION = "1.3.1"
ROOT = (Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "MusicAMO") if os.name == "nt" else Path.home() / "Music" / "MusicAMO"
LINKS = ROOT / "linksmusica.txt"
DEFAULT_OUTPUT = ROOT / "MP3"
TOOLS = ROOT / "tools"
ID = re.compile(r"^[A-Za-z0-9_-]{11}$")
HOSTS = {"youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com", "youtu.be", "www.youtu.be"}

def normalize(line):
    u = urlsplit(line.strip())
    if u.scheme not in ("https", "http") or u.hostname not in HOSTS or u.username or u.password:
        raise ValueError("Solo enlaces de YouTube validos.")
    q = parse_qs(u.query)
    parts = u.path.strip("/").split("/")
    vid = ""
    if u.hostname in {"youtu.be", "www.youtu.be"}:
        vid = parts[0]
    elif u.path == "/watch":
        vid = q.get("v", [""])[0]
    elif len(parts) == 2 and parts[0] in {"shorts", "live", "embed"}:
        vid = parts[1]
    elif u.path == "/playlist":
        pl = q.get("list", [""])[0]
        if re.fullmatch(r"[A-Za-z0-9_-]{2,128}", pl):
            return "https://www.youtube.com/playlist?list=" + quote(pl)
    if ID.fullmatch(vid):
        return "https://www.youtube.com/watch?v=" + vid
    raise ValueError("Enlace de video o playlist no reconocido.")

def parse_links(text):
    links, invalid = [], []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            u = normalize(line)
            if u not in links:
                links.append(u)
        except (ValueError, UnicodeError):
            invalid.append(line)
    return links, invalid

def ensure_root():
    ROOT.mkdir(parents=True, exist_ok=True)
    DEFAULT_OUTPUT.mkdir(parents=True, exist_ok=True)
    if not LINKS.exists():
        LINKS.touch()

def archive_from_disk(folder):
    folder.mkdir(parents=True, exist_ok=True)
    archive = folder / ".musicamo-archive.txt"
    ids = set()
    for f in folder.glob("*.mp3"):
        m = re.search(r"\[([A-Za-z0-9_-]{11})\]\.mp3$", f.name, re.I)
        if m and f.is_file() and f.stat().st_size > 0:
            ids.add(m.group(1))
    archive.write_text("".join("youtube " + i + "\n" for i in sorted(ids)), encoding="utf-8")
    return archive, ids

def local_tool(name):
    exe = name + (".exe" if os.name == "nt" else "")
    own = TOOLS / exe
    if own.is_file():
        return str(own)
    return shutil.which(name)

def request(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "MusicAMO/1.0", "Accept": "application/vnd.github+json" if "api.github.com" in url else "*/*"}), timeout=60)

def asset(repo, name, dest, log):
    with request("https://api.github.com/repos/" + repo + "/releases/latest") as r:
        data = json.load(r)
    a = next((a for a in data["assets"] if a["name"] == name), None)
    if not a:
        raise RuntimeError("No se encontro el archivo oficial: " + name)
    digest = a.get("digest") or ""
    if not digest.startswith("sha256:"):
        raise RuntimeError("El proveedor no publico SHA256 para " + name)
    log("Descargando " + name + " desde GitHub oficial...")
    h = hashlib.sha256()
    with request(a["browser_download_url"]) as src, dest.open("wb") as out:
        while True:
            chunk = src.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
            out.write(chunk)
    if h.hexdigest() != digest[7:]:
        raise RuntimeError("SHA256 incorrecto: " + name)

def extract_tools(zpath, names):
    with zipfile.ZipFile(zpath) as z:
        for name in names:
            matches = [i for i in z.infolist() if Path(i.filename).name.lower() == name.lower() and not i.is_dir()]
            if len(matches) != 1:
                raise RuntimeError("Archivo inesperado dentro del ZIP: " + name)
            tmp = TOOLS / (name + ".tmp")
            with z.open(matches[0]) as src, tmp.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            tmp.replace(TOOLS / name)

def tool_version(name):
    path = local_tool(name)
    if not path:
        return None
    try:
        opts = {"capture_output": True, "text": True, "encoding": "utf-8", "errors": "replace", "timeout": 35}
        if os.name == "nt":
            opts["creationflags"] = subprocess.CREATE_NO_WINDOW
        r = subprocess.run([path, "-version" if name in ("ffmpeg", "ffprobe") else "--version"], **opts)
        if r.returncode == 0:
            lines = (r.stdout or r.stderr).splitlines()
            if lines:
                line = lines[0]
                return line.split()[2] if name in ("ffmpeg", "ffprobe") else line.strip()
    except (OSError, subprocess.SubprocessError, IndexError):
        pass
    return None

def dependency_status():
    result = {n: tool_version(n) for n in ("yt-dlp", "ffmpeg", "ffprobe")}
    d = tool_version("deno")
    node = None if d else tool_version("node")
    result["JavaScript"] = ("Deno " + d) if d else ("Node " + node) if node else None
    return result

def setup(log, update=False):
    missing = [n for n in ("yt-dlp", "ffmpeg", "ffprobe", "deno") if not tool_version(n)]
    if "deno" in missing and tool_version("node"):
        missing.remove("deno")
    if update and os.name == "nt" and "yt-dlp" not in missing:
        with request("https://api.github.com/repos/yt-dlp/yt-dlp/releases/latest") as r:
            latest = json.load(r)["tag_name"]
        current = tool_version("yt-dlp")
        if current != latest:
            missing.append("yt-dlp")
            log("Actualizando yt-dlp: " + str(current) + " -> " + latest)
        else:
            log("yt-dlp ya esta actualizado: " + latest)
    if not missing:
        log("Dependencias disponibles.")
        return
    if os.name != "nt":
        raise RuntimeError("Faltan: " + ", ".join(missing) + ". Ejecuta instalar.sh o instala las dependencias.")
    import platform
    arch = platform.machine().lower()
    if arch not in {"amd64", "x86_64"}:
        raise RuntimeError("Instalacion automatica disponible solo en Windows x64.")
    TOOLS.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=TOOLS) as td:
        t = Path(td)
        if "yt-dlp" in missing:
            f = t / "yt-dlp.exe"
            asset("yt-dlp/yt-dlp", "yt-dlp.exe", f, log)
            f.replace(TOOLS / "yt-dlp.exe")
        if "ffmpeg" in missing or "ffprobe" in missing:
            # Gyan release asset name contains the release version.
            repo = "GyanD/codexffmpeg"
            with request("https://api.github.com/repos/" + repo + "/releases/latest") as r:
                data = json.load(r)
            name = next((a["name"] for a in data["assets"] if a["name"].endswith("-essentials_build.zip")), None)
            if not name:
                raise RuntimeError("No se encontro el ZIP oficial de FFmpeg.")
            f = t / "ffmpeg.zip"
            asset(repo, name, f, log)
            extract_tools(f, ["ffmpeg.exe", "ffprobe.exe"])
        if "deno" in missing:
            f = t / "deno.zip"
            asset("denoland/deno", "deno-x86_64-pc-windows-msvc.zip", f, log)
            extract_tools(f, ["deno.exe"])
    if not all(dependency_status().values()):
        raise RuntimeError("Hay dependencias que no responden. Revisa el registro.")
    log("Dependencias disponibles.")

def command(url, folder, archive, quality="192K"):
    yt, ff = (local_tool(n) for n in ("yt-dlp", "ffmpeg"))
    runtime = ("deno:" + local_tool("deno")) if tool_version("deno") else ("node:" + local_tool("node"))
    return [yt, "--ignore-config", "--no-colors", "--newline", "--no-overwrites",
            "--download-archive", str(archive), "--windows-filenames",
            "--ffmpeg-location", str(Path(ff).parent), "--js-runtimes", runtime,
            "-x", "--audio-format", "mp3", "--audio-quality", quality, "--embed-metadata", "--embed-thumbnail", "--convert-thumbnails", "jpg",
            "-o", str(folder / "%(title).100s [%(id)s].%(ext)s"), "--", url]

def run_queue(links, folder, log=print, status=lambda i,s:None, stopped=lambda:False, on_process=lambda p:None, quality="192K"):
    from extras import history
    if quality not in ("128K","192K","256K","320K"): raise ValueError("Calidad invalida")
    archive, ids = archive_from_disk(folder)
    ready = False
    failures = 0
    for i, url in enumerate(links):
        if stopped():
            break
        vid = parse_qs(urlsplit(url).query).get("v", [""])[0]
        if vid in ids:
            status(i, "Ya existe")
            history(url,"Ya existe")
            log("Omitido: " + url)
            continue
        if not ready:
            try:
                setup(log,update=True)
            except Exception as e:
                log("Actualizacion: "+str(e))
                setup(log)
            ready = True
        if stopped():
            break
        status(i, "Descargando")
        log("Procesando " + url)
        opts = {"stdout": subprocess.PIPE, "stderr": subprocess.STDOUT, "text": True, "encoding": "utf-8", "errors": "replace"}
        if os.name == "nt":
            opts["creationflags"] = subprocess.CREATE_NO_WINDOW
        p = subprocess.Popen(command(url, folder, archive, quality), **opts)
        on_process(p)
        denied = False
        try:
            if stopped() and p.poll() is None:
                p.terminate()
            for line in p.stdout:
                log(line.rstrip())
                if "HTTP Error 403" in line or "403 Forbidden" in line:
                    denied = True
            rc = p.wait()
        finally:
            on_process(None)
        if stopped():
            status(i, "Cancelado")
            history(url,"Cancelado")
            break
        _, ids = archive_from_disk(folder)
        ok = rc == 0 and (not vid or vid in ids)
        if denied and not ok:
            log("YouTube rechazo la descarga (403). Comprueba las actualizaciones. Si persiste, el origen no permite descargar este enlace.")
        status(i, "Finalizado" if ok else "HTTP 403" if denied else "Error")
        history(url,"Finalizado" if ok else "HTTP 403" if denied else "Error")
        failures += not ok
    return failures
