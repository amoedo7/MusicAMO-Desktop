"""Local MP3 playback. No network access."""
import os, sys, time, subprocess, re
from pathlib import Path
import core

class Player:
    def __init__(self):
        self.mixer = None
        self.path = None
        self.state = "stopped"
        self.duration = 0.0
        self.offset = 0.0
        self.started = 0.0
        self.volume = 0.75

    def initialize(self):
        if self.mixer is None:
            os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
            vendor = Path(__file__).parent / ".builddeps"
            if vendor.is_dir() and str(vendor) not in sys.path:
                sys.path.insert(0, str(vendor))
            from pygame import mixer
            mixer.init()
            self.mixer = mixer
            mixer.music.set_volume(self.volume)

    def get_duration(self, path):
        ffprobe = core.local_tool("ffprobe")
        if not ffprobe:
            return 0.0
        opts = {"capture_output":True,"text":True,"timeout":8}
        if os.name == "nt":
            opts["creationflags"] = subprocess.CREATE_NO_WINDOW
        try:
            r = subprocess.run([ffprobe,"-v","error","-show_entries","format=duration","-of","csv=p=0",str(path)],**opts)
            return max(0.0,float(r.stdout.strip())) if r.returncode == 0 else 0.0
        except (OSError,ValueError,subprocess.SubprocessError):
            return 0.0

    def play(self, path, position=0):
        path = Path(path)
        if not path.is_file() or path.suffix.lower() != ".mp3":
            raise ValueError("Selecciona un MP3 existente.")
        self.initialize()
        if self.path != path:
            self.duration = self.get_duration(path)
        self.mixer.music.load(str(path))
        self.mixer.music.play(start=float(position))
        self.path = path
        self.offset = float(position)
        self.started = time.monotonic()
        self.state = "playing"

    def position(self):
        if self.state == "playing":
            elapsed = self.offset + time.monotonic() - self.started
            return min(elapsed,self.duration) if self.duration else elapsed
        return self.offset

    def toggle(self):
        if self.state == "playing":
            self.offset = self.position()
            self.mixer.music.pause()
            self.state = "paused"
        elif self.state == "paused":
            self.mixer.music.unpause()
            self.started = time.monotonic()
            self.state = "playing"
        elif self.path:
            self.play(self.path)

    def seek(self, value):
        if self.path and self.duration:
            was_paused = self.state == "paused"
            self.play(self.path,max(0,min(float(value),max(0,self.duration-0.15))))
            if was_paused:
                self.toggle()

    def set_volume(self, value):
        self.volume = max(0,min(1,float(value)))
        if self.mixer:
            self.mixer.music.set_volume(self.volume)

    def ended(self):
        return self.state == "playing" and not self.mixer.music.get_busy()

    def stop(self):
        if self.mixer:
            self.mixer.music.stop()
            self.mixer.music.unload()
        self.state = "stopped"
        self.offset = 0.0

    def close(self):
        self.stop()
        if self.mixer:
            self.mixer.quit()
            self.mixer = None

def display_name(path):
    return re.sub(r" \[[A-Za-z0-9_-]{11}\]$", "", Path(path).stem)
