"""Per-user Windows installer. Keeps library and settings untouched."""
import os, sys, shutil, subprocess
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox
VERSION="1.3.1"
BASE=Path(os.environ.get("LOCALAPPDATA",str(Path.home())))/"MusicAMO"
TARGET=BASE/"app"/"MusicAMO.exe"
def payload():
    return Path(getattr(sys,"_MEIPASS",Path(__file__).parent))/"payload"/"MusicAMO-1.3.1.exe"
def install(target=TARGET):
    source=payload()
    if not source.is_file(): raise RuntimeError("Instalador incompleto.")
    target.parent.mkdir(parents=True,exist_ok=True)
    temp=target.with_suffix(".new")
    shutil.copy2(source,temp)
    if temp.stat().st_size!=source.stat().st_size: raise RuntimeError("Copia incompleta.")
    temp.replace(target)
    if target==TARGET:
        env=os.environ.copy(); env["MUSICAMO_TARGET"]=str(target)
        ps=shutil.which("powershell") or shutil.which("pwsh")
        if ps:
            cmd="$w=New-Object -ComObject WScript.Shell; $d=[Environment]::GetFolderPath('Desktop'); $s=$w.CreateShortcut((Join-Path $d 'MusicAMO.lnk')); $s.TargetPath=$env:MUSICAMO_TARGET; $s.WorkingDirectory=[IO.Path]::GetDirectoryName($env:MUSICAMO_TARGET); $s.Save(); $m=[Environment]::GetFolderPath('Programs'); $s=$w.CreateShortcut((Join-Path $m 'MusicAMO.lnk')); $s.TargetPath=$env:MUSICAMO_TARGET; $s.Save()"
            r=subprocess.run([ps,"-NoProfile","-NonInteractive","-Command",cmd],env=env,capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW,timeout=30)
            return r.returncode==0
    return True
def main():
    if "--self-test" in sys.argv:
        assert payload().is_file() and payload().stat().st_size>1_000_000
        return
    if "--test-install" in sys.argv:
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            target=Path(d)/"MusicAMO.exe"
            install(target)
            assert target.read_bytes()==payload().read_bytes()
        return
    root=tk.Tk(); root.title("Instalar MusicAMO"); root.geometry("520x300"); root.configure(bg="#101927")
    tk.Label(root,text="MusicAMO",font=("Segoe UI",26,"bold"),fg="#f36cb6",bg="#101927").pack(pady=(22,4))
    tk.Label(root,text="Instalador "+VERSION+"\nSin permisos de administrador.\nConserva tus canciones y listas.",fg="#c5dfec",bg="#101927",font=("Segoe UI",12),justify="center").pack(pady=12)
    info=tk.StringVar(value="Instalacion por usuario")
    tk.Label(root,textvariable=info,fg="#83d7f4",bg="#101927",wraplength=480).pack()
    def run():
        button.configure(state="disabled"); info.set("Instalando..."); root.update_idletasks()
        try:
            shortcuts=install()
            info.set("Instalado correctamente" if shortcuts else "Instalado, sin accesos directos")
            if messagebox.askyesno("MusicAMO","Instalado. Abrir MusicAMO?",parent=root): subprocess.Popen([str(TARGET)])
            root.destroy()
        except Exception as e:
            info.set(str(e)); button.configure(state="normal")
    button=ttk.Button(root,text="Instalar MusicAMO",command=run); button.pack(pady=18)
    root.mainloop()
if __name__=="__main__": main()
