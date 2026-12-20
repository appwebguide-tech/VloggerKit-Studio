import tkinter as tk
from tkinter import ttk,filedialog,messagebox
import os,threading,sys,subprocess,webbrowser
from pathlib import Path
import media as m
import support
support.hooks("Editor")
root=tk.Tk();root.title('VloggerKit Studio   /   Cut room');root.geometry('880x710')
if os.name=='nt': root.iconbitmap(default=str(Path(__file__).with_name('VloggerKit.ico')))
m.RECORD.mkdir(parents=True,exist_ok=True)
style=ttk.Style();style.theme_use('clam');style.configure('TButton',padding=7)
src=tk.StringVar();voice=tk.StringVar();status=tk.StringVar(value='Choose a clip. Each export creates a new file beside the original.')
if len(sys.argv)==2 and Path(sys.argv[1]).is_file():
    src.set(sys.argv[1])
    status.set('Loaded '+Path(sys.argv[1]).name+' • Enter start and end in seconds. Export saves a new copy.')
def folder():os.startfile(str(Path(src.get()).parent if src.get() else m.RECORD))
def choose(var):
    p=filedialog.askopenfilename(initialdir=m.RECORD)
    if p:var.set(p)
def row(parent):
    f=ttk.Frame(parent);f.pack(fill='x',padx=10,pady=6);return f
def button(f,text,cmd):ttk.Button(f,text=text,command=cmd).pack(side='left',padx=3)
def line(f,text):ttk.Label(f,text=text,wraplength=785).pack(side='left',padx=4)
def field(f,name,default,values=None,width=8):
    line(f,name);v=tk.StringVar(value=default)
    widget=ttk.Combobox(f,textvariable=v,values=values,state='readonly',width=width) if values else ttk.Entry(f,textvariable=v,width=width)
    widget.pack(side='left');return v
def select(f,name,v):
    button(f,name,lambda:choose(v));ttk.Entry(f,textvariable=v).pack(side='left',fill='x',expand=True)
ttk.Label(root,text='VloggerKit Studio   /   Cut room',font=('Segoe UI',19,'bold')).pack(anchor='w',padx=14,pady=10)
f=row(root);select(f,'Choose source',src);button(f,'Play',lambda:os.startfile(src.get()));button(f,'Folder',folder)
busy=False
def job(fn,source=True,callback=None):
    global busy
    if busy:return
    p=Path(src.get())
    if source and not p.is_file():return messagebox.showinfo('Source','Choose a file first.')
    busy=True;status.set('Working locally… Keep this window open.')
    def finish(value,error):
        global busy
        busy=False;status.set(str(value))
        if error:messagebox.showerror('Job failed',str(value))
        elif callback:callback(value)
    def worker():
        try:root.after(0,finish,fn(p),False)
        except Exception as e:
            support.record('Editor',e);root.after(0,finish,str(e),True)
    threading.Thread(target=worker,daemon=True).start()
book=ttk.Notebook(root);book.pack(padx=12,pady=10,fill='both',expand=True)
def tab(title):
    f=ttk.Frame(book);book.add(f,text=title);return f
tools=row(root)
for title,module in [('Dependencies','manager.py'),('Report a problem','support.py')]:
    button(tools,title,lambda name=module:subprocess.Popen([sys.executable,str(m.HOME/name)]))
a=tab('Trim & export');b=tab('Captions');c=tab('Publishing');d=tab('Recovery')
line(row(a),'Use seconds. End 0 keeps the rest. Zoom is 1–4×. X and Y are crop anchors from 0 to 1.')
f=row(a);one=field(f,'Start','0');end=field(f,'End','0');zoom=field(f,'Zoom','1');x=field(f,'X','0.5');y=field(f,'Y','0.5')
f=row(a);enc=field(f,'Encoder','Auto',['Auto','libx264','h264_nvenc','h264_qsv','h264_amf'],14);denoise=tk.BooleanVar();ttk.Checkbutton(f,text='Reduce noise',variable=denoise).pack(side='left')
select(row(a),'Replace audio',voice)
line(row(a),'Optional replacement audio starts at project time zero. Clear the path to retain the original.')
def render(short):
    data=(one.get(),end.get(),zoom.get(),x.get(),y.get(),enc.get(),denoise.get(),voice.get())
    job(lambda p:m.export(p,float(data[0]),float(data[1]),short,data[5],float(data[2]),float(data[3]),float(data[4]),data[6],data[7]))
