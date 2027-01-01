import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from PIL import Image, ImageTk, ImageEnhance, ImageOps
from pathlib import Path
import json
import numpy as np

APP = "Mini-Art by Daryl"
CONFIG = Path.home() / ".mini_art_by_daryl_presets.json"
DEFAULTS = {
    "Mini-Art Classic": {"contrast":1.10,"brightness":1.01,"gamma":0.98,"sharpness":1.12,"vignette":0.10,"bw":1.0},
    "Mini-Art Soft": {"contrast":0.94,"brightness":1.04,"gamma":1.04,"sharpness":1.02,"vignette":0.04,"bw":1.0},
    "Mini-Art Dramatic": {"contrast":1.28,"brightness":0.98,"gamma":0.94,"sharpness":1.18,"vignette":0.20,"bw":1.0},
    "Mini-Art Fine Detail": {"contrast":1.13,"brightness":1.00,"gamma":0.98,"sharpness":1.35,"vignette":0.08,"bw":1.0},
    "Mini-Art Minimal": {"contrast":0.88,"brightness":1.07,"gamma":1.06,"sharpness":1.00,"vignette":0.02,"bw":1.0},
    "Mini-Art Seascape": {"contrast":1.04,"brightness":1.03,"gamma":1.01,"sharpness":1.16,"vignette":0.12,"bw":1.0},
}
PARAMS=("contrast","brightness","gamma","sharpness","vignette","bw")
RANGES={"contrast":(0.5,1.8),"brightness":(0.6,1.4),"gamma":(0.65,1.5),"sharpness":(0.5,2.5),"vignette":(0,0.6),"bw":(0,1)}
LABELS={"contrast":"Contrast","brightness":"Helderheid","gamma":"Middentonen","sharpness":"Scherpte","vignette":"Vignettering","bw":"Zwart-wit"}
BG="#17191d"; PANEL="#202329"; FIELD="#2b2f36"; FG="#eeeeee"; MUTED="#aeb4bd"; ACCENT="#a9bacb"

def load_custom():
    try:
        d=json.loads(CONFIG.read_text(encoding="utf-8"))
        return d if isinstance(d,dict) else {}
    except Exception: return {}

def sky_long_exposure(image, amount=0.72):
    """Heuristic sky mask plus fast horizontal cloud smoothing; no external model required."""
    arr=np.asarray(image.convert("RGB"),dtype=np.float32)
    h,w,_=arr.shape
    if h < 8 or w < 8: return image
    r,g,b=arr[:,:,0],arr[:,:,1],arr[:,:,2]
    # Sky candidates are preferentially blue/cyan or bright and low-saturation near the upper image.
    mx=arr.max(axis=2); mn=arr.min(axis=2)
    blue=((b-r)>7)&((b-g)>-12)
    bright=(mx>150)&((mx-mn)<78)
    yy=np.linspace(1.0,0.0,h,dtype=np.float32)[:,None]
    mask=((blue|bright)&(yy>0.28)).astype(np.float32)
    # Feather the mask to avoid a hard horizon. Small separable box smoothing.
    for axis in (0,1):
        mask=np.apply_along_axis(lambda v: np.convolve(np.pad(v,(5,5),mode="edge"),np.ones(11,dtype=np.float32)/11,mode="valid"),axis,mask)
    radius=max(8,min(42,int(w*0.025)))
    padded=np.pad(arr,((0,0),(radius,radius),(0,0)),mode="edge")
    cs=np.concatenate([np.zeros((h,1,3),dtype=np.float32),np.cumsum(padded,axis=1)],axis=1)
    blurred=(cs[:,2*radius+1:,:]-cs[:,:-(2*radius+1),:])/(2*radius+1)
    m=np.clip(mask*amount,0,1)[:,:,None]
    out=arr*(1-m)+blurred*m
    return Image.fromarray(np.uint8(np.clip(out,0,255)),"RGB")

