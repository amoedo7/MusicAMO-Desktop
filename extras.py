"""Persistent library and explicit local browser bridge."""
import json, os, sys, time, secrets, hmac, shutil, hashlib, subprocess, threading, re, queue, platform
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from concurrent.futures import Future, TimeoutError
import core
LOCK=threading.RLock()
INBOX=queue.Queue(maxsize=100)
REPO="amoedo7/MusicAMO-Desktop"
PORT=18763
def data(name):
    return core.ROOT / name
def read(name,default):
    try: return json.loads(data(name).read_text(encoding="utf-8"))
    except (OSError,ValueError): return default
def write(name,obj):
    with LOCK:
        p=data(name); p.parent.mkdir(parents=True,exist_ok=True)
        tmp=p.with_suffix(".tmp"); tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding="utf-8"); tmp.replace(p)
def history(url,state):
    with LOCK:
        with data("history.jsonl").open("a",encoding="utf-8") as f:
            f.write(json.dumps({"time":time.strftime("%Y-%m-%d %H:%M:%S"),"url":url,"state":state})+"\n")
def history_rows():
    try: lines=data("history.jsonl").read_text(encoding="utf-8").splitlines()
    except OSError: return []
    rows=[]
    for line in lines[-500:]:
        try: rows.append(json.loads(line))
        except ValueError: pass
    return rows[::-1]
def key(path):
    m=re.search(r"\[([A-Za-z0-9_-]{11})\]\.mp3$",Path(path).name,re.I)
    return m.group(1) if m else Path(path).name
def add_playlist(name,path):
    lists=read("playlists.json",{})
    ids=lists.setdefault(name,[])
    if key(path) not in ids: ids.append(key(path))
    write("playlists.json",lists)
def remove_playlist(name,path):
    lists=read("playlists.json",{})
    if key(path) in lists.get(name,[]): lists[name].remove(key(path))
    write("playlists.json",lists)
def digest(p):
    with Path(p).open("rb") as f: return hashlib.file_digest(f,"sha256").hexdigest()
def duplicates(folder):
    seen={}; result=[]
    for p in sorted(Path(folder).glob("*.mp3")):
        if not p.is_file(): continue
        h=(p.stat().st_size,digest(p))
        if h in seen: result.append((seen[h],p))
        else: seen[h]=p
    return result
def quarantine(folder,pairs):
    out=Path(folder)/"Duplicados-recuperables"; out.mkdir(exist_ok=True)
    count=0
    for original,p in pairs:
        if not original.exists() or not p.exists() or digest(original)!=digest(p): continue
        dest=out/p.name
        if dest.exists(): dest=out/(p.stem+"-"+secrets.token_hex(4)+p.suffix)
        shutil.move(str(p),str(dest)); count+=1
    return count
def export(files,folder):
    folder=Path(folder); folder.mkdir(parents=True,exist_ok=True)
    copied=skipped=0
    for p in files:
        p=Path(p); dest=folder/p.name
        if dest.exists():
            if digest(dest)==digest(p): skipped+=1; continue
            dest=folder/(p.stem+"-"+digest(p)[:8]+p.suffix)
            if dest.exists(): skipped+=1; continue
        tmp=dest.with_suffix(".musicamo-tmp")
        shutil.copy2(p,tmp); tmp.replace(dest); copied+=1
    return copied,skipped
def shell_status():
    if os.name!="nt": return os.environ.get("SHELL",platform.system())
    exe=shutil.which("pwsh") or shutil.which("powershell")
    if not exe:return "No disponible"
    try:
        r=subprocess.run([exe,"-NoProfile","-NonInteractive","-Command","$PSVersionTable.PSVersion.ToString()"],capture_output=True,text=True,timeout=12,creationflags=subprocess.CREATE_NO_WINDOW)
        return ("PowerShell "+r.stdout.strip()) if r.returncode==0 else "PowerShell no responde"
    except Exception:return "PowerShell no responde"
def resource(name):
    return Path(getattr(sys,"_MEIPASS",Path(__file__).parent))/name
def token():
    p=data("browser-token.txt")
    with LOCK:
        if not p.exists(): p.write_text(secrets.token_urlsafe(32),encoding="ascii")
        return p.read_text(encoding="ascii").strip()
