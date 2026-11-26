import argparse, os, sys, threading, queue, subprocess, re
from player import Player, display_name
from pathlib import Path
import core, extras
from pathlib import Path
import shutil, webbrowser, tempfile, json

def cli(args):
    links, bad = core.parse_links(Path(args.links).read_text(encoding="utf-8-sig"))
    if bad:
        print("Enlaces invalidos:", *bad, sep="\n", file=sys.stderr)
    if not links:
        return 1
    return int(bool(core.run_queue(links, Path(args.output),quality=args.quality) or bad))

def gui():
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox, simpledialog
    vendor=Path(__file__).parent/".builddeps"
    if vendor.is_dir() and str(vendor) not in sys.path: sys.path.insert(0,str(vendor))
    try:
        from tkinterdnd2 import TkinterDnD,DND_TEXT,DND_FILES
        root = TkinterDnD.Tk()
        dnd = True
    except Exception:
        root = tk.Tk()
        dnd = False
    root.title("MusicAMO " + core.VERSION + " | DesarrollAMO")
    root.geometry(f"{min(1190,root.winfo_screenwidth()-70)}x{min(930,root.winfo_screenheight()-100)}")
    root.minsize(800, 650)
    root.configure(bg="#101927")
    style = ttk.Style(root)
    style.theme_use("clam")
    bg, panel, field, ink, muted, accent = "#101927", "#182639", "#22344b", "#edf4ff", "#a8bad0", "#36d9a2"
    style.configure(".", font=("Segoe UI",10))
    style.configure(".", background=panel, foreground=ink, fieldbackground=field, bordercolor="#2b4059", lightcolor=panel, darkcolor=panel, troughcolor=field)
    style.configure("TFrame",background=panel)
    style.configure("TLabel",background=panel,foreground=ink)
    style.configure("TLabelframe",background=panel,foreground=ink)
    style.configure("TLabelframe.Label",background=panel,foreground=muted)
    style.configure("TEntry",fieldbackground=field,foreground=ink,insertcolor=ink,padding=5)
    style.configure("TButton",padding=(10,7),background=field,foreground=ink,borderwidth=0)
    style.map("TButton",background=[("disabled",panel),("active","#35516f")],foreground=[("disabled","#65778c")])
    style.configure("Accent.TButton",background=accent,foreground="#102b25",font=("Segoe UI",10,"bold"))
    style.map("Accent.TButton",background=[("disabled","#354c49"),("active","#65e6b9")],foreground=[("disabled","#a8bad0")])
    style.configure("Treeview",rowheight=30,background=field,fieldbackground=field,foreground=ink,borderwidth=0)
    style.configure("Treeview.Heading",background=panel,foreground=muted,padding=6)
    style.map("Treeview",background=[("selected","#315675")],foreground=[("selected","#ffffff")])
    style.configure("TNotebook",background=panel,borderwidth=0)
    style.configure("TNotebook.Tab",background=field,foreground=muted,padding=(15,6))
    style.map("TNotebook.Tab",background=[("selected","#315675")],foreground=[("selected",ink)])
    style.configure("Horizontal.TProgressbar",background=accent,troughcolor=field,borderwidth=0,lightcolor=accent,darkcolor=accent)
    style.configure("Horizontal.TScale",background=panel,troughcolor=field)
    
    style.configure("Header.TLabel", font=("Segoe UI", 22, "bold"), foreground="#ffffff", background="#152332")
    header=tk.Frame(root,bg=bg); header.pack(fill="x",padx=16,pady=8)
    logo=tk.PhotoImage(file=str(extras.resource("assets/icon.png")))
    root.iconphoto(True,logo)
    tk.Label(header,image=logo,bg=bg).pack(side="left")
    brand=tk.Frame(header,bg=bg); brand.pack(side="left",padx=8)
    word=tk.Frame(brand,bg=bg); word.pack(anchor="w")
    tk.Label(word,text="Music",fg="#ef535c",bg=bg,font=("Segoe UI",27,"bold"),padx=0).pack(side="left")
    tk.Label(word,text="AMO",fg="#f36cb6",bg=bg,font=("Segoe UI",27,"bold"),padx=0).pack(side="left")
    sub=tk.Frame(brand,bg=bg); sub.pack(anchor="w")
    tk.Label(sub,text="Desarroll",fg="#83d7f4",bg=bg,font=("Segoe UI",12,"bold"),padx=0).pack(side="left")
    tk.Label(sub,text="AMO",fg="#f36cb6",bg=bg,font=("Segoe UI",12,"bold"),padx=0).pack(side="left")
    tk.Label(header,text="v"+core.VERSION+"  |  Biblioteca local",fg=muted,bg=bg).pack(side="right")
    frame = ttk.Frame(root, padding=12)
    frame.pack(fill="both", expand=True, padx=12, pady=(0,12))
    deps = ttk.LabelFrame(frame, text="Estado del sistema", padding=7)
    deps.pack(fill="x", pady=(0,7))
    dep_labels = {}
    for col, name in enumerate(("yt-dlp", "ffmpeg", "ffprobe", "JavaScript")):
        lbl = tk.Label(deps, text=name + ": verificando...", fg=muted, bg=panel, anchor="w", font=("Segoe UI",9))
        lbl.grid(row=0,column=col,sticky="ew",padx=4)
        deps.columnconfigure(col,weight=1)
        dep_labels[name] = lbl
    dep_info = tk.StringVar(value="Comprobando dependencias...")
    ttk.Label(deps,textvariable=dep_info).grid(row=1,column=0,columnspan=3,sticky="w",padx=4)
    updatebutton = ttk.Button(deps,text="Actualizar / reparar")
    updatebutton.grid(row=1,column=3,sticky="e")
    medium=tk.StringVar(value="Comprobando PowerShell / entorno...")
    ttk.Label(deps,textvariable=medium).grid(row=2,column=0,columnspan=4,sticky="w",padx=4)
    settings=extras.read("settings.json",{})
    quality=tk.StringVar(value=settings.get("quality","192K"))
    if quality.get() not in ("128K","192K","256K","320K"): quality.set("192K")
    settingsbar=ttk.Frame(frame); settingsbar.pack(fill="x",pady=(0,4))
    ttk.Label(settingsbar,text="Calidad MP3").pack(side="left")
    qbox=ttk.Combobox(settingsbar,textvariable=quality,values=("128K","192K","256K","320K"),state="readonly",width=8)
    qbox.pack(side="left",padx=5)
    def save_quality(*_):
        cfg=extras.read("settings.json",{}); cfg["quality"]=quality.get(); extras.write("settings.json",cfg)
    quality.trace_add("write",save_quality)
    ttk.Label(settingsbar,text="Solo afecta nuevas descargas").pack(side="left",padx=6)
    extbutton=ttk.Button(settingsbar,text="Extension navegador")
    extbutton.pack(side="right",padx=3)
    releasebutton=ttk.Button(settingsbar,text="Buscar actualizacion")
    releasebutton.pack(side="right",padx=3)
    ttk.Label(frame, text="Pegá los enlaces de YouTube (uno por línea). Solo contenido autorizado.").pack(anchor="w")
    editor = tk.Text(frame, height=3, wrap="none", font=("Consolas",10), bg=field, fg=ink, insertbackground=ink, relief="flat", padx=10, pady=6)
    editor.pack(fill="x", pady=5)
    editor.insert("1.0", core.LINKS.read_text(encoding="utf-8-sig"))
    def append_links(value):
        found=re.findall(r"https?://[^\s{}<>]+",value)
        links,_=core.parse_links("\n".join(found))
        old,_=core.parse_links(editor.get("1.0","end"))
        for url in links:
            if url not in old:
                editor.insert("end","\n"+url+"\n"); old.append(url)
        if links: save()
    if dnd:
        editor.drop_target_register(DND_TEXT,DND_FILES)
        def drop(event):
            try:
                for item in root.tk.splitlist(event.data):
                    f=Path(item)
                    if f.suffix.lower()==".txt" and f.is_file(): append_links(f.read_text(encoding="utf-8-sig"))
                    else: append_links(item)
            except (OSError,ValueError,tk.TclError): append_links(event.data)
            return event.action
        editor.dnd_bind("<<Drop>>",drop)
    ttk.Label(frame,text="Arrastra enlaces o archivos TXT aqui" if dnd else "Pega enlaces o importa TXT").pack(anchor="w")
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
        tmp=core.LINKS.with_suffix(".tmp"); tmp.write_text(editor.get("1.0","end-1c")+"\n",encoding="utf-8"); tmp.replace(core.LINKS)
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
    tabs = ttk.Notebook(frame)
    tabs.pack(fill="both",expand=True,pady=(4,2))
    queue_tab, library_tab, history_tab = ttk.Frame(tabs), ttk.Frame(tabs), ttk.Frame(tabs)
    tabs.add(queue_tab,text="Descargas")
    tabs.add(library_tab,text="Biblioteca MP3")
    tabs.add(history_tab,text="Historial")
    historytree=ttk.Treeview(history_tab,columns=("time","state","url"),show="headings",height=3)
    for name,label,width in (("time","Fecha",150),("state","Estado",110),("url","Enlace",500)):
        historytree.heading(name,text=label); historytree.column(name,width=width)
    historytree.pack(fill="both",expand=True)
    def refresh_history():
        historytree.delete(*historytree.get_children())
        for r in extras.history_rows(): historytree.insert("","end",values=(r["time"],r["state"],r["url"]))
    refresh_history()
    table = ttk.Treeview(queue_tab,columns=("link","state","pct"),show="headings",height=3)
    table.heading("link",text="Enlace")
    table.heading("state",text="Estado")
    table.column("link",width=510)
    table.column("state",width=120,stretch=False)
    table.heading("pct",text="Progreso")
    table.column("pct",width=90,stretch=False,anchor="center")
    table.tag_configure("ok",foreground=accent)
    table.tag_configure("bad",foreground="#ff8594")
    table.tag_configure("busy",foreground="#85caff")
    table.pack(fill="both",expand=True)
    library = ttk.Treeview(library_tab,columns=("title","size"),show="headings",height=3)
    library.heading("title",text="Cancion")
    library.heading("size",text="Tamano")
    library.column("title",width=510)
    library.column("size",width=105,stretch=False,anchor="e")
    library.pack(fill="both",expand=True)
    filter_list=tk.StringVar(value="Todas")
    lists=ttk.Frame(library_tab); lists.pack(fill="x")
    ttk.Label(lists,text="Playlist").pack(side="left")
    listbox=ttk.Combobox(lists,textvariable=filter_list,state="readonly",width=18)
    listbox.pack(side="left",padx=4)
    lib_paths = {}
    lib_count = tk.StringVar(value="0 canciones")
    libbar = ttk.Frame(library_tab)
    libbar.pack(fill="x",pady=3)
    ttk.Label(libbar,textvariable=lib_count).pack(side="left")
    player = Player()
    def refresh_library():
        selected = library.selection()
        prev = lib_paths.get(selected[0]) if selected else None
        library.delete(*library.get_children())
        lib_paths.clear()
        if not output.get().strip():
            return
        folder = Path(output.get()).expanduser()
        try:
            files = sorted(folder.glob("*.mp3"), key=lambda p:p.name.casefold())
            playlists=extras.read("playlists.json",{})
            listbox.configure(values=["Todas","Favoritos"]+sorted(n for n in playlists if n not in ("Todas","Favoritos")))
            if filter_list.get()!="Todas":
                files=[p for p in files if extras.key(p) in playlists.get(filter_list.get(),[])]
            for idx, path in enumerate(files):
                iid = str(idx)
                lib_paths[iid] = path
                library.insert("","end",iid=iid,values=(display_name(path),f"{path.stat().st_size/1_000_000:.2f} MB"))
                if path == prev: library.selection_set(iid)
            lib_count.set(str(len(files)) + " canciones")
        except OSError as e:
            lib_count.set(str(e))
    ttk.Button(libbar,text="Refrescar",command=refresh_library).pack(side="right")
    listbox.bind("<<ComboboxSelected>>",lambda e:refresh_library())
    def playlist_add(name=None):
        sel=library.selection()
        if not sel: return
        if name is None: name=simpledialog.askstring("Playlist","Nombre de la playlist:",parent=root)
        if name and name.strip() and name.strip()!="Todas":
            extras.add_playlist(name.strip(),lib_paths[sel[0]]); refresh_library()
    def playlist_remove():
        sel=library.selection()
        if sel and filter_list.get()!="Todas":
            extras.remove_playlist(filter_list.get(),lib_paths[sel[0]]); refresh_library()
    ttk.Button(lists,text="+ Favorito",command=lambda:playlist_add("Favoritos")).pack(side="left",padx=3)
    ttk.Button(lists,text="+ Playlist",command=playlist_add).pack(side="left",padx=3)
    ttk.Button(lists,text="Quitar de lista",command=playlist_remove).pack(side="left",padx=3)
    def export_mp3():
        files=list(lib_paths.values())
        if not files: return
        dest=filedialog.askdirectory(title="Selecciona el pendrive o reproductor MP3")
        if not dest: return
        if not messagebox.askyesno("Exportar",f"Copiar {len(files)} MP3 a {dest}?",parent=root): return
        def task():
            try:
                c,k=extras.export(files,dest); events.put(("notice","Exportacion",f"Copiados: {c}. Omitidos: {k}."))
            except Exception as e: events.put(("notice","Error",str(e)))
        threading.Thread(target=task,daemon=True).start()
    def clean_dups():
        if active["thread"] and active["thread"].is_alive(): return
        folder=Path(output.get())
        def task():
            try: events.put(("duplicates",folder,extras.duplicates(folder)))
            except Exception as e: events.put(("notice","Error",str(e)))
        threading.Thread(target=task,daemon=True).start()
    ttk.Button(libbar,text="Exportar a USB",command=export_mp3).pack(side="right",padx=3)
    ttk.Button(libbar,text="Limpiar duplicados",command=clean_dups).pack(side="right",padx=3)
    now = tk.StringVar(value="Selecciona una cancion de la biblioteca")
    playback = ttk.Frame(frame,padding=(8,5))
    playback.pack(fill="x",pady=(5,2))
    cover=tk.Label(playback,image=logo,bg=panel); cover.pack(side="left",padx=(0,12))
    ttk.Label(playback,text="REPRODUCTOR LOCAL",foreground=accent,font=("Segoe UI",9,"bold")).pack(anchor="w")
    ttk.Label(playback,textvariable=now,font=("Segoe UI",12,"bold")).pack(anchor="w",pady=3)
    controls = ttk.Frame(playback)
    controls.pack(fill="x")
    def selected_path():
        selected = library.selection()
        if tabs.select() == str(library_tab) and selected:
            return lib_paths.get(selected[0])
        selected = table.selection()
        if selected:
            url = table.set(selected[0],"link")
            vid = core.parse_qs(core.urlsplit(url).query).get("v",[""])[0]
            if vid:
                return next((p for p in Path(output.get()).glob("*.mp3") if p.name.endswith("["+vid+"].mp3")),None)
        if player.path: return player.path
        if tabs.select() == str(library_tab) and lib_paths: return next(iter(lib_paths.values()))
        if selected := library.selection(): return lib_paths.get(selected[0])
        return None
    def play_selected():
        try:
            path = selected_path()
            if not path:
                now.set("Selecciona un MP3 descargado")
                return
            if path == player.path and player.state in ("playing","paused"):
                player.toggle()
            else:
                player.play(path)
            now.set(display_name(path))
            try:
                ff=core.local_tool("ffmpeg")
                with tempfile.TemporaryDirectory() as tmp:
                    img=Path(tmp)/"cover.png"
                    opts={"capture_output":True,"timeout":5}
                    if os.name=="nt": opts["creationflags"]=subprocess.CREATE_NO_WINDOW
                    subprocess.run([ff,"-v","error","-i",str(path),"-map","0:v:0","-frames:v","1","-vf","scale=96:96:force_original_aspect_ratio=decrease,pad=96:96:(ow-iw)/2:(oh-ih)/2","-y",str(img)],**opts)
                    pic=tk.PhotoImage(file=str(img)) if img.exists() else logo
                    cover.configure(image=pic); cover.image=pic
            except Exception:
                cover.configure(image=logo); cover.image=logo
        except Exception as e:
            now.set("No se pudo reproducir: "+str(e))
    def stop_play():
        player.stop()
        now.set("Reproduccion detenida")
    playbutton = ttk.Button(controls,text="\u25b6 Reproducir",style="Accent.TButton",command=play_selected)
    playbutton.pack(side="left",padx=(0,5))
    ttk.Button(controls,text="\u25a0 Detener",command=stop_play).pack(side="left")
    elapsed = tk.StringVar(value="0:00 / 0:00")
    ttk.Label(controls,textvariable=elapsed).pack(side="right",padx=6)
    ttk.Label(controls,text="Volumen").pack(side="left",padx=(12,3))
    volume = ttk.Scale(controls,from_=0,to=1,command=player.set_volume,length=100)
    volume.set(0.75)
    volume.pack(side="left")
    seek = ttk.Scale(playback,from_=0,to=1)
    seek.pack(fill="x",pady=5)
    dragging = [False]
    def release_seek(event):
        dragging[0] = False
        try: player.seek(seek.get())
        except Exception as e: now.set(str(e))
    seek.bind("<ButtonPress-1>",lambda e:dragging.__setitem__(0,True))
    seek.bind("<ButtonRelease-1>",release_seek)
    def fmt(sec):
        sec = max(0,int(sec))
        return f"{sec//60}:{sec%60:02d}"
    def tick():
        if player.ended():
            player.stop()
            now.set("Reproduccion finalizada")
        pos = player.position()
        if not dragging[0]:
            seek.configure(to=max(1,player.duration))
            seek.set(pos)
        elapsed.set(fmt(pos)+" / "+fmt(player.duration))
        path = selected_path()
        playbutton.configure(text="\u23f8 Pausar" if player.state=="playing" and path==player.path else "\u25b6 Reproducir")
        root.after(200,tick)
    library.bind("<Double-1>",lambda e:play_selected())
    table.bind("<Double-1>",lambda e:play_selected())
    tabs.bind("<<NotebookTabChanged>>",lambda e:refresh_library() if tabs.select()==str(library_tab) else refresh_history() if tabs.select()==str(history_tab) else None)
    output.trace_add("write",lambda *_:refresh_library())
    info = tk.StringVar(value="Listo para comenzar")
    ttk.Label(frame,textvariable=info).pack(anchor="w",pady=(7,0))
    progress = ttk.Progressbar(frame,mode="determinate")
    progress.pack(fill="x",pady=(2,2))
    job = ttk.Progressbar(frame,mode="determinate",maximum=100)
    job.pack(fill="x",pady=(0,3))
    logs = tk.Text(frame,height=3,bg="#101927",fg="#dbe8ee",font=("Consolas",9),state="disabled",wrap="word")
    logs.pack(fill="x",expand=False)
    events, stop = queue.Queue(), threading.Event()
    bridge_server=[None]
    def ensure_bridge():
        if bridge_server[0] is None: bridge_server[0]=extras.bridge(extras.browser_request)
    def extension_setup(browser="Chrome"):
        try:
            folder=extras.install_extension()
            ensure_bridge()
            root.clipboard_clear(); root.clipboard_append(str(folder))
            if os.name=="nt":
                name="chrome.exe" if browser=="Chrome" else "msedge.exe"
                candidates=[Path(os.environ.get("ProgramFiles",""))/("Google/Chrome/Application" if browser=="Chrome" else "Microsoft/Edge/Application")/name,
                            Path(os.environ.get("ProgramFiles(x86)",""))/("Google/Chrome/Application" if browser=="Chrome" else "Microsoft/Edge/Application")/name,
                            Path(os.environ.get("LOCALAPPDATA",""))/("Google/Chrome/Application" if browser=="Chrome" else "Microsoft/Edge/Application")/name]
                exe=shutil.which(name) or next((str(x) for x in candidates if x.is_file()),None)
                if exe: subprocess.Popen([exe,("chrome" if browser=="Chrome" else "edge")+"://extensions/"])
                else: raise RuntimeError(browser+" no encontrado. Ruta copiada: "+str(folder))
            else: webbrowser.open("chrome://extensions/")
            info.set("Extension preparada; ruta copiada. Vinculacion automatica.")
            win=tk.Toplevel(root); win.title("Instalar MusicAMO en "+browser); win.geometry("580x280"); win.configure(bg=panel)
            ttk.Label(win,text="MusicAMO | Extension",font=("Segoe UI",16,"bold")).pack(pady=(16,8))
            ttk.Label(win,text="1. Activa Modo desarrollador en la pagina de extensiones.\n2. Pulsa Cargar descomprimida (o Recargar si ya esta instalada).\n3. Pega la ruta copiada y selecciona la carpeta.\nNo necesitas ningun codigo. MusicAMO debe estar abierto.",justify="left",wraplength=540).pack(padx=16,pady=6)
            entry=ttk.Entry(win,width=75); entry.insert(0,str(folder)); entry.configure(state="readonly"); entry.pack(padx=16,pady=7)
            def copy_path(): root.clipboard_clear(); root.clipboard_append(str(folder))
            ttk.Button(win,text="Copiar ruta",command=copy_path).pack(pady=4)
        except Exception as e: messagebox.showerror("Extension",str(e),parent=root)
    def extension_menu():
        win=tk.Toplevel(root);win.title("Agregar extension");win.geometry("360x170");win.configure(bg=panel)
        ttk.Label(win,text="Selecciona tu navegador",font=("Segoe UI",13,"bold")).pack(pady=12)
        for name in ("Chrome","Edge"):
            ttk.Button(win,text="Abrir "+name+" | Instalar / reparar",command=lambda n=name:(win.destroy(),extension_setup(n))).pack(fill="x",padx=22,pady=4)
    extbutton.configure(text="Agregar extension al navegador",command=extension_menu)
    if extras.data("extension/manifest.json").exists():
        try:
            extras.install_extension()
            ensure_bridge()
        except OSError as e:
            events.put(("log","Extension: "+str(e)))
    def update_app(manual=False):
        def task():
            try:
                item=extras.check_update()
                if item: events.put(("release",item))
                elif manual: events.put(("notice","Actualizacion","Ya tienes la ultima version."))
            except Exception as e:
                if manual: events.put(("notice","Actualizacion","No hay release accesible: "+str(e)))
        threading.Thread(target=task,daemon=True).start()
    releasebutton.configure(command=lambda:update_app(True))
    def shell_worker():
        events.put(("shell",extras.shell_status()+"  |  "+("EXE portatil / instalado" if getattr(sys,"frozen",False) else "Python "+sys.version.split()[0])+"  |  "+("Arrastrar y soltar activo" if dnd else "Sin arrastrar y soltar")))
    threading.Thread(target=shell_worker,daemon=True).start()
    active = {"thread":None,"process":None,"row":None,"done":0}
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
            lbl.configure(text=("\u2713 " if version else "\u2717 ") + name + ("  " + version[:24] if version else "  Falta"), fg=accent if version else "#ff8594")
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
        selected_quality=quality.get()
        stop.clear()
        table.delete(*table.get_children())
        active["row"] = None
        active["done"] = 0
        job.configure(value=0)
        for i,url in enumerate(links):
            table.insert("","end",iid=str(i),values=(url,"Pendiente","0%"))
        progress.configure(maximum=100,value=0)
        startbutton.configure(state="disabled")
        updatebutton.configure(state="disabled")
        stopbutton.configure(state="normal")
        info.set("Preparando dependencias...")
        def work():
            try:
                failures = core.run_queue(links,folder,lambda s:events.put(("log",s)),lambda i,s:events.put(("status",i,s)),stop.is_set,proc,quality=selected_quality)
                events.put(("deps",core.dependency_status(),None))
                events.put(("done","Cancelado" if stop.is_set() else "Finalizado: "+str(failures)+" enlace(s) con error"))
            except Exception as e:
                events.put(("log",str(e)))
                events.put(("done","Error: "+str(e)))
        active["thread"] = threading.Thread(target=work,daemon=True)
        active["thread"].start()
    startbutton = ttk.Button(bar,text="Descargar MP3",command=start,style="Accent.TButton")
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
                match = re.search(r"\[download\]\s+([0-9.]+)%",e[1])
                if match and active["row"] is not None:
                    pct = min(100,float(match.group(1)))
                    job.configure(value=pct)
                    table.set(str(active["row"]),"pct",f"{pct:.0f}%")
                elif "[ExtractAudio]" in e[1] and active["row"] is not None:
                    table.set(str(active["row"]),"state","Convirtiendo")
            elif e[0]=="shell":
                medium.set(e[1])
            elif e[0]=="notice":
                messagebox.showinfo(e[1],e[2],parent=root)
            elif e[0]=="duplicates":
                pairs=e[2]
                if not pairs: messagebox.showinfo("Duplicados","No hay archivos identicos.",parent=root)
                elif messagebox.askyesno("Duplicados",f"Mover {len(pairs)} archivos identicos a Duplicados-recuperables? No se borraran.",parent=root):
                    player.stop()
                    try:
                        n=extras.quarantine(e[1],pairs); refresh_library(); info.set(f"{n} duplicados recuperables")
                    except Exception as ex: messagebox.showerror("Duplicados",str(ex),parent=root)
            elif e[0]=="release":
                item=e[1]
                if messagebox.askyesno("Actualizacion","Disponible "+item[0]+". Descargar instalador oficial?",parent=root):
                    def task(item=item):
                        try: events.put(("installer",extras.fetch_update(item,lambda m:events.put(("log",m)))))
                        except Exception as ex: events.put(("notice","Actualizacion",str(ex)))
                    threading.Thread(target=task,daemon=True).start()
            elif e[0]=="installer":
                if not (active["thread"] and active["thread"].is_alive()) and messagebox.askyesno("Actualizacion","Instalador verificado. Cerrar y actualizar?",parent=root):
                    subprocess.Popen([str(e[1])]); close(); return
            elif e[0]=="deps":
                show_deps(e[1])
                if e[2]: dep_info.set("Actualizacion incompleta: revisa el registro")
            elif e[0]=="status":
                iid, state = str(e[1]), e[2]
                table.set(iid,"state",state)
                if state=="Descargando":
                    active["row"]=iid
                    job.configure(value=0)
                    table.item(iid,tags=("busy",))
                if state in ("Ya existe","Finalizado","Error","HTTP 403","Cancelado"):
                    active["done"] += 1
                    progress.configure(value=100*active["done"]/max(1,len(table.get_children())))
                    active["row"]=None
                    ok = state in ("Ya existe","Finalizado")
                    table.item(iid,tags=("ok" if ok else "bad",))
                    table.set(iid,"pct","100%" if ok else "-")
                    job.configure(value=100 if ok else 0)
                    if ok:
                        refresh_library()
                        if not table.selection(): table.selection_set(iid)
                info.set(e[2])
            else:
                info.set(e[1])
                startbutton.configure(state="normal")
                stopbutton.configure(state="disabled")
                updatebutton.configure(state="normal")
                refresh_history()
        for _ in range(50):
            try: action,url,future=extras.BROWSER_REQUESTS.get_nowait()
            except queue.Empty: break
            if not future.set_running_or_notify_cancel(): continue
            try:
                state=extras.link_state(url,editor.get("1.0","end"),Path(output.get() or core.DEFAULT_OUTPUT))
                if action=="add" and state=="missing":
                    before=editor.get("1.0","end-1c")
                    try: append_links(url)
                    except Exception:
                        editor.delete("1.0","end"); editor.insert("1.0",before)
                        raise
                    state=extras.link_state(url,editor.get("1.0","end"),Path(output.get() or core.DEFAULT_OUTPUT))
                    info.set("Enlace recibido desde navegador")
                future.set_result(state)
            except Exception as ex: future.set_exception(RuntimeError(str(ex)))
        for _ in range(100):
            try: url=extras.INBOX.get_nowait()
            except queue.Empty: break
            append_links(url); info.set("Enlace recibido desde navegador")
        root.after(100,drain)
    def close():
        if active["thread"] and active["thread"].is_alive():
            if not messagebox.askyesno("MusicAMO","Cancelar el trabajo y cerrar?"):
                return
            cancel()
        player.close()
        if bridge_server[0]: bridge_server[0].shutdown(); bridge_server[0].server_close()
        root.destroy()
    root.protocol("WM_DELETE_WINDOW",close)
    updatebutton.configure(command=lambda:check_deps(True))
    root.after(100,drain)
    root.after(150,check_deps)
    root.after(2500,update_app)
    root.after(200,tick)
    refresh_library()
    if lib_paths:
        tabs.select(library_tab)
        library.selection_set(next(iter(lib_paths)))
    root.mainloop()

