"""One per-user tool inventory for capture, editing, OCR, setup and support."""
import os,sys,re,threading,subprocess,json,tempfile,platform,ctypes
from pathlib import Path
from importlib import metadata
from datetime import datetime,timezone

VERSION='4.3.3'
HOME=Path(__file__).resolve().parent
STATE=Path(os.environ.get('LOCALAPPDATA') or Path.home()/'.local'/'share')/'ToonDesk'
FILE=STATE/'dependencies.json'
SHARED=STATE/'runtime'
TOOLS=('ffmpeg','ffprobe','tesseract')
NAMES={t:t+('.exe' if os.name=='nt' else '') for t in TOOLS}
GROUPS={'Captions':['faster-whisper'],'OCR and replay':['opencv-python-headless','pytesseract'],
        'Camera AI':['rembg[cpu]','pillow','onnxruntime','numpy'],
        'Portrait':['mediapipe','pillow','numpy']}
ALIASES={'opencv-python-headless':['opencv-python','opencv-contrib-python','opencv-contrib-python-headless'],
         'onnxruntime':['onnxruntime-gpu','onnxruntime-directml']}
_lock=threading.RLock()
_verified={}
_snapshot={}
_failed={}
_busy=False

def read(path=FILE):
    try:
        obj=json.loads(path.read_text('utf-8'))
        if isinstance(obj,dict) and isinstance(obj.get('tools',{}),dict):return obj
    except (OSError,ValueError):pass
    return {}

def save(data,path=FILE):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf8') as f:json.dump(data,f,indent=2,ensure_ascii=False)
        os.replace(tmp,path)
    finally:Path(tmp).unlink(missing_ok=True)

def installed(name):
    name=name.split('[')[0]
    for dist in [name]+ALIASES.get(name,[]):
        try:
            d=metadata.distribution(dist)
            if d.version:return dict(name=dist,version=d.version,location=str(d.locate_file('')))
        except (metadata.PackageNotFoundError,OSError,ValueError):pass

def packages():
    return {key:{n:installed(n) for n in names} for key,names in GROUPS.items()}

def drives():
    if os.name=='nt':
        for char in 'CDEFGHIJKLMNOPQRSTUVWXYZAB':
            path=char+':\\'
            if ctypes.windll.kernel32.GetDriveTypeW(path)==3:yield Path(path)

def registry():
    if os.name!='nt':return
    import winreg
    for hive in (winreg.HKEY_CURRENT_USER,winreg.HKEY_LOCAL_MACHINE):
        env='Environment' if hive==winreg.HKEY_CURRENT_USER else r'SYSTEM\CurrentControlSet\Control\Session Manager\Environment'
        for name in ['Path','FFMPEG_PATH','FFMPEG_HOME','TESSERACT_CMD']:
            try:
                with winreg.OpenKey(hive,env) as k:
                    val=winreg.QueryValueEx(k,name)[0]
                    for folder in os.path.expandvars(val).split(';'):
                        if folder:yield Path(folder.strip('"'))
            except (OSError,TypeError):pass
        for name in NAMES.values():
            try:
                with winreg.OpenKey(hive,'Software\\Microsoft\\Windows\\CurrentVersion\\App Paths\\'+name) as k:
                    yield Path(os.path.expandvars(winreg.QueryValueEx(k,'')[0].strip('"')))
            except OSError:pass

def common():
    yield HOME;yield HOME/'bin';yield HOME/'tools';yield HOME/'ffmpeg'
    yield HOME/'tools/ffmpeg';yield HOME.parent/'ffmpeg';yield HOME.parent/'tools/ffmpeg'
    for key in ['FFMPEG_BINARY','IMAGEIO_FFMPEG_EXE','FFMPEG_PATH','FFMPEG_HOME','FFPROBE_PATH','TESSERACT_CMD']:
        if os.getenv(key):yield Path(os.path.expandvars(os.environ[key].strip('"')))
    for folder in os.get_exec_path():
        if folder:yield Path(folder.strip('"'))
    yield from registry()
    if os.name=='nt':
        yield Path(sys.prefix)/'Library/bin'
        yield Path(sys.prefix)/'Scripts'
        yield Path.home()/'ffmpeg'
        yield Path.home()/'tools/ffmpeg'
        yield Path.home()/'scoop/apps/ffmpeg/current'
        yield Path.home()/'scoop/shims'
        for var in ('ProgramFiles','ProgramFiles(x86)','ProgramW6432','ProgramData','LOCALAPPDATA','ChocolateyInstall','SCOOP'):
            if not os.getenv(var):continue
            root=Path(os.environ[var])
            for loc in ('bin','ffmpeg','Programs/ffmpeg','Tesseract-OCR','Programs/Tesseract-OCR','chocolatey/bin',
                        'Microsoft/WinGet/Links','Microsoft/WindowsApps','apps/ffmpeg/current'):
                yield root/loc
            for parent in (root/'Microsoft/WinGet/Packages',root/'WinGet/Packages',root/'chocolatey/lib'):
                for pattern in ('*FFmpeg*','*Tesseract*'):
                    for item in parent.glob(pattern):
                        yield item;yield item/'tools'
                        yield from item.glob('ffmpeg*')
                        yield from item.glob('tools/ffmpeg*')
        for drive in drives():
            for sub in ('ffmpeg','Tools/ffmpeg','Apps/ffmpeg','Program Files/ffmpeg','Program Files/Tesseract-OCR','Tesseract-OCR','Tools/Tesseract-OCR','VloggerKit/ffmpeg','VloggerKit/tools/ffmpeg','ToonDesk/ffmpeg','ToonDesk/tools/ffmpeg','AI_Studio/ffmpeg','AI_Studio/tools/ffmpeg','ProgramData/chocolatey/bin','scoop/apps/ffmpeg/current'):
                yield drive/sub
            for root in (drive,drive/'tools',drive/'apps',drive/'ffmpeg',drive/'Program Files'):
                yield from root.glob('ffmpeg-*')

