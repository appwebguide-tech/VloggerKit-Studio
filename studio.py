"""Local, opt-in mouse overlay for VloggerKit Studio. Requires Windows and Python 3."""
from vision import MODES,DetectionMiss
import ctypes as c
from ctypes import wintypes as w
import json, secrets, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

def monitors():
    result=[]
    cb=c.WINFUNCTYPE(w.BOOL,w.HANDLE,w.HDC,c.POINTER(w.RECT),w.LPARAM)
    @cb
    def collect(handle,dc,r,data):
        b=r.contents
        result.append([b.left,b.top,b.right-b.left,b.bottom-b.top])
        return True
    user.EnumDisplayMonitors(None,None,collect,0)
    return sorted(result,key=lambda b:b[:2]!=[0,0])

def samples():
    pos=w.POINT()
    prev=None
    sent=0
    while True:
        if not user.GetCursorPos(c.byref(pos)):
            return
        buttons=sum(key for key in (1,2) if user.GetAsyncKeyState(key)&0x8000)
        now=time.monotonic()
        point=(pos.x,pos.y,buttons)
        if prev is None or buttons!=prev[2] or now-sent>=.5 or (point!=prev and now-sent>=.015):
            yield ('data: '+json.dumps(point)+'\n\n').encode()
            sent=now
            prev=point
        time.sleep(.006)

import os, re, shutil, subprocess, threading

from media import ff, RECORD
import dependencies as deps
import support,sys

HOME=Path(__file__).resolve().parent
gate=threading.RLock()
writes={}
def keys(hints):
    prior=set()
    while True:
        down=lambda n:bool(user.GetAsyncKeyState(n)&0x8000)
        current=set()
        if down(17):
            if down(18):
                for key in 'RPMB':
                    if down(ord(key)): current.add(key)
            elif hints:
                for key in 'CVXZYS':
                    if down(ord(key)): current.add('Ctrl + '+key)
        yield ('data: '+json.dumps(sorted(current-prior))+'\n\n').encode() if current-prior else b': ping\n\n'
        prior=current
        time.sleep(.06)

def store(action,body):
    match=re.fullmatch(r'(append|finish)/([0-9]{13}-[a-f0-9]{8})/(Combined|Screen|Camera|Voice|Raw|Music|Clicks|Notes)/([0-9]{1,8})',action)
    if not match: raise ValueError('Unknown request')
    op,sid,label,seq=match.groups()
    with gate:
        folder=RECORD/sid
        folder.mkdir(exist_ok=True)
        path=folder/(label+('.json' if label=='Notes' else '.webm'))
        tmp=path.with_suffix(path.suffix+'.part')
        if path.exists(): raise ValueError('Take already closed')
        if writes.get(tmp,0)!=int(seq): raise ValueError('Missing or duplicate chunk')
        if op=='finish':
            if not tmp.exists(): raise ValueError('Empty recording')
            tmp.rename(path)
            writes.pop(tmp,None)
        else:
            if not body or shutil.disk_usage(folder).free<len(body)+128*1024**2: raise ValueError('Empty packet or low disk space')
            with tmp.open('xb' if seq=='0' else 'ab') as f:
                f.write(body);f.flush();os.fsync(f.fileno())
            writes[tmp]=int(seq)+1
        return {'file':str(path)}

def icon_store(action,data):
    path=deps.STATE/'channel-icon.json'
    if action=='badge-clear':
        path.unlink(missing_ok=True)
        return {}
    if action=='badge-get':
        return deps.read(path)
    if not 0<len(data)<=1800000:raise ValueError('Invalid icon size')
    import base64,struct
    obj=json.loads(data)
    for field,lo,hi in [('size',4,22),('opacity',10,100),('gap',0,10),('shape',0,2)]:
        if type(obj.get(field)) is not int or not lo<=obj[field]<=hi:raise ValueError('Invalid icon setting')
    image=obj.get('image','')
    if not image.startswith('data:image/png;base64,'):raise ValueError('Use PNG')
    payload=base64.b64decode(image.split(',',1)[1],validate=True)
    if payload[:8]!=bytes.fromhex('89504e470d0a1a0a') or len(payload)<33 or payload[12:16]!=b'IHDR' or not all(1<=x<=512 for x in struct.unpack('>II',payload[16:24])):
        raise ValueError('Invalid PNG')
    deps.save({k:obj[k] for k in ('image','shape','size','gap','opacity')},path)
    return {}

