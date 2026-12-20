"""Native recorder and local playback for Windows."""
import ctypes
import os
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from pathlib import Path
from PIL import ImageTk
import av
import mss
import pyaudiowpatch as pa
from native_capture import Take, RECORD, user

HOME = Path(__file__).resolve().parent
BG, PANEL, WHITE, MINT = '#101722','#1b293c','#f2f6fc','#61efca'


def playback(root,path):
    win = tk.Toplevel(root)
    win.title('Review  /  '+str(path))
    win.configure(bg=BG)
    label = tk.Label(win,bg=BG,fg=WHITE,text='Opening recording…')
    label.pack()
    stopped = threading.Event()
    def close():
        stopped.set()
        win.destroy()
    win.protocol('WM_DELETE_WINDOW',close)
    def play():
        engine = stream = None
        try:
            with av.open(str(path)) as video:
                start = None
                for frame in video.decode():
                    if stopped.is_set():
                        return
                    if start is None:
                        start = time.perf_counter()
                    if isinstance(frame,av.AudioFrame):
                        if stream is None:
                            engine = pa.PyAudio()
                            stream = engine.open(format=pa.paInt16,rate=48000,channels=2,output=True)
                            convert = av.AudioResampler(format='s16',layout='stereo',rate=48000)
                        for chunk in convert.resample(frame):
                            stream.write(bytes(chunk.planes[0])[:chunk.samples*4])
                    else:
                        delay = start+(frame.time or 0)-time.perf_counter()
                        if delay<-.2:
                            continue
                        if stopped.wait(max(0,delay)):
                            return
                        image = frame.to_image()
                        image.thumbnail((960,600))
                        def show(im=image):
                            if not stopped.is_set():
                                label.image = ImageTk.PhotoImage(im)
                                label.configure(image=label.image)
                        root.after(0,show)
                # A final still frame can have a long presentation duration.
                if start is not None and video.duration:
                    stopped.wait(max(0,start+video.duration/av.time_base-time.perf_counter()))
            if not stopped.is_set():
                root.after(0,lambda: win.title('Playback complete') if not stopped.is_set() else None)
        except Exception as e:
            if not stopped.is_set():
                root.after(0,lambda s=str(e):messagebox.showerror('Playback',s))
        finally:
            if stream:
                stream.close()
            if engine:
                engine.terminate()
    threading.Thread(target=play,daemon=True).start()