def safe_abs(path):
    return path.is_absolute() and not str(path).startswith(('\\\\','//'))

def candidates(tool,roots):
    for base in roots:
        if not safe_abs(base):continue
        if base.suffix.lower()=='.exe':
            if base.name.lower()==NAMES[tool] or tool=='ffmpeg' and base.name.lower().startswith('ffmpeg-'):yield base
            if tool in ('ffprobe','ffmpeg'):yield base.parent/NAMES[tool]
        else:
            yield base/NAMES[tool];yield base/'bin'/NAMES[tool]
    if tool=='ffmpeg':
        try:
            for d in [metadata.distribution('imageio-ffmpeg')]:
                yield from Path(d.locate_file('imageio_ffmpeg/binaries')).glob('ffmpeg-*.exe')
        except (metadata.PackageNotFoundError,OSError):pass

def signature(p):
    st=p.stat()
    return (st.st_size,st.st_mtime_ns)

def verify(tool,path,force=False):
    try:
        if not safe_abs(path) or not path.is_file():return
        sig=signature(path);key=(tool,str(path))
        if not force and key in _verified and _verified[key][0]==sig:return _verified[key][1]
        arg='--version' if tool=='tesseract' else '-version'
        p=subprocess.run([str(path),arg],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                         timeout=5,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        out=p.stdout[:4096].decode(errors='replace')
        m=re.search(r'(?im)^\s*'+tool+r'(?:\.exe)?\s+(?:version\s+)?([a-z0-9.:_+-]+)',out)
        if p.returncode or not m or (tool!='tesseract' and 'version ' not in out.lower()):
            _failed[tool]='Version check failed';return
        data=dict(path=str(path),version=m.group(1)[:80])
        _verified[key]=(sig,data)
        return data
    except (OSError,ValueError,subprocess.TimeoutExpired) as exc:_failed[tool]=type(exc).__name__

def scan(force=False,override=None):
    global _snapshot,_busy
    with _lock:
        _busy=True
        try:
            old=read().get('tools',{});found={};roots=None;_failed.clear()
            for tool in TOOLS:
                item=old.get(tool)
                saved=item.get('path') if isinstance(item,dict) else None
                preferred=[]
                if override and tool in override:
                    preferred.append(Path(override[tool]))
                elif isinstance(saved,str) and saved:preferred.append(Path(saved))
                if tool=='ffprobe' and found.get('ffmpeg'):preferred.append(Path(found['ffmpeg']['path']).parent/NAMES[tool])
                if tool=='ffmpeg' and isinstance(old.get('ffprobe'),dict) and isinstance(old['ffprobe'].get('path'),str):
                    preferred.append(Path(old['ffprobe']['path']).parent/NAMES[tool])
                seen=set()
                def check(iterator):
                    for path in iterator:
                        if path in seen:continue
                        seen.add(path)
                        info=verify(tool,path,force)
                        if info:return info
                hit=check(preferred[:1] if override and tool in override else preferred)
                if override and tool in override and not hit:raise ValueError('Selected file failed the '+tool+' version check.')
                if not hit:
                    if roots is None:roots=list(common())
                    hit=check(candidates(tool,roots))
                found[tool]=hit
            result={'version':VERSION,'checked':datetime.now(timezone.utc).isoformat(timespec='seconds'),
                    'python':sys.executable,'python_version':platform.python_version(),'tools':found,
                    'packages':packages(),'issues':{k:v for k,v in _failed.items() if not found[k]}}
            try:save(result)
            except OSError:result['warning']='Cannot persist settings. Check permissions in '+str(STATE)
            _snapshot=result
            return result
        finally:_busy=False

def resolve(tool='ffmpeg'):
    if tool not in TOOLS:raise ValueError('Unknown tool')
    with _lock:
        cached=read().get('tools',{}).get(tool)
        if isinstance(cached,dict) and isinstance(cached.get('path'),str):
            if verify(tool,Path(cached['path'])):return cached['path']
        item=scan()['tools'][tool]
        if not item:raise RuntimeError(tool+' unavailable. Open Dependencies to scan or choose an existing installation.')
        return item['path']

def status():
    last=read() or _snapshot
    return dict(last,checking=_busy,settings=str(FILE))

def background():
    if not _busy:threading.Thread(target=scan,args=(True,),daemon=True).start()

def describe(info):
    lines=['VloggerKit Studio '+VERSION,'Python '+info['python_version']+'  '+info['python'],'']
    for name,item in info['tools'].items():
        lines.append(name+'  '+(item['version']+'  '+item['path'] if item else info.get('issues',{}).get(name,'Not located')))
    for group,items in info['packages'].items():
        lines.append('\n'+group)
        for name,val in items.items():lines.append('  '+(val['name']+' '+val['version']+'  '+val['location'] if val else name+'  optional, not detected'))
    return '\n'.join(lines)+'\n\n'+info.get('warning',str(FILE))
