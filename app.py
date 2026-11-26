import argparse, os, sys, threading, queue, subprocess
from pathlib import Path
import core

def cli(args):
    links, bad = core.parse_links(Path(args.links).read_text(encoding="utf-8-sig"))
    if bad:
        print("Enlaces invalidos:", *bad, sep="\n", file=sys.stderr)
    if not links:
        return 1
    return int(bool(core.run_queue(links, Path(args.output)) or bad))

def gui():
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    root = tk.Tk()
    root.title("MusicAMO " + core.VERSION + " | DesarrollAMO")
    root.geometry("940x780")
    root.minsize(760, 610)
    root.configure(bg="#152332")
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("TButton", padding=8)
    style.configure("Treeview", rowheight=26)
    style.configure("Header.TLabel", font=("Segoe UI", 22, "bold"), foreground="#ffffff", background="#152332")
    ttk.Label(root, text="MusicAMO", style="Header.TLabel").pack(anchor="w", padx=18, pady=(12,0))
    tk.Label(root, text="Tu biblioteca MP3 local  |  DesarrollAMO", fg="#b6d5df", bg="#152332").pack(anchor="w", padx=19, pady=(0,10))
    frame = ttk.Frame(root, padding=12)
    frame.pack(fill="both", expand=True, padx=12, pady=(0,12))
    deps = ttk.LabelFrame(frame, text="Estado del sistema", padding=7)
    deps.pack(fill="x", pady=(0,7))
    dep_labels = {}
    for col, name in enumerate(("yt-dlp", "ffmpeg", "ffprobe", "JavaScript")):
        lbl = tk.Label(deps, text=name + ": verificando...", fg="#64748b", bg="#dcdad5", anchor="w", font=("Segoe UI",9))
        lbl.grid(row=0,column=col,sticky="ew",padx=4)
        deps.columnconfigure(col,weight=1)
        dep_labels[name] = lbl
    dep_info = tk.StringVar(value="Comprobando dependencias...")
    ttk.Label(deps,textvariable=dep_info).grid(row=1,column=0,columnspan=3,sticky="w",padx=4)
    updatebutton = ttk.Button(deps,text="Actualizar / reparar")
    updatebutton.grid(row=1,column=3,sticky="e")
    ttk.Label(frame, text="Pegá los enlaces de YouTube (uno por línea). Solo contenido autorizado.").pack(anchor="w")
    editor = tk.Text(frame, height=5, wrap="none", font=("Consolas",10))
    editor.pack(fill="x", pady=5)
    editor.insert("1.0", core.LINKS.read_text(encoding="utf-8-sig"))
    output = tk.StringVar(value=str(core.DEFAULT_OUTPUT))
    pathrow = ttk.Frame(frame)
    pathrow.pack(fill="x", pady=4)
    ttk.Label(pathrow, text="Carpeta MP3:").pack(side="left")
    ttk.Entry(pathrow, textvariable=output).pack(side="left", fill="x", expand=True, padx=5)
    def choose():
        x = filedialog.askdirectory()
        if x:
            output.set(x)
    ttk.Button(pathrow,text="Elegir",command=choose).pack(side="left")
    bar = ttk.Frame(frame)
    bar.pack(fill="x", pady=6)
    def save():
        core.LINKS.write_text(editor.get("1.0","end-1c")+"\n",encoding="utf-8")
    def load():
        p = filedialog.askopenfilename(filetypes=[("Listas de texto","*.txt"),("Todos","*")])
        if p:
            try:
                editor.delete("1.0","end")
                editor.insert("1.0",Path(p).read_text(encoding="utf-8-sig"))
                save()
            except Exception as e:
                messagebox.showerror("MusicAMO",str(e))
    def open_folder():
        p = Path(output.get()).expanduser()
        p.mkdir(parents=True,exist_ok=True)
        if os.name == "nt":
            os.startfile(p)
        else:
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open",str(p)])
    ttk.Button(bar,text="Importar TXT",command=load).pack(side="left",padx=2)
    ttk.Button(bar,text="Guardar lista",command=save).pack(side="left",padx=2)
    ttk.Button(bar,text="Abrir carpeta MP3",command=open_folder).pack(side="right",padx=2)
    table = ttk.Treeview(frame,columns=("link","state"),show="headings",height=6)
    table.heading("link",text="Enlace")
    table.heading("state",text="Estado")
    table.column("link",width=510)
    table.column("state",width=120,stretch=False)
    table.pack(fill="both",expand=True)
    info = tk.StringVar(value="Listo para comenzar")
    ttk.Label(frame,textvariable=info).pack(anchor="w",pady=(7,0))
    progress = ttk.Progressbar(frame,mode="determinate")
    progress.pack(fill="x",pady=4)
    logs = tk.Text(frame,height=7,bg="#12202c",fg="#dbe8ee",font=("Consolas",9),state="disabled",wrap="word")
    logs.pack(fill="both",expand=True)
    events, stop = queue.Queue(), threading.Event()
    active = {"thread":None,"process":None}
    lock = threading.Lock()
    def proc(p):
        with lock:
            active["process"] = p
    def cancel():
        stop.set()
        with lock:
            p = active["process"]
            if p and p.poll() is None:
                try: p.terminate()
                except OSError: pass
        info.set("Cancelando...")
    def show_deps(result):
        for name, version in result.items():
            lbl = dep_labels[name]
            lbl.configure(text=("\u2713 " if version else "\u2717 ") + name + ("  " + version[:24] if version else "  Falta"), fg="#18733c" if version else "#b42318")
        dep_info.set("Todas las herramientas responden" if all(result.values()) else "Faltan herramientas o no responden")
    def check_deps(update=False):
        if active["thread"] and active["thread"].is_alive():
            return
        updatebutton.configure(state="disabled")
        startbutton.configure(state="disabled")
        dep_info.set("Actualizando / reparando..." if update else "Comprobando...")
        def work():
            err = None
            try:
                if update:
                    core.setup(lambda msg:events.put(("log",msg)),update=True)
            except Exception as e:
                err = str(e)
                events.put(("log",err))
            events.put(("deps",core.dependency_status(),err))
            events.put(("done","Actualizacion finalizada" if update and not err else "Error: " + err if err else "Listo"))
        active["thread"] = threading.Thread(target=work,daemon=True)
        active["thread"].start()
    def start():
        if active["thread"] and active["thread"].is_alive():
            return
        links,bad = core.parse_links(editor.get("1.0","end"))
        if bad:
            messagebox.showwarning("Enlaces no reconocidos","\n".join(bad[:10]))
        if not links:
            return
        if not output.get().strip():
            messagebox.showerror("MusicAMO","Elegí una carpeta.")
            return
        save()
        folder = Path(output.get()).expanduser()
        stop.clear()
        table.delete(*table.get_children())
        for i,url in enumerate(links):
            table.insert("","end",iid=str(i),values=(url,"Pendiente"))
        progress.configure(maximum=len(links),value=0)
        startbutton.configure(state="disabled")
        updatebutton.configure(state="disabled")
        stopbutton.configure(state="normal")
        info.set("Preparando dependencias...")
        def work():
            try:
                failures = core.run_queue(links,folder,lambda s:events.put(("log",s)),lambda i,s:events.put(("status",i,s)),stop.is_set,proc)
                events.put(("deps",core.dependency_status(),None))
                events.put(("done","Cancelado" if stop.is_set() else "Finalizado: "+str(failures)+" enlace(s) con error"))
            except Exception as e:
                events.put(("log",str(e)))
                events.put(("done","Error: "+str(e)))
        active["thread"] = threading.Thread(target=work,daemon=True)
        active["thread"].start()
    startbutton = ttk.Button(bar,text="Descargar MP3",command=start)
    startbutton.pack(side="left",padx=2)
    stopbutton = ttk.Button(bar,text="Cancelar",command=cancel,state="disabled")
    stopbutton.pack(side="left",padx=2)
    def drain():
        for _ in range(250):
            try: e = events.get_nowait()
            except queue.Empty: break
            if e[0]=="log":
                logs.configure(state="normal")
                logs.insert("end",e[1]+"\n")
                logs.see("end")
                logs.configure(state="disabled")
            elif e[0]=="deps":
                show_deps(e[1])
                if e[2]: dep_info.set("Actualizacion incompleta: revisa el registro")
            elif e[0]=="status":
                table.set(str(e[1]),"state",e[2])
                if e[2] in ("Ya existe","Finalizado","Error","HTTP 403","Cancelado"):
                    progress.configure(value=float(progress["value"])+1)
                info.set(e[2])
            else:
                info.set(e[1])
                startbutton.configure(state="normal")
                stopbutton.configure(state="disabled")
                updatebutton.configure(state="normal")
        root.after(100,drain)
    def close():
        if active["thread"] and active["thread"].is_alive():
            if not messagebox.askyesno("MusicAMO","Cancelar el trabajo y cerrar?"):
                return
            cancel()
        root.destroy()
    root.protocol("WM_DELETE_WINDOW",close)
    updatebutton.configure(command=lambda:check_deps(True))
    root.after(100,drain)
    root.after(150,check_deps)
    root.mainloop()

if __name__=="__main__":
    core.ensure_root()
    parser=argparse.ArgumentParser(description="MusicAMO")
    parser.add_argument("--cli",action="store_true")
    parser.add_argument("--links",default=str(core.LINKS))
    parser.add_argument("--output",default=str(core.DEFAULT_OUTPUT))
    parser.add_argument("--self-test",action="store_true")
    args=parser.parse_args()
    if args.self_test:
        assert core.normalize("https://youtu.be/abcdefghijk")=="https://www.youtube.com/watch?v=abcdefghijk"
        sys.exit(0)
    if args.cli:
        sys.exit(cli(args))
    gui()
