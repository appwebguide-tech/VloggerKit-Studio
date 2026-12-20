"""Explicit opt-in extras, sequential installation and verification."""
import sys, subprocess, shutil
from pathlib import Path
from dependencies import scan, GROUPS, SHARED, HOME, describe, installed
from launcher import remember, vpython, working

TOOLS = [('FFmpeg / FFprobe', ('ffmpeg','ffprobe'), 'Gyan.FFmpeg'),
         ('Tesseract', ('tesseract',), 'UB-Mannheim.TesseractOCR')]

def approve(label, auto):
    return auto or input('Install '+label+'? [y/N] ').strip().lower() in ('y','yes')

def run_setup(groups, tools, auto=False):
    results = {}
    info = scan(True)
    for label, names, package in tools:
        if all(info['tools'][n] for n in names):
            results[label]='Already installed'; continue
        if not approve(label, auto):
            results[label]='Skipped'; continue
        try:
            exe=shutil.which('winget')
            if not exe: raise RuntimeError('WinGet unavailable; use option 7 to locate a portable copy.')
            cmd=[exe,'install','--id',package,'-e','--accept-package-agreements','--accept-source-agreements']
            if auto: cmd += ['--silent','--disable-interactivity']
            subprocess.check_call(cmd)
            info=scan(True)
            results[label]='Installed' if all(info['tools'][n] for n in names) else 'Failed verification'
        except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
            print('Installation failed:',exc); results[label]='Failed'
    names=list(dict.fromkeys(n for g in groups for n in GROUPS[g]))
    # Use the selected app environment if it is already a virtual environment.
    # Otherwise reuse/create the shared environment, inheriting system packages.
    exe=Path(sys.executable)
    if any(not installed(n) for n in names) and sys.prefix==sys.base_prefix:
        if approve('shared Python environment (reuses system packages)',auto):
            try:
                exe=vpython(SHARED)
                if not working(exe):
                    subprocess.check_call([sys.executable,'-m','venv','--system-site-packages',str(SHARED)])
                if not working(exe): raise RuntimeError('Python environment failed validation')
                remember(exe)
            except (OSError,RuntimeError,subprocess.SubprocessError) as exc:
                print('Environment setup failed:',exc); exe=None
        else: exe=None
    if exe is not None and names:
        try:
            cmd=[str(exe),str(HOME/'setup.py'),'target', 'auto' if auto else 'ask', *names]
            rc=subprocess.call(cmd)
            if rc: results['Python packages']='Some packages remain missing or failed; see above'
            else: results['Python packages']='Verified'
        except (OSError,subprocess.SubprocessError) as exc:
            print(exc);results['Python packages']='Failed'
    elif names: results['Python packages']='Skipped or environment unavailable'
    print('\n=== Setup summary ===')
    for name,status in results.items(): print(name+': '+status)
    if exe is not None:
        subprocess.call([str(exe),str(HOME/'setup.py'),'verify'])
    else: print(describe(scan(True)))
    return int(any('Failed' in s or 'failed' in s or 'missing' in s for s in results.values()))

def target(names,auto):
    failed=False
    print('\n=== Python dependencies ===')
    for name in names:
        if installed(name): print(name+': Already installed'); continue
        if not approve(name,auto): print(name+': Skipped'); failed=True; continue
        try:
            subprocess.check_call([sys.executable,'-m','pip','install','--no-input',name])
            if not installed(name): raise RuntimeError('Package not detected after installation')
            print(name+': Installed')
        except (OSError,RuntimeError,subprocess.SubprocessError) as exc:
            print(name+': Failed - '+str(exc)); failed=True
    return int(failed)

def main():
    args=sys.argv[1:]
    if args and args[0]=='target': return target(args[2:],args[1]=='auto')
    if args==['verify']: print(describe(scan(True))); return 0
    if args in (['--auto'],['--ask']): return run_setup(list(GROUPS),TOOLS,args==['--auto'])
    while True:
        info=scan(True); print(describe(info))
        print('\nA Install ALL missing automatically\nI Install ALL missing with individual confirmation\n1 FFmpeg / FFprobe   2 Captions   3 OCR / replay   4 Camera AI   5 Official YouTube / OBS links   6 Tesseract   7 Locate existing tools or Python   8 Webcam backgrounds (MediaPipe)\nV Verify only')
        action=input('Choose an option or Enter to exit: ').strip().lower()
        if not action:return 0
        if action in ('a','i'):return run_setup(list(GROUPS),TOOLS,action=='a')
        if action=='7':return subprocess.call([sys.executable,str(HOME/'manager.py')])
        if action=='v':return 0
        if action in ('1','6'):
            tool=TOOLS[0 if action=='1' else 1]
            if all(info['tools'][n] for n in tool[1]): print('Already verified. Skipping installation.');return 0
            return run_setup([], [tool])
        if action=='5':return subprocess.call([str(HOME/'YouTube_Official.cmd')],shell=True)
        if action in ('2','3','4','8'):
            group='Portrait' if action=='8' else {'2':'Captions','3':'OCR and replay','4':'Camera AI'}[action]
            return run_setup([group],[])
        print('Invalid option.')
if __name__=='__main__':raise SystemExit(main())
