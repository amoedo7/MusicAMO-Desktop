import unittest, tempfile, json, urllib.request, threading
from pathlib import Path
from unittest.mock import patch
import core, extras

A="https://www.youtube.com/watch?v=rZWLwz9_7o0"
B="https://youtu.be/rZWLwz9_7o0?t=12"
C="https://www.youtube.com/watch?v=YY8Yhpa15Ts"

class BrowserTest(unittest.TestCase):
    def test_states(self):
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td)
            with patch.object(core,"DEFAULT_OUTPUT",folder):
                self.assertEqual(extras.link_state(A,"",folder),"missing")
                self.assertEqual(extras.link_state(B,A,folder),"queued")
                song=folder/"Song [rZWLwz9_7o0].mp3"
                song.write_bytes(b"test")
                self.assertEqual(extras.link_state(B,"",folder),"downloaded")
                song.unlink()
                self.assertEqual(extras.link_state(B,"",folder),"missing")
    def test_http_duplicates(self):
        with tempfile.TemporaryDirectory() as td, patch.object(core,"ROOT",Path(td)), patch.object(extras,"PORT",0):
            folder=Path(td); links=[]
            def handler(action,url):
                state=extras.link_state(url,"\n".join(links),folder)
                if action=="add" and state=="missing":
                    links.append(url); state="queued"
                return state
            with patch.object(core,"DEFAULT_OUTPUT",folder):
                server=extras.bridge(handler)
                def request(action,url):
                    r=urllib.request.Request(f"http://127.0.0.1:{server.server_port}/{action}",data=json.dumps({"url":url}).encode(),headers={"X-MusicAMO-Token":extras.token(),"Content-Type":"application/json","Origin":"chrome-extension://aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"})
                    with urllib.request.urlopen(r,timeout=3) as x:return x.read().decode()
                try:
                    self.assertEqual(request("contains",A),"missing")
                    self.assertEqual(request("add",A),"queued")
                    self.assertEqual(request("add",B),"queued")
                    self.assertEqual(request("contains",B),"queued")
                    self.assertEqual(len(links),1)
                    self.assertEqual(request("contains",C),"missing")
                    (folder/"Song [rZWLwz9_7o0].mp3").write_bytes(b"test")
                    self.assertEqual(request("contains",A),"downloaded")
                finally:server.shutdown();server.server_close()
if __name__=="__main__":unittest.main(verbosity=2)