def main():
    try:
        user.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    except AttributeError:
        user.SetProcessDPIAware()
    RECORD.mkdir(parents=True,exist_ok=True)
    if sys.argv[1:] == ['--devices']:
        from device_check import devices
        (RECORD/'Device-check.txt').write_text(devices(),encoding='utf8')
        return
    root = tk.Tk()
    if os.name=='nt': root.iconbitmap(default=str(Path(__file__).with_name('VloggerKit.ico')))
    root.title('VloggerKit Studio 4.4 Preview 3  /  Native recorder')
    root.configure(bg=BG,padx=28,pady=22)
    root.resizable(False,False)
    def text(parent,s,size=11,color=WHITE):
        label = tk.Label(parent,text=s,bg=parent['bg'],fg=color,font=('Segoe UI',size))
        label.pack(anchor='w',pady=3)
        return label
    def row():
        f = tk.Frame(root,bg=BG)
        f.pack(fill='x',pady=7)
        return f
    def button(parent,title,fn,color=PANEL):
        b = tk.Button(parent,text=title,command=fn,font=('Segoe UI',11,'bold'),bg=color,
                      fg=BG if color==MINT else WHITE,relief='flat',padx=14,pady=8,cursor='hand2')
        b.pack(side='left',padx=(0,8))
        return b
    text(root,'VLOGGERKIT    /    WINDOWS     •     4.4 PREVIEW',10,MINT)
    text(root,'Desktop recorder',23)
    text(root,'Record your display and speaker output directly. F8 stops a take.',11)
    inputs = row()
    controls = []
    def select(label,items):
        f = tk.Frame(inputs,bg=BG)
        f.pack(side='left',padx=(0,12))
        text(f,label)
        box = ttk.Combobox(f,values=items,width=14,state='readonly',font=('Segoe UI',10))
        box.current(0)
        box.pack()
        controls.append(box)
        return box
    with mss.MSS() as sc:
        screens = [f"{i}  ·  {m['width']} × {m['height']}" for i,m in enumerate(sc.monitors[1:],1)]
    display = select('Display',screens)
    width = select('Resolution',['1080p','720p','1440p','2160p'])
    rate = select('Target FPS',['30','60'])
    pointer = select('Pointer',['Mint orbit','Focus dot','Spotlight','Off'])
    pulse = select('Click animation',['Ripple','Starburst','Off'])
    options = row()
    def checkbox(label,initial):
        var = tk.BooleanVar(value=initial)
        c = tk.Checkbutton(options,text=label,variable=var,bg=BG,fg=WHITE,selectcolor=PANEL,
                           activebackground=BG,activeforeground=WHITE,font=('Segoe UI',11))
        c.pack(side='left',padx=(0,12))
        controls.append(c)
        return var
    system = checkbox('System audio',True)
    mic = checkbox('Microphone',False)
    minimize = checkbox('Minimize on record',True)
    preview = tk.Label(root,bg=PANEL,fg=MINT,text='Live preview appears while recording',height=5)
    preview.pack(fill='x',pady=8)
    status = text(root,'Ready  •  H.264 MP4',11,MINT)
    status.configure(wraplength=720,justify='left')
    take = last = None
    closing = False
    def start():
        nonlocal take
        if take:
            return
        take = Take(display.current()+1,int(width.get()[:-1])*16//9,pointer.get(),pulse.get(),system.get(),mic.get(),int(rate.get()),not minimize.get())
        for c in controls:
            c.configure(state='disabled')
        stop.configure(state='normal')
        pause.configure(state='normal')
        if minimize.get():
            root.iconify()
        status.configure(text='Starting capture…')
        take.thread.start()
        root.after(100,poll)
    def finish():
        if take:
            take.stop.set()
            status.configure(text='Saving…')
    def poll():
        nonlocal take,last
        if take.thread.is_alive():
            if user.GetAsyncKeyState(0x77)&0x8000:
                finish()
            if take.preview and not minimize.get():
                preview.image = ImageTk.PhotoImage(take.preview)
                preview.configure(image=preview.image,height=take.preview.height)
            if not take.stop.is_set():
                state = 'Paused' if take.paused else 'Recording' if take.ready else 'Starting'
                signal = ('Speaker level '+str(take.level) if take.heard else 'Waiting for sound') if system.get() else 'System audio off'
                status.configure(text=f'{state}   {take.elapsed:.1f} s    •    {take.clicks} clicks    •    {signal}    •    {take.frames/max(.01,take.elapsed):.1f} fps  {take.backend}')
            root.after(100,poll)
            return
        root.deiconify()
        for c in controls:
            c.configure(state='readonly' if isinstance(c,ttk.Combobox) else 'normal')
        stop.configure(state='disabled')
        pause.configure(state='disabled',text='Pause')
        preview.configure(image='',height=5)
        if take.error:
            messagebox.showerror('Recording failed',take.error)
        if take.path:
            last = take.path
        warning = '  •  No speaker sound detected' if system.get() and not take.heard else ''
        status.configure(text=(f'Saved {take.elapsed:.1f} s  •  {take.frames/max(.01,take.elapsed):.1f} fps  {take.backend}  •  {take.clicks} clicks'+warning if take.path else 'No recording saved'))
        take = None
        if closing:
            root.destroy()
    def toggle():
        if take:
            take.paused = not take.paused
            pause.configure(text='Resume' if take.paused else 'Pause')
    def review():
        path = last or filedialog.askopenfilename(initialdir=RECORD,filetypes=[('Video','*.mp4 *.webm')])
        if path:
            playback(root,path)
    def launch(name,*args):
        subprocess.Popen([sys.executable,str(HOME/name),*map(str,args)])
    bar = row()
    controls.append(button(bar,'●  Record',start,MINT))
    pause = button(bar,'Pause',toggle)
    stop = button(bar,'Stop',finish)
    pause.configure(state='disabled')
    stop.configure(state='disabled')
    controls.append(button(bar,'Play take',review))
    button(bar,'Recordings',lambda:os.startfile(RECORD))
    def inspect_devices():
        if not messagebox.askokcancel('Check devices','Sample the microphone and camera in memory and run portrait AI? The first use may download the model. No media is saved.'):
            return
        status.configure(text='Checking microphone, camera and AI…')
        for c in controls:
            c.configure(state='disabled')
        def done(result):
            status.configure(text=result)
            for c in controls:
                c.configure(state='readonly' if isinstance(c,ttk.Combobox) else 'normal')
        def run():
            try:
                from device_check import devices
                result = devices()
            except Exception as exc:
                result = str(exc)
            root.after(0,done,result)
        threading.Thread(target=run,daemon=True).start()
    tools = row()
    controls.append(button(tools,'Check devices',inspect_devices))
    controls.append(button(tools,'Advanced Studio',lambda:launch('studio.py')))
    button(tools,'Editor',lambda:launch('editor.py',*([last] if last else [])))
    button(tools,'Dependencies',lambda:launch('manager.py'))
    button(tools,'Support',lambda:launch('support.py'))
    text(root,'Advanced Studio includes camera, music, overlays and live output via Windows WebView2.',10)
    def close():
        nonlocal closing
        if take:
            closing = True
            finish()
        else:
            root.destroy()
    root.protocol('WM_DELETE_WINDOW',close)
    if sys.argv[1:] in (['--check'],['--check60']):
        check(root)
    root.mainloop()


def check(root):
    """Visible 12-second end-to-end test on the primary monitor."""
    import io
    import math
    import struct
    import wave
    import winsound
    tone = io.BytesIO()
    with wave.open(tone,'wb') as wav:
        wav.setparams((1,2,48000,0,'NONE',''))
        wav.writeframes(b''.join(struct.pack('<h',int(1850*math.sin(2*math.pi*523*i/48000))) for i in range(24000)))
    root.withdraw()
    card = tk.Toplevel(root,bg='#112f62')
    card.attributes('-fullscreen',True)
    card.attributes('-topmost',True)
    card.lift()
    card.focus_force()
    title = tk.Label(card,bg='#112f62',fg='white',font=('Segoe UI',28,'bold'))
    title.pack(expand=True)
    track = tk.Canvas(card,width=800,height=24,bg='#112f62',highlightthickness=0)
    track.pack()
    marker = track.create_rectangle(0,4,70,20,fill=MINT,outline='')
    targets = tk.Frame(card,bg='#112f62')
    targets.pack(expand=True)
    fps = 60 if '--check60' in sys.argv else 30
    take = Take(1,1920,'Mint orbit','Ripple',True,False,fps,False)
    for i in range(3):
        b = tk.Button(targets,text=str(i+1),font=('Segoe UI',32,'bold'),width=5,
                      bg='#234584',fg='white',relief='flat',pady=28)
        b.configure(command=lambda key=b:key.configure(bg='#65357a'))
        b.pack(side='left',padx=32)
    info = tk.Label(card,text='12 seconds of desktop and system audio  •  Esc to stop',
                    font=('Segoe UI',16),bg='#112f62',fg='white')
    info.pack(expand=True)
    def cancel(*args):
        take.stop.set()
    card.protocol('WM_DELETE_WINDOW',cancel)
    card.bind('<Escape>',cancel)
    tone_times = [1,4,7,10]
    def tick():
        if take.thread.is_alive():
            if take.ready and tone_times and take.elapsed>=tone_times[0]:
                tone_times.pop(0)
                threading.Thread(target=beep,daemon=True).start()
            track.coords(marker, int(time.perf_counter()*320)%720, 4, int(time.perf_counter()*320)%720+70, 20)
            title.configure(text=f'Click the targets   /   {max(0,12-take.elapsed):.1f} s')
            if take.elapsed>=12:
                take.stop.set()
            root.after(5,tick)
            return
        card.destroy()
        if take.path:
            take.path.with_suffix('.txt').write_text(f'{take.backend} {take.frames} frames in {take.elapsed:.3f}s, {take.clicks} clicks',encoding='utf8')
            playback(root,take.path)
            root.after(17500,root.destroy)
        else:
            messagebox.showerror('Test failed',take.error or 'Stopped')
            root.destroy()
    def beep():
        if not take.stop.is_set():
            winsound.PlaySound(tone.getvalue(),winsound.SND_MEMORY)
    def countdown(n):
        if take.stop.is_set():
            root.destroy()
        elif n:
            title.configure(text=f'Screen and speaker test starts in {n} s')
            root.after(1000,countdown,n-1)
        else:
            take.thread.start()
            tick()
    countdown(5)


if __name__=='__main__':
    main()