def render(source, settings, strength=1.0, sky_effect=False):
    img=source.convert("RGB")
    gray=ImageOps.grayscale(img).convert("RGB")
    img=Image.blend(img,gray,max(0,min(1,settings["bw"]*strength)))
    def mix(v): return 1+(v-1)*strength
    img=ImageEnhance.Contrast(img).enhance(mix(settings["contrast"]))
    img=ImageEnhance.Brightness(img).enhance(mix(settings["brightness"]))
    gamma=mix(settings["gamma"])
    lut=[max(0,min(255,round((i/255)**(1/gamma)*255))) for i in range(256)]
    img=img.point(lut*3)
    img=ImageEnhance.Sharpness(img).enhance(mix(settings["sharpness"]))
    if sky_effect: img=sky_long_exposure(img)
    vig=max(0,min(.6,settings["vignette"]*strength))
    if vig:
        w,h=img.size
        yy,xx=np.ogrid[:h,:w]
        cx,cy=(w-1)/2,(h-1)/2
        d=np.sqrt((xx-cx)**2+(yy-cy)**2)/((cx*cx+cy*cy)**.5 or 1)
        mask=np.clip(1-vig*np.clip((d-.24)/.76,0,1),0,1)
        arr=np.asarray(img,dtype=np.float32)*mask[:,:,None]
        img=Image.fromarray(np.uint8(np.clip(arr,0,255)),"RGB")
    return img

