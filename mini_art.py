import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
from PIL import Image, ImageTk, ImageEnhance, ImageOps, ImageDraw
from pathlib import Path
import json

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

def load_custom():
    try:
        d=json.loads(CONFIG.read_text(encoding="utf-8"))
        return d if isinstance(d,dict) else {}
    except Exception: return {}

def render(source, settings, strength=1.0):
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
    vig=max(0,min(.6,settings["vignette"]*strength))
    if vig:
        w,h=img.size
        mask=Image.new("L",(w,h),255); p=mask.load()
        cx,cy=(w-1)/2,(h-1)/2; md=(cx*cx+cy*cy)**.5 or 1
        for y in range(h):
            for x in range(w):
                d=(((x-cx)**2+(y-cy)**2)**.5)/md
                p[x,y]=int(255*(1-vig*max(0,min(1,(d-.24)/.76))))
        img=Image.composite(img,Image.new("RGB",(w,h),"black"),mask)
    return img

class MiniArt:
    def __init__(self,root):
        self.root=root; root.title(APP+" 2.0"); root.geometry("1240x820"); root.minsize(900,620)
        self.original=None; self.path=None; self.photo=None
        self.custom=load_custom(); self.presets={**DEFAULTS,**self.custom}
        self.preset=tk.StringVar(value="Mini-Art Classic"); self.strength=tk.DoubleVar(value=100); self.compare=tk.DoubleVar(value=100)
        self.values={k:tk.DoubleVar(value=v) for k,v in DEFAULTS["Mini-Art Classic"].items()}
        self.status=tk.StringVar(value="Open een foto om te beginnen."); self.fullscreen=False
        self.ui(); self.load_preset()
    def ui(self):
        s=ttk.Style()
        try:s.theme_use("clam")
        except tk.TclError:pass
        s.configure("Head.TLabel",font=("Segoe UI",19,"bold"))
        head=ttk.Frame(self.root,padding=14); head.pack(fill="x")
        ttk.Label(head,text="MINI-ART",style="Head.TLabel").pack(side="left")
        ttk.Label(head,text="BY DARYL  ·  FINE-ART PHOTO LAB").pack(side="left",padx=12)
        ttk.Button(head,text="Foto openen",command=self.open_photo).pack(side="right",padx=4)
        ttk.Button(head,text="Opslaan als…",command=self.save_photo).pack(side="right",padx=4)
        main=ttk.Frame(self.root,padding=14); main.pack(fill="both",expand=True)
        self.canvas=tk.Label(main,bg="#191919",fg="#eee",text="Open een foto om te beginnen",font=("Segoe UI",12))
        self.canvas.pack(side="left",fill="both",expand=True,padx=(0,14))
        panel=ttk.Frame(main,width=300); panel.pack(side="right",fill="y"); panel.pack_propagate(False)
        ttk.Label(panel,text="Voorinstelling",font=("Segoe UI",11,"bold")).pack(anchor="w")
        self.combo=ttk.Combobox(panel,textvariable=self.preset,values=list(self.presets),state="readonly")
        self.combo.pack(fill="x"); self.combo.bind("<<ComboboxSelected>>",lambda e:self.load_preset())
        ttk.Label(panel,text="Effectsterkte").pack(anchor="w",pady=(12,0))
        self.strlabel=ttk.Label(panel,text="100%"); self.strlabel.pack(anchor="e")
        ttk.Scale(panel,from_=0,to=100,variable=self.strength,command=lambda v:self.refresh()).pack(fill="x")
        ttk.Separator(panel).pack(fill="x",pady=10)
        ttk.Label(panel,text="Handmatige instellingen",font=("Segoe UI",11,"bold")).pack(anchor="w")
        self.value_labels={}
        for k in PARAMS:
            row=ttk.Frame(panel); row.pack(fill="x",pady=4)
            ttk.Label(row,text=LABELS[k],width=13).pack(side="left")
            lo,hi=RANGES[k]
            ttk.Scale(row,from_=lo,to=hi,variable=self.values[k],command=lambda v:self.refresh()).pack(side="left",fill="x",expand=True)
            lab=ttk.Label(row,width=5); lab.pack(side="right"); self.value_labels[k]=lab
        ttk.Separator(panel).pack(fill="x",pady=10)
        ttk.Label(panel,text="Vergelijking").pack(anchor="w")
        ttk.Label(panel,text="Links = origineel, rechts = bewerkt",wraplength=270).pack(anchor="w")
        ttk.Scale(panel,from_=0,to=100,variable=self.compare,command=lambda v:self.refresh()).pack(fill="x")
        btn=ttk.Frame(panel); btn.pack(fill="x",pady=10)
        ttk.Button(btn,text="Preset opslaan",command=self.save_preset).pack(side="left",expand=True,fill="x",padx=(0,3))
        ttk.Button(btn,text="Reset",command=self.load_preset).pack(side="left",expand=True,fill="x",padx=(3,0))
        ttk.Button(panel,text="Volledig scherm (F11)",command=self.toggle_fullscreen).pack(fill="x")
        ttk.Label(self.root,textvariable=self.status,anchor="w",padding=7,relief="sunken").pack(fill="x")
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
    def refresh(self):
        self.strlabel.config(text=f"{self.strength.get():.0f}%")
        for k in PARAMS:self.value_labels[k].config(text=f"{self.values[k].get():.2f}")
        if self.original is None:return
        preview=self.original.copy(); preview.thumbnail((850,700),Image.Resampling.LANCZOS)
        edited=render(preview,self.settings(),self.strength.get()/100)
        split=int(preview.width*self.compare.get()/100); shown=preview.copy()
        if split:shown.paste(edited.crop((0,0,split,preview.height)),(0,0))
        ImageDraw.Draw(shown).line((split,0,split,preview.height),fill=(235,235,235),width=2)
        self.photo=ImageTk.PhotoImage(shown); self.canvas.config(image=self.photo,text="")
    def save_photo(self):
        if self.original is None:messagebox.showinfo("Geen foto","Open eerst een foto.");return
        initial=(self.path.stem if self.path else "foto")+"_mini-art.jpg"
        f=filedialog.asksaveasfilename(initialfile=initial,defaultextension=".jpg",filetypes=[("JPEG","*.jpg"),("PNG","*.png"),("TIFF","*.tif")])
        if not f:return
        try:
            out=render(self.original,self.settings(),self.strength.get()/100); ext=Path(f).suffix.lower()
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
