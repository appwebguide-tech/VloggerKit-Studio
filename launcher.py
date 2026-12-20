"""Select a working VloggerKit Studio Python environment across upgrades."""
import sys,os,subprocess,json,shutil
from pathlib import Path
from dependencies import STATE,HOME,SHARED,save,read

CHOICE=STATE/'python.json'
def vpython(folder):
    return folder/('Scripts/python.exe' if os.name=='nt' else 'bin/python')

def remember(exe):
    try:save({'executable':str(exe)},CHOICE)
    except OSError:print('Could not persist Python selection.')

def working(exe):
    try:
        return exe.is_absolute() and exe.is_file() and not str(exe).startswith('\\\\') and subprocess.run(
            [str(exe),'-I','-c','import sys;sys.exit(sys.version_info < (3,10))'],
            timeout=8,capture_output=True).returncode==0
    except (OSError,ValueError,subprocess.TimeoutExpired):return False

def environment():
    saved=read(CHOICE).get('executable')
    options=[Path(saved)] if isinstance(saved,str) else []
    options.extend([vpython(HOME/'.venv'),vpython(SHARED)])
    for exe in options:
        if working(exe):
            if str(exe)!=saved:remember(exe)
            return exe
    return Path(sys.executable)

if __name__=='__main__':
    programs={'studio':'studio.py','editor':'editor.py','setup':'setup.py','manager':'manager.py','support':'support.py'}
    mode=sys.argv[1]
    exe=environment()
    if mode=='studio' and not CHOICE.exists() and exe==Path(sys.executable):
        remember(exe)
    raise SystemExit(subprocess.call([str(exe),str(HOME/programs[mode]),*sys.argv[2:]],cwd=HOME))