TRACKS=('Combined','Screen','Camera','Raw','Voice','Music','Clicks')
SESSION=r'[0-9]{13}-[a-f0-9]{8}'
def recording(key):
    sid,_,label=key.partition('/')
    if not re.fullmatch(SESSION,sid) or label not in TRACKS:raise ValueError('Unknown recording')
    path=RECORD/sid/(label+'.webm')
    if label=='Combined' and not path.exists():path=path.with_suffix('.mp4')
    if path.resolve()!=RECORD.resolve()/sid/path.name or not path.is_file() or not path.stat().st_size:
        raise ValueError('Recording unavailable. Refresh recordings or check the take folder.')
    return path

def recent():
    items=[]
    for sid in sorted((p.name for p in RECORD.iterdir() if re.fullmatch(SESSION,p.name)),reverse=True):
        tracks=[]
        for label in TRACKS:
            try:recording(sid+'/'+label)
            except (OSError,ValueError):continue
            tracks.append(label)
        if tracks:items.append(dict(id=sid,tracks=tracks))
        if len(items)==40:break
    return {'takes':items}

def stream_take(handler,key):
    try:
        path=recording(key)
        f=path.open('rb')
    except (ValueError,OSError):return handler.send_error(404)
    with f:
        size=os.fstat(f.fileno()).st_size
        start,end=0,size-1
        requested=handler.headers.get('Range')
        if requested:
            r=re.fullmatch(r'bytes=([0-9]{0,18})-([0-9]{0,18})',requested)
            if not r or not any(r.groups()):start=size
            elif not r[1]:start=max(0,size-int(r[2]))
            else:
                start=int(r[1])
                if r[2]:end=min(end,int(r[2]))
            if start>end:
                handler.send_response(416)
                handler.send_header('Content-Range',f'bytes */{size}')
                handler.end_headers()
                return
        handler.send_response(206 if requested else 200)
        handler.send_header('Content-Type','audio/webm' if path.stem in ('Voice','Music','Clicks') else 'video/mp4' if path.suffix=='.mp4' else 'video/webm')
        handler.send_header('Cache-Control','private, no-store')
        handler.send_header('Cross-Origin-Resource-Policy','same-origin')
        handler.send_header('Accept-Ranges','bytes')
        remaining=end-start+1
        handler.send_header('Content-Length',str(remaining))
        if requested:handler.send_header('Content-Range',f'bytes {start}-{end}/{size}')
        handler.end_headers()
        f.seek(start)
        try:
            while remaining:
                block=f.read(min(remaining,256*1024))
                if not block:break
                handler.wfile.write(block)
                remaining-=len(block)
        except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass

def route(action,data):
    if action in ('badge-save','badge-clear','badge-get'):return icon_store(action,data)
    if action=='recent':return recent()
    if action.startswith(('edit-take/','show-take/')):
        path=recording(action.split('/',1)[1])
        if action.startswith('edit-take/'):
            subprocess.Popen([sys.executable,str(HOME/'editor.py'),str(path)])
        else:os.startfile(str(path.parent))
        return {}
    if action=='health':
        state=deps.status()
        return {'free':shutil.disk_usage(RECORD).free,'folder':str(RECORD),
                'ffmpeg':bool(state.get('tools',{}).get('ffmpeg')),'dependencies':state}
    if action=='rescan':
        deps.background();return {}
    if action in ('manager','support'):
        subprocess.Popen([sys.executable,str(HOME/(action+'.py'))]);return {}
    if action=='browser-error':
        if data in (b'capture',b'preview',b'encoder',b'mixer',b'script',b'promise'):
            support.record('Browser-'+data.decode(),RuntimeError())
        return {}
    if action=='open':
        os.startfile(str(RECORD));return {}
    if action=='edit':
        subprocess.Popen([sys.executable,str(HOME/'editor.py')]);return {}
    if action in ('check-matte','check-rembg','check-portrait'):
        from vision import check
        return check('auto' if action=='check-matte' else action[6:])
    if action in MODES:
        from vision import transform
        return transform(data,action)
    return store(action,data)

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def allowed(self):
        return self.headers.get('Host')==host and self.path.startswith(root)
    def headers_out(self,kind):
        self.send_response(200)
        self.send_header('Content-Type',kind)
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('X-Frame-Options','DENY')
        self.end_headers()
    def do_POST(self):
        if not self.allowed() or self.headers.get('Origin')!='http://'+host or self.headers.get('X-Studio')!='4':return self.send_error(403)
        try:
            n=int(self.headers['Content-Length'])
            if not 0<=n<=33554432:raise ValueError('Oversized chunk')
            data=self.rfile.read(n)
            if len(data)!=n:raise ValueError('Incomplete packet')
            result=route(self.path[len(root):],data)
        except DetectionMiss as e:
            result={'error':str(e)}
        except Exception as e:
            feature=self.path[len(root):].split('/')[0]
            support.record(feature if feature in MODES or feature in ('append','finish','check-matte','check-rembg','check-portrait','onair','edit','edit-take','show-take','recent','open','health','manager','air','off') else 'Helper',e)
            result={'error':str(e)[:300]}
        self.headers_out(('image/png' if result.startswith(b'\x89PNG') else 'image/jpeg') if isinstance(result,bytes) else 'application/json')
        self.wfile.write(result if isinstance(result,bytes) else json.dumps(result).encode())
    def do_GET(self):
        if not self.allowed():return self.send_error(404)
        op=self.path[len(root):]
        if not op:
            self.headers_out('text/html; charset=utf-8')
            self.wfile.write(page.replace('/*MONITORS*/[]',json.dumps(monitors() if os.name=='nt' else [])).encode());return
        if op.startswith('play/'):return stream_take(self,op[5:])
        if op=='backdrops.png':
            self.headers_out('image/png')
            self.wfile.write((HOME/'backdrops.png').read_bytes())
            return
        if op not in ('mouse','keys','hints') or self.headers.get('Sec-Fetch-Site')!='same-origin':return self.send_error(403)
        self.headers_out('text/event-stream')
        try:
            for event in samples() if op=='mouse' else keys(op=='hints'):self.wfile.write(event)
        except OSError:pass

if __name__=='__main__':
    support.hooks('Studio')
    deps.background()
    if os.name=='nt':
        user=c.windll.user32
        try:user.SetProcessDpiAwarenessContext(c.c_void_p(-4))
        except AttributeError:user.SetProcessDPIAware()
    RECORD.mkdir(parents=True,exist_ok=True)
    page=(HOME/'VloggerKit.html').read_text('utf8')
    ThreadingHTTPServer.request_queue_size=32
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    host='127.0.0.1:'+str(server.server_port)
    root='/'+secrets.token_urlsafe(24)+'/'
    url='http://'+host+root
    print('Open in Chrome or Edge. Keep this window running. Ctrl+C stops the helper.\n'+url+'\nRecordings: '+str(RECORD),flush=True)
    if getattr(sys,'frozen',False) or os.getenv('VLOGGERKIT_EMBEDDED')=='1':
        import webview
        page=page.replace('<html lang=en>', '<html lang=en data-desktop>')
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            webview.create_window('VloggerKit Advanced Studio',url,width=1250,height=850)
            webview.start(gui='edgechromium')
        finally:
            server.shutdown()
            server.server_close()
        sys.exit()
    if not os.getenv('NO_BROWSER'):webbrowser.open(url)
    try:server.serve_forever()
    except KeyboardInterrupt:server.server_close()
    finally:
        server.server_close()