if __name__=="__main__":
    core.ensure_root()
    parser=argparse.ArgumentParser(description="MusicAMO")
    parser.add_argument("--cli",action="store_true")
    parser.add_argument("--quality",choices=["128K","192K","256K","320K"],default="192K")
    parser.add_argument("--links",default=str(core.LINKS))
    parser.add_argument("--output",default=str(core.DEFAULT_OUTPUT))
    parser.add_argument("--self-test",action="store_true")
    parser.add_argument("--player-test",action="store_true")
    args=parser.parse_args()
    if args.self_test:
        assert core.normalize("https://youtu.be/abcdefghijk")=="https://www.youtube.com/watch?v=abcdefghijk"
        sys.exit(0)
    if args.player_test:
        os.environ["SDL_AUDIODRIVER"]="dummy"
        import time
        files=sorted(core.DEFAULT_OUTPUT.glob("*.mp3"))
        assert files
        p=Player()
        try:
            p.play(files[0]); time.sleep(.2)
            assert p.mixer.music.get_busy() and p.position()>0
            p.toggle(); assert p.state=="paused"
            p.toggle(); assert p.state=="playing"
            p.seek(10); assert p.position()>=10
            p.stop(); assert not p.mixer.music.get_busy()
        finally: p.close()
        sys.exit(0)
    if args.cli:
        sys.exit(cli(args))
    gui()