BROWSER_REQUESTS=queue.Queue(maxsize=100)
def link_state(url,text,folder):
    url=core.normalize(url)
    vid=core.parse_qs(core.urlsplit(url).query).get("v",[""])[0]
    if vid:
        for directory in {Path(folder),core.DEFAULT_OUTPUT}:
            try:
                if any(p.is_file() and p.stat().st_size>0 and key(p)==vid for p in directory.glob("*.mp3")):
                    return "downloaded"
            except OSError:
                pass
    links,_=core.parse_links(text)
    return "queued" if url in links else "missing"

def browser_request(action,url):
    future=Future()
    BROWSER_REQUESTS.put_nowait((action,url,future))
    try:
        return future.result(timeout=4)
    except TimeoutError:
        future.cancel()
        raise RuntimeError("MusicAMO ocupado; intenta nuevamente")

def bridge(handler=None):
    secret=token()
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def valid_origin(self):
            origin=self.headers.get("Origin","")
            return not origin or bool(re.fullmatch(r"chrome-extension://[a-p]{32}",origin))
        def cors(self):
            origin=self.headers.get("Origin","")
            if origin and self.valid_origin():
                self.send_header("Access-Control-Allow-Origin",origin)
                self.send_header("Vary","Origin")
        def do_OPTIONS(self):
            if not self.valid_origin() or not self.headers.get("Origin"):
                self.send_error(403); return
            self.send_response(204)
            self.cors()
            self.send_header("Access-Control-Allow-Methods","POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers","Content-Type, X-MusicAMO-Token")
            self.send_header("Access-Control-Allow-Private-Network","true")
            self.end_headers()
        def reply(self,code,msg):
            self.send_response(code); self.cors()
            self.send_header("Content-Type","text/plain; charset=utf-8")
            self.end_headers(); self.wfile.write(msg.encode("utf-8"))
        def do_POST(self):
            origin=self.headers.get("Origin","")
            if not self.valid_origin():
                self.send_error(403); return
            if self.path not in ("/add","/status","/contains") or not hmac.compare_digest(self.headers.get("X-MusicAMO-Token",""),secret):
                self.reply(403,"Vinculacion no valida"); return
            if self.path=="/status": self.reply(200,"MusicAMO conectado"); return
            try:
                size=int(self.headers.get("Content-Length","0"))
                if not 0<size<4096: raise ValueError()
                payload=json.loads(self.rfile.read(size))
                url=core.normalize(payload["url"])
                if handler is not None:
                    state=handler("add" if self.path=="/add" else "contains",url)
                elif self.path=="/add":
                    INBOX.put_nowait(url); state="queued"
                else:
                    state="missing"
            except (ValueError,KeyError,TypeError,queue.Full):
                self.reply(400,"Enlace invalido o cola llena");return
            except (RuntimeError,OSError):
                self.reply(503,"MusicAMO ocupado; intenta nuevamente");return
            self.reply(200,state)
    class LocalServer(ThreadingHTTPServer):
        allow_reuse_address=False
        def server_bind(self):
            import socket
            if hasattr(socket,"SO_EXCLUSIVEADDRUSE"):
                self.socket.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
            super().server_bind()
    server=LocalServer(("127.0.0.1",PORT),Handler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    return server
def install_extension():
    dest=data("extension"); dest.mkdir(exist_ok=True)
    shutil.copytree(resource("extension"),dest,dirs_exist_ok=True)
    # Per-device pairing, never part of source or release. Only the extension worker reads it.
    config=dest/"pairing.json"
    tmp=config.with_suffix(".tmp"); tmp.write_text(json.dumps({"token":token()}),encoding="utf-8"); tmp.replace(config)
    return dest
def check_update():
    with core.request("https://api.github.com/repos/"+REPO+"/releases/latest") as r: obj=json.load(r)
    tag=obj["tag_name"].lstrip("v")
    def version(s): return tuple(int(i) for i in s.split("."))
    if version(tag)<=version(core.VERSION): return None
    a=next((x for x in obj["assets"] if x["name"]=="installerMusicamo.exe" and (x.get("digest") or "").startswith("sha256:")),None)
    if not a: raise RuntimeError("Release sin instalador verificable.")
    return tag,a
def fetch_update(item,log):
    tag,a=item
    folder=data("updates"); folder.mkdir(exist_ok=True)
    dest=folder/("installerMusicamo-"+tag+".exe")
    tmp=dest.with_suffix(".tmp")
    log("Descargando instalador oficial "+tag)
    with core.request(a["browser_download_url"]) as src,tmp.open("wb") as out: shutil.copyfileobj(src,out)
    if digest(tmp)!=a["digest"][7:]: tmp.unlink(missing_ok=True); raise RuntimeError("SHA256 incorrecto")
    tmp.replace(dest)
    return dest
