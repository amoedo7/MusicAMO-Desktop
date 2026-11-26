import os,sys,tempfile,urllib.request,json,time
from pathlib import Path
import core,extras
from unittest.mock import patch
with tempfile.TemporaryDirectory() as td:
    p=Path(td)
    with patch.object(core,"ROOT",p), patch.object(extras,"PORT",0):
        a=p/"first [abcdefghijk].mp3"; a.write_bytes(b"test file")
        b=p/"second.mp3"; b.write_bytes(a.read_bytes())
        assert len(extras.duplicates(p))==1
        assert extras.quarantine(p,extras.duplicates(p))==1
        assert len(list(p.glob("*.mp3")))==1
        remaining=next(p.glob("*.mp3"))
        extras.add_playlist("Favoritos",remaining); assert extras.key(remaining) in extras.read("playlists.json",{})["Favoritos"]
        extras.remove_playlist("Favoritos",remaining); assert extras.read("playlists.json",{})["Favoritos"]==[]
        assert extras.export([remaining],p/"usb")== (1,0)
        assert extras.export([remaining],p/"usb")== (0,1)
        extras.history("https://youtu.be/abcdefghijk","Finalizado"); assert extras.history_rows()[0]["state"]=="Finalizado"
        folder=extras.install_extension()
        assert json.loads((folder/"pairing.json").read_text())["token"]==extras.token()
        server=extras.bridge()
        try:
            def post(token,origin=None):
                h={"Content-Type":"application/json","X-MusicAMO-Token":token}
                if origin:h["Origin"]=origin
                r=urllib.request.Request(f"http://127.0.0.1:{server.server_port}/add",data=json.dumps({"url":"https://youtu.be/abcdefghijk"}).encode(),headers=h)
                try:
                    with urllib.request.urlopen(r,timeout=3) as x:return x.status
                except urllib.error.HTTPError as e:return e.code
            assert post("bad")==403
            assert post(extras.token(),"https://evil.example")==403
            assert post(extras.token(),"chrome-extension://aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")==200
            status=urllib.request.Request(f"http://127.0.0.1:{server.server_port}/status",data=b"{}",headers={"X-MusicAMO-Token":extras.token(),"Origin":"chrome-extension://aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"})
            with urllib.request.urlopen(status,timeout=3) as resp:
                assert resp.status==200 and resp.headers["Access-Control-Allow-Origin"]=="chrome-extension://aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
            preflight=urllib.request.Request(f"http://127.0.0.1:{server.server_port}/add",method="OPTIONS",headers={"Origin":"chrome-extension://aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"})
            with urllib.request.urlopen(preflight,timeout=3) as resp: assert resp.status==204
            assert extras.INBOX.get_nowait()=="https://www.youtube.com/watch?v=abcdefghijk"
        finally: server.shutdown(); server.server_close()
print("PASS history playlists export duplicates bridge authentication")
sys.path.insert(0,str(Path(".builddeps").resolve()))
import tkinter as tk
from tkinterdnd2 import TkinterDnD
real=TkinterDnD.Tk
class TestRoot(real):
    def __init__(self,*a,**k):
        super().__init__(*a,**k); self.errors=[]
        self.report_callback_exception=lambda *e:self.errors.append(e)
    def mainloop(self,*a,**k):
        self.after(8000,self.quit)
        super().mainloop(*a,**k)
        print("GUI_ERRORS",self.errors)
        assert not self.errors
        print("DND",self.tk.call("package","require","tkdnd"))
        self.destroy()
TkinterDnD.Tk=TestRoot
import app
app.gui()
print("GUI PASS")