f=row(a);button(f,'Landscape MP4',lambda:render(False));button(f,'Vertical MP4',lambda:render(True));button(f,'Lossless remux to MKV',lambda:job(m.remux));button(f,'Pack audio tracks',lambda:job(m.package_tracks))
def audio_cut():
    start,stop=one.get(),end.get()
    job(lambda p:m.audio_trim(p,float(start),float(stop)))
button(row(a),'Export trimmed audio as WAV',audio_cut)
line(row(a),'For editable click zoom, choose Screen.webm from a take with Notes. Adjust coordinates or times in the JSON sidecar, then render a new copy. Use zoom 1 to keep only the ring. Requires OpenCV.')
def editnotes():
    p=Path(src.get()).with_name('Notes.json') if src.get() else None
    if p and p.exists():subprocess.Popen(['notepad.exe',str(p)])
    else:messagebox.showinfo('Notes','Select a take with Notes.json first.')
def replay():
    try:v=float(zoom.get());assert 1<=v<=4
    except: return messagebox.showinfo('Zoom','Use 1 to 4')
    s=ring.get();job(lambda p:m.replay(p,v,s))
f=row(a);button(f,'Edit click list',editnotes);ring=field(f,'Cue','ring',['ring','off']);button(f,'Render click zoom',replay)
line(row(a),'Privacy scan creates a separate review copy with suggested redactions. Check every frame before sharing.')
def privacy(p):
    from privacy import redact
    return redact(p)
button(row(a),'Scan and mask emails / numbers',lambda:job(privacy))
f=row(b);lang=field(f,'Language','Auto',['Auto','Hindi','English']);model=field(f,'Whisper','base',['tiny','base','small'])
def load(p):
    text.delete('1.0','end');text.insert('1.0',Path(p).read_text('utf-8-sig'))
def trans():
    l={'Auto':'','Hindi':'hi','English':'en'}[lang.get()];s=model.get()
    job(lambda p:m.transcribe(p,l,s),callback=load)
def save():
    p=filedialog.asksaveasfilename(defaultextension='.srt',initialfile=Path(src.get()).stem+'-captions-reviewed.srt',initialdir=Path(src.get()).parent)
    if p:Path(p).write_text(text.get('1.0','end-1c'),'utf8')
def read():
    p=filedialog.askopenfilename(filetypes=[('Captions','*.srt')])
    if p:load(p)
button(f,'Transcribe',trans);button(f,'Load SRT',read);button(f,'Save as',save)
line(row(b),'Review timestamps and wording. Filler candidates go in a companion text file. First transcription downloads the selected multilingual model.')
text=tk.Text(b,wrap='word',font=('Segoe UI',11));text.pack(padx=10,pady=8,fill='both',expand=True)
topic=field(row(c),'Topic','',width=60)
def plan():
    t=topic.get();job(lambda p:m.plan(p,t))
def thumb():
    t=one.get();job(lambda p:m.thumbnail(p,float(t)))
def short():
    e=enc.get();job(lambda p:m.smart_short(p,e))
f=row(c);button(f,'Draft title, intro & chapters',plan);button(f,'Thumbnail at trim start',thumb);button(f,'Suggest 3 covers',lambda:job(m.covers));button(f,'Auto Short',short)
line(row(c),'Generate captions first for a transcript-based introduction review. Auto Short exports up to 30 seconds around frequent clicks, or the opening without notes. Check framing manually.')
button(row(c),'Open YouTube Studio',lambda:webbrowser.open('https://studio.youtube.com/'))
button(row(c),'Get OBS Studio',lambda:webbrowser.open('https://obsproject.com/download'))
line(row(c),'Manage scheduling, chat, subscribers and analytics directly in official YouTube Studio. OBS is installed separately.')
line(row(d),'After an interruption, close the recording helper before recovery. Unfinished files remain intact. Recovery scans the takes folder and attempts a fresh MKV copy for every partial recording.')
button(row(d),'Recover partial takes',lambda:job(lambda _:m.recover(),False))
button(row(d),'Detect silence & levels',lambda:job(m.analyse))
line(row(d),'For multi-track MKV, choose Combined.webm and use Pack audio tracks. Existing Voice, Music, Clicks and Screen audio are included when available.')
ttk.Label(root,textvariable=status,wraplength=820).pack(fill='x',padx=16,pady=12)
root.protocol('WM_DELETE_WINDOW',lambda:messagebox.showinfo('Job running','Wait until the job finishes.') if busy else root.destroy())
root.mainloop()
