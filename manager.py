"""Native selection prevents a web page from submitting an arbitrary executable."""
import os,sys,threading,subprocess
import tkinter as tk
from tkinter import ttk,messagebox,filedialog
from pathlib import Path
import dependencies as dep
from launcher import remember,working

def main():
    root=tk.Tk();root.title('VloggerKit Studio 4.4.0 • Dependencies');root.geometry('920x610')
    if os.name=='nt': root.iconbitmap(default=str(Path(__file__).with_name('VloggerKit.ico')))
    for text in ('Verified tools and installed packages','Choose only trusted programs. Tool changes apply on the next use. Python changes require a restart.'):
        ttk.Label(root,text=text,font=('Segoe UI',15 if text.startswith('Verified') else 10)).pack(anchor='w',padx=15,pady=4)
    box=ttk.Frame(root);box.pack(fill='both',expand=True,padx=14,pady=8)
    out=tk.Text(box,wrap='word',padx=12,pady=12,font=('Consolas',10))
    bar=ttk.Scrollbar(box,command=out.yview);bar.pack(side='right',fill='y')
    out.configure(yscrollcommand=bar.set);out.pack(fill='both',expand=True)
    status=tk.StringVar()
    ttk.Label(root,textvariable=status).pack(anchor='w',padx=14)
    first=ttk.Frame(root);first.pack(fill='x',padx=12,pady=6)
    second=ttk.Frame(root);second.pack(fill='x',padx=12,pady=6)
    buttons=[]
    def button(row,title,fn):
        b=ttk.Button(row,text=title,command=fn);b.pack(side='left',padx=3);buttons.append(b)
    def work(fn,callback):
        for b in buttons:b.configure(state='disabled')
        status.set('Checking…')
        def end(value,err):
            for b in buttons:b.configure(state='normal')
            status.set('Ready')
            if err:messagebox.showerror('Dependencies',err)
            else:callback(value)
        def worker():
            try:root.after(0,end,fn(),None)
            except Exception as e:root.after(0,end,None,str(e))
        threading.Thread(target=worker,daemon=True).start()
    def show(info):
        out.configure(state='normal');out.delete('1.0','end');out.insert('end',dep.describe(info));out.configure(state='disabled')
        status.set('Verified paths saved. Optional packages are checked in the active Python.')
    def refresh(over=None):work(lambda:dep.scan(True,over),show)
    def choose(tool,path=None):
        path=path or filedialog.askopenfilename(title='Select '+tool,filetypes=[('Programs','*.exe'),('All files','*')])
        if not path:return
        path=Path(path)
        if not messagebox.askyesno('Trusted executable?',f'Run this program to verify it and save it as {tool}?\n{path}'):return
        if tool=='Python':
            if not working(path):return messagebox.showerror('Python','Choose a working Python 3.10 or newer interpreter.')
            remember(path);status.set('Python saved. Close VloggerKit Studio and reopen the launcher.');return
        update={tool:path}
        refresh(update)
    def search():
        folder=filedialog.askdirectory(title='Search a folder or drive for installed tools')
        if not folder:return
        def find():
            found=[]
            for base,dirs,files in os.walk(folder):
                dirs[:]=[d for d in dirs if d.lower() not in ('windows','$recycle.bin','system volume information','.git','node_modules') and not os.path.islink(os.path.join(base,d)) and not getattr(os.path,'isjunction',lambda p:False)(os.path.join(base,d))]
                for f in files:
                    if f.lower() in dep.NAMES.values():found.append((f.lower().split('.')[0],Path(base)/f))
                if len(found)>=200:break
            return found
        def results(found):
            if not found:return messagebox.showinfo('Search','No matching executables found in the selected location.')
            dialog=tk.Toplevel(root);dialog.title('Select a trusted copy')
            items=tk.Listbox(dialog,width=108,height=16);items.pack(fill='both',expand=True)
            for name,p in found:items.insert('end',str(p))
            def pick():
                if items.curselection():
                    row=found[items.curselection()[0]];dialog.destroy();choose(*row)
            ttk.Button(dialog,text='Verify selected program',command=pick).pack()
        work(find,results)
    button(first,'Scan again',refresh)
    for name in dep.TOOLS:button(first,'Locate '+name,lambda tool=name:choose(tool))
    button(first,'Search folder or drive',search)
    button(second,'Use another Python',lambda:choose('Python'))
    button(second,'Default Python',lambda:(remember(Path(sys._base_executable)),status.set('Base Python selected. Restart VloggerKit Studio.')))
    button(second,'Open settings folder',lambda:os.startfile(str(dep.STATE)))
    button(second,'Report a problem',lambda:subprocess.Popen([sys.executable,str(dep.HOME/'support.py')]))
    refresh();root.mainloop()
if __name__=='__main__':main()
