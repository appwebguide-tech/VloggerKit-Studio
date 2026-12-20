"""Opt-in support drafts. No networking, automatic attachments, or raw logs."""
import sys,os,platform,json,traceback,uuid,re,threading
from datetime import datetime,timezone
from pathlib import Path
from email.message import EmailMessage
from email.policy import SMTP
from urllib.parse import urlencode,quote
from dependencies import VERSION,STATE,read
ADDRESS='appwebguide@gmail.com'
APP='VloggerKit Studio'
LOG=STATE/'diagnostics.json'
_guard=threading.Lock()
def record(component,exc):
    # Save exception type and app code locations only. No arguments or error text.
    try:
        stack=[f'{Path(f.filename).name}:{f.lineno}' for f in traceback.extract_tb(exc.__traceback__) if Path(f.filename).parent==Path(__file__).parent]
        event={'utc':datetime.now(timezone.utc).isoformat(timespec='seconds'),'feature':component,'type':type(exc).__name__,'frames':stack[-4:]}
        from dependencies import save
        with _guard:save({'events':(read(LOG).get('events',[])+[event])[-12:]},LOG)
    except Exception:pass
def hooks(component):
    prior=sys.excepthook
    def handler(k,e,t):
        record(component,e);prior(k,e,t)
    sys.excepthook=handler
    old=threading.excepthook
    def bg(args):
        record(component,args.exc_value);old(args)
    threading.excepthook=bg
def draft():
    info=read()
    rid=uuid.uuid4().hex[:10].upper()
    subject=f'[{APP} {VERSION}] Issue {rid}'
    text=[subject,datetime.now(timezone.utc).isoformat(timespec='seconds'),
          f'{platform.system()} {platform.release()} / {platform.machine()} / Python {platform.python_version()}']
    for k,item in info.get('tools',{}).items():
        text.append(k+' '+(item['version'] if item else info.get('issues',{}).get(k,'unavailable')))
    for group,items in info.get('packages',{}).items():
        text.append(group+' • '+', '.join(v['name']+' '+v['version'] if v else name+' absent' for name,v in items.items()))
    for event in read(LOG).get('events',[])[-5:]:
        text.append(' '.join([event['utc'],event['feature'],event['type'],*event['frames']]))
    return rid,subject,'\n'.join(text)
def store(rid,subject,text,image=None):
    folder=STATE/'Reports';folder.mkdir(parents=True,exist_ok=True)
    path=folder/(rid+'.eml')
    msg=EmailMessage(policy=SMTP)
    msg['To']=ADDRESS;msg['Subject']=subject;msg['X-Unsent']='1'
    msg.set_content(text)
    if image:
        p=Path(image)
        if p.stat().st_size>5*1024*1024 or p.suffix.lower() not in ('.png','.jpg','.jpeg'):raise ValueError('Select a PNG or JPEG up to 5 MB.')
        msg.add_attachment(p.read_bytes(),maintype='image',subtype='png' if p.suffix.lower()=='.png' else 'jpeg',filename='screenshot'+p.suffix.lower())
    path.write_bytes(msg.as_bytes())
    return path
def main():
    import tkinter as tk
    from tkinter import ttk,filedialog,messagebox
    rid,subject,text=draft()
    root=tk.Tk();root.title(APP+' • Report a problem')
    if os.name=='nt': root.iconbitmap(default=str(Path(__file__).with_name('VloggerKit.ico')))
    ttk.Label(root,text='To '+ADDRESS+'   |   '+subject).pack(pady=10)
    ttk.Label(root,text='Describe the issue and review this editable draft. Remove private details. Check any screenshot before attaching it.').pack(padx=12)
    box=tk.Text(root,width=96,height=22,wrap='word');box.pack(fill='both',expand=True,padx=12,pady=10)
    box.insert('end','What happened?\n\nSteps to reproduce\n\n'+text)
    img=tk.StringVar()
    line=ttk.Frame(root);line.pack()
    ttk.Button(line,text='Choose screenshot',command=lambda:img.set(filedialog.askopenfilename(filetypes=[('Screenshot','*.png *.jpg *.jpeg')]))).pack(side='left')
    ttk.Button(line,text='Remove',command=lambda:img.set('')).pack(side='left')
    ttk.Label(root,textvariable=img).pack()
    label=tk.StringVar(value='A local copy is saved. Review and send from your email app. Nothing is sent automatically.')
    ttk.Label(root,textvariable=label,wraplength=720).pack(pady=5)
    def build(open_mail):
        try:
            body=box.get('1.0','end-1c')
            path=store(rid,subject,body,img.get())
            label.set('Draft saved • '+str(path))
            if open_mail:
                if img.get():os.startfile(str(path))
                else:
                    url='mailto:'+ADDRESS+'?'+urlencode({'subject':subject,'body':body},quote_via=quote)
                    if len(url)>1880:os.startfile(str(path))
                    else:os.startfile(url)
        except Exception as exc:messagebox.showerror('Report',str(exc))
    bottom=ttk.Frame(root);bottom.pack(pady=12)
    ttk.Button(bottom,text='Save draft',command=lambda:build(False)).pack(side='left')
    ttk.Button(bottom,text='Open email draft',command=lambda:build(True)).pack(side='left')
    ttk.Button(bottom,text='Open reports folder',command=lambda:((STATE/'Reports').mkdir(parents=True,exist_ok=True),os.startfile(str(STATE/'Reports')))).pack(side='left')
    root.mainloop()
if __name__=='__main__':main()