class MiniArt:
    def __init__(self,root):
        self.root=root; root.title(APP+" 2.1"); root.geometry("1320x860"); root.minsize(980,650); root.configure(bg=BG)
        self.original=None; self.path=None; self.photo=None; self.preview_job=None
        self.custom=load_custom(); self.presets={**DEFAULTS,**self.custom}
        self.preset=tk.StringVar(value="Mini-Art Classic"); self.strength=tk.DoubleVar(value=100); self.compare=tk.DoubleVar(value=100)
        self.values={k:tk.DoubleVar(value=v) for k,v in DEFAULTS["Mini-Art Classic"].items()}
        self.sky_enabled=tk.BooleanVar(value=False)
        self.status=tk.StringVar(value="Open een foto om te beginnen."); self.fullscreen=False
        self.ui(); self.load_preset()
    def ui(self):
        s=ttk.Style(); s.theme_use("clam")
        s.configure(".",background=BG,foreground=FG,font=("Segoe UI",10))
        s.configure("TFrame",background=BG); s.configure("Panel.TFrame",background=PANEL)
        s.configure("TLabel",background=BG,foreground=FG); s.configure("Panel.TLabel",background=PANEL,foreground=FG)
        s.configure("Head.TLabel",background=BG,foreground=FG,font=("Segoe UI",21,"bold"))
        s.configure("TButton",background=FIELD,foreground=FG,padding=(10,7),borderwidth=0)
        s.map("TButton",background=[("active","#3a414b"),("pressed","#414b58")],foreground=[("disabled",MUTED)])
        s.configure("TCombobox",fieldbackground=FIELD,background=FIELD,foreground=FG,arrowcolor=FG)
        s.map("TCombobox",fieldbackground=[("readonly",FIELD)],selectbackground=[("readonly",FIELD)],selectforeground=[("readonly",FG)])
        s.configure("Horizontal.TScale",background=PANEL,troughcolor="#424750")
        s.configure("TSeparator",background="#3b4048")
        head=ttk.Frame(self.root,padding=16); head.pack(fill="x")
        ttk.Label(head,text="MINI-ART",style="Head.TLabel").pack(side="left")
        ttk.Label(head,text="BY DARYL  ·  FINE-ART PHOTO LAB",foreground=MUTED).pack(side="left",padx=14)
        ttk.Button(head,text="Foto openen",command=self.open_photo).pack(side="right",padx=4)
        ttk.Button(head,text="Opslaan als…",command=self.save_photo).pack(side="right",padx=4)
        main=ttk.Frame(self.root,padding=(16,4,16,12)); main.pack(fill="both",expand=True)
        self.canvas=tk.Label(main,bg="#101114",fg=MUTED,text="Open een foto om te beginnen",font=("Segoe UI",12),bd=0)
        self.canvas.pack(side="left",fill="both",expand=True,padx=(0,16))
        panel=ttk.Frame(main,style="Panel.TFrame",padding=16,width=320); panel.pack(side="right",fill="y"); panel.pack_propagate(False)
        ttk.Label(panel,text="VOORINSTELLING",style="Panel.TLabel",font=("Segoe UI",9,"bold")).pack(anchor="w")
        self.combo=ttk.Combobox(panel,textvariable=self.preset,values=list(self.presets),state="readonly")
        self.combo.pack(fill="x",pady=(6,12)); self.combo.bind("<<ComboboxSelected>>",lambda e:self.load_preset())
        ttk.Label(panel,text="Effectsterkte",style="Panel.TLabel").pack(anchor="w")
        self.strlabel=ttk.Label(panel,text="100%",style="Panel.TLabel"); self.strlabel.pack(anchor="e")
        ttk.Scale(panel,from_=0,to=100,variable=self.strength,command=lambda v:self.schedule_refresh()).pack(fill="x")
        ttk.Separator(panel).pack(fill="x",pady=12)
        ttk.Label(panel,text="HANDMATIGE INSTELLINGEN",style="Panel.TLabel",font=("Segoe UI",9,"bold")).pack(anchor="w")
        self.value_labels={}
        for k in PARAMS:
            row=ttk.Frame(panel,style="Panel.TFrame"); row.pack(fill="x",pady=5)
            ttk.Label(row,text=LABELS[k],style="Panel.TLabel",width=13).pack(side="left")
            lo,hi=RANGES[k]
            ttk.Scale(row,from_=lo,to=hi,variable=self.values[k],command=lambda v:self.schedule_refresh()).pack(side="left",fill="x",expand=True)
            lab=ttk.Label(row,text="",style="Panel.TLabel",width=5); lab.pack(side="right"); self.value_labels[k]=lab
        ttk.Separator(panel).pack(fill="x",pady=12)
        ttk.Label(panel,text="LUCHTBEWERKING",style="Panel.TLabel",font=("Segoe UI",9,"bold")).pack(anchor="w")
        ttk.Checkbutton(panel,text="Lange sluitertijd – wolken",variable=self.sky_enabled,command=self.refresh,style="Dark.TCheckbutton").pack(anchor="w",pady=5)
        s.configure("Dark.TCheckbutton",background=PANEL,foreground=FG,selectcolor=FIELD)
        ttk.Label(panel,text="Vervaagt wolken horizontaal voor een zacht, minimalistisch effect.",style="Panel.TLabel",wraplength=275,foreground=MUTED).pack(anchor="w")
        ttk.Separator(panel).pack(fill="x",pady=12)
        ttk.Label(panel,text="VERGELIJKING",style="Panel.TLabel",font=("Segoe UI",9,"bold")).pack(anchor="w")
        ttk.Label(panel,text="Links = origineel, rechts = bewerkt",style="Panel.TLabel").pack(anchor="w")
        ttk.Scale(panel,from_=0,to=100,variable=self.compare,command=lambda v:self.schedule_refresh()).pack(fill="x",pady=(4,8))
        btn=ttk.Frame(panel,style="Panel.TFrame"); btn.pack(fill="x",pady=8)
        ttk.Button(btn,text="Preset opslaan",command=self.save_preset).pack(side="left",expand=True,fill="x",padx=(0,3))
        ttk.Button(btn,text="Reset",command=self.load_preset).pack(side="left",expand=True,fill="x",padx=(3,0))
        ttk.Button(panel,text="Volledig scherm (F11)",command=self.toggle_fullscreen).pack(fill="x",pady=(6,0))
        status=ttk.Label(self.root,textvariable=self.status,anchor="w",padding=8,background="#111317",foreground=MUTED); status.pack(fill="x")
        self.root.bind("<F11>",lambda e:self.toggle_fullscreen()); self.root.bind("<Escape>",lambda e:self.exit_fullscreen())
    def settings(self):return {k:float(self.values[k].get()) for k in PARAMS}
    def load_preset(self):
        d=self.presets.get(self.preset.get(),DEFAULTS["Mini-Art Classic"])
        for k in PARAMS:self.values[k].set(d.get(k,DEFAULTS["Mini-Art Classic"][k]))
        self.refresh()
    def open_photo(self):
        f=filedialog.askopenfilename(filetypes=[("Afbeeldingen","*.jpg *.jpeg *.png *.tif *.tiff *.bmp *.webp")])
        if not f:return
        try:
            self.original=Image.open(f).convert("RGB"); self.path=Path(f)
            self.status.set(f"{self.path.name} · {self.original.width} × {self.original.height}")
            self.compare.set(100); self.refresh()
        except Exception as e:messagebox.showerror("Openen mislukt",str(e))
    def schedule_refresh(self):
        if self.preview_job: self.root.after_cancel(self.preview_job)
        self.preview_job=self.root.after(90,self.refresh)
    def refresh(self):
        self.preview_job=None
        self.strlabel.config(text=f"{self.strength.get():.0f}%")
        for k in PARAMS:self.value_labels[k].config(text=f"{self.values[k].get():.2f}")
        if self.original is None:return
        preview=self.original.copy(); preview.thumbnail((850,700),Image.Resampling.LANCZOS)
        edited=render(preview,self.settings(),self.strength.get()/100,self.sky_enabled.get())
        split=int(preview.width*self.compare.get()/100); shown=preview.copy()
        if split:shown.paste(edited.crop((0,0,split,preview.height)),(0,0))
        from PIL import ImageDraw
        ImageDraw.Draw(shown).line((split,0,split,preview.height),fill=(190,200,210),width=2)
        self.photo=ImageTk.PhotoImage(shown); self.canvas.config(image=self.photo,text="")
    def save_photo(self):
        if self.original is None:messagebox.showinfo("Geen foto","Open eerst een foto.");return
        initial=(self.path.stem if self.path else "foto")+"_mini-art.jpg"
        f=filedialog.asksaveasfilename(initialfile=initial,defaultextension=".jpg",filetypes=[("JPEG","*.jpg"),("PNG","*.png"),("TIFF","*.tif")])
        if not f:return
        try:
            out=render(self.original,self.settings(),self.strength.get()/100,self.sky_enabled.get()); ext=Path(f).suffix.lower()
            if ext==".png":out.save(f,optimize=True)
            elif ext in (".tif",".tiff"):out.save(f,compression="tiff_lzw")
            else:out.save(f,quality=96,subsampling=0)
            self.status.set("Opgeslagen: "+Path(f).name);messagebox.showinfo("Klaar","De bewerkte foto is opgeslagen.")
        except Exception as e:messagebox.showerror("Opslaan mislukt",str(e))
    def save_preset(self):
        name=simpledialog.askstring("Preset opslaan","Naam van je eigen preset:",parent=self.root)
        if not name or not name.strip():return
        self.custom[name.strip()]=self.settings()
        try:
            CONFIG.write_text(json.dumps(self.custom,indent=2,ensure_ascii=False),encoding="utf-8")
            self.presets={**DEFAULTS,**self.custom};self.combo["values"]=list(self.presets);self.preset.set(name.strip())
            self.status.set("Eigen preset opgeslagen: "+name.strip())
        except Exception as e:messagebox.showerror("Preset opslaan mislukt",str(e))
    def toggle_fullscreen(self):
        self.fullscreen=not self.fullscreen;self.root.attributes("-fullscreen",self.fullscreen)
    def exit_fullscreen(self):
        if self.fullscreen:self.fullscreen=False;self.root.attributes("-fullscreen",False)

if __name__=="__main__":
    root=tk.Tk();MiniArt(root);root.mainloop()
