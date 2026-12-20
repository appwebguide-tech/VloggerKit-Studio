import os, subprocess, shutil, re, json, math
from pathlib import Path
HOME=Path(__file__).resolve().parent
RECORD=Path(os.environ.get('TOONDESK_FOLDER') or ('E:/ToonDesk/Recordings' if os.name=='nt' and Path('E:/').exists() else Path.home()/'Videos'/'ToonDesk'))
from dependencies import resolve as ff
def run(args,probe=False):
    p=subprocess.run([ff('ffprobe' if probe else 'ffmpeg'),*map(str,args)],capture_output=True,encoding='utf8',errors='replace')
    if p.returncode:raise RuntimeError(p.stderr[-900:])
    return p.stdout if probe else p.stderr
def fresh(src,tag,suffix):
    p=src.with_name(src.stem+'-'+tag+suffix);i=1
    while p.exists():
        i+=1;p=src.with_name(src.stem+'-'+tag+'-'+str(i)+suffix)
    return p
def remux(src,tag='safe'):
    dest=fresh(src,tag,'.mkv')
    try:run(['-v','error','-nostdin','-n','-fflags','+genpts+discardcorrupt','-i',src,'-map','0','-c','copy',dest])
    except Exception:
        dest.unlink(missing_ok=True);raise
    return dest
def recover():
    ok=[];bad=[]
    for p in RECORD.glob('*/*.webm.part'):
        try:ok.append(str(remux(p,'recovered')))
        except Exception:bad.append(str(p))
    return 'Recovered copies: '+str(len(ok))+'\nUnreadable: '+str(len(bad))+'\n'+'\n'.join(ok+bad)
def duration(src):
    d=run(['-v','error','-show_entries','format=duration','-of','csv=p=0',src],True).strip()
    return float(d) if d!='N/A' else None
def export(src,one=0,last=0,portrait=False,encoder='Auto',zoom=1,x=.5,y=.5,noise=False,voice=None):
    if one<0 or (last and last<=one) or not 1<=zoom<=4 or not (0<=x<=1 and 0<=y<=1):raise ValueError('Check trim or zoom values')
    dest=fresh(src,'short' if portrait else 'edit','.mp4')
    args=['-v','error','-nostdin','-n','-i',src]
    if voice:args+=['-i',voice]
    args+=['-ss',one,'-map','0:v:0','-map','1:a:0' if voice else '0:a:0?']
    if last:args+=['-t',last-one]
    vf=[f'crop=trunc(iw/{zoom}/2)*2:trunc(ih/{zoom}/2)*2:(iw-ow)*{x}:(ih-oh)*{y}']
    if portrait:vf+=['scale=1080:1920:force_original_aspect_ratio=increase',f'crop=1080:1920:(iw-ow)*{x}:(ih-oh)*{y}']
    else:vf+=['scale=1920:1080:force_original_aspect_ratio=decrease:force_divisible_by=2','pad=1920:1080:(ow-iw)/2:(oh-ih)/2']
    args+=['-vf',','.join(vf+['setsar=1','format=yuv420p']),'-c:a','aac','-b:a','192k','-movflags','+faststart']
    if noise:args+=['-af','highpass=f=75,afftdn=nf=-25']
    codecs=['h264_nvenc','h264_qsv','h264_amf','libx264'] if encoder=='Auto' else [encoder]
    for codec in codecs:
        try:
            run(args+['-c:v',codec,'-b:v','7M',dest]);return dest
        except RuntimeError:
            dest.unlink(missing_ok=True)
            if codec==codecs[-1]:raise
def thumbnail(src,at):
    p=fresh(src,'cover','.jpg')
    run(['-nostdin','-n','-i',src,'-ss',at,'-frames:v','1','-vf','scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2','-q:v',2,p])
    if not p.exists():raise ValueError('Frame outside video')
    return p
def analyse(src):
    out=run(['-nostdin','-i',src,'-af','silencedetect=n=-38dB:d=1.2,volumedetect','-vn','-f','null','-'])
    lines=[line.split(']')[-1] for line in out.splitlines() if any(k in line for k in ['silence_start:','silence_end:','max_volume:','mean_volume:','time='])]
    p=fresh(src,'audio-report','.txt');p.write_text('\n'.join(lines),'utf8');return p
def stamp(t):
    secs=int(t);return f'{secs//3600:02}:{secs//60%60:02}:{secs%60:02}'
def transcribe(src,language,model):
    from faster_whisper import WhisperModel
    engine=WhisperModel(model,device='cpu',compute_type='int8',cpu_threads=3)
    segs,_=engine.transcribe(str(src),language=language or None,vad_filter=True,word_timestamps=True)
    def ts(t):return stamp(t)+f',{int(t*1000)%1000:03}'
    lines=[];flags=[]
    for i,seg in enumerate(segs,1):
        lines.append(f'{i}\n{ts(seg.start)} --> {ts(seg.end)}\n{seg.text.strip()}\n')
        for w in seg.words or []:
            if w.word.strip(' .,!?').lower() in ('um','uh','erm','umm','hmm','मतलब','अच्छा','अं'):
                flags.append(stamp(w.start)+'  '+w.word)
    if not lines:raise ValueError('No speech detected')
    p=fresh(src,'captions','.srt')
    p.write_text('\n'.join(lines),'utf8')
    p.with_suffix('.fillers.txt').write_text('\n'.join(flags),'utf8')
    return p
def notes(src):
    p=src.with_name('Notes.json')
    return json.loads(p.read_text('utf8')) if p.is_file() else []
def plan(src,topic):
    events=notes(src)
    chapters=['00:00 Introduction'];prev=0
    try:limit=duration(src)
    except Exception:limit=None
    for n in events:
        t=int(n['ms']/1000)
        if n.get('title') and t-prev>=10 and (limit is None or limit-t>=10):
            chapters.append((stamp(t) if t>=3600 else stamp(t)[3:])+' '+n['title']);prev=t
    if len(chapters)<3:chapters.append('Draft only. Add at least three timestamps, each section at least 10 seconds.')
    elif limit is None:chapters.append('Confirm the last section lasts 10 seconds before publishing.')
    clicks=[n['ms']/1000 for n in events if 'u' in n]
    caps=sorted(src.parent.glob(src.stem+'-captions*.srt'),key=lambda p:p.stat().st_mtime)
    speech=[]
    if caps:
        for block in re.split(r'\n\s*\n',caps[-1].read_text('utf8').strip()):
            lines=block.splitlines()
            if len(lines)<3:continue
            h,m,s=lines[1][:8].split(':');speech.append((3600*int(h)+60*int(m)+int(s),' '.join(lines[2:])))
    intro=' '.join(b for a,b in speech if a<30)
    title=topic.strip() or src.stem
    terms={t.lower() for t in title.split() if len(t)>3}
    missing=', '.join(sorted(t for t in terms if t not in intro.lower()))
    body=[title+' | Step-by-step walkthrough','How to get started with '+title,
          title+' • Practical demo','','Description',intro[:300] or 'Follow along as I demonstrate '+title+'.','','Chapters',*chapters,
          '','Opening review',intro or 'Generate captions first. Show the outcome in the first 30 seconds.']
    if intro and missing:body.append('Check that the opening delivers these title terms: '+missing)
    ranks={}
    for t in clicks:ranks[int(t//20)]=ranks.get(int(t//20),0)+1
    for t,text in speech:ranks[t//20]=ranks.get(t//20,0)+len(text.split())/20
    highlights=sorted(ranks,key=ranks.get,reverse=True)[:3]
    body+=['','Candidate highlights based on activity, review before publishing']
    for i in highlights:body.append(stamp(i*20)+' – '+stamp(min(limit or 1e9,i*20+20)))
    dest=fresh(src,'publishing','.txt');dest.write_text('\n'.join(body),'utf8');return dest
def smart_short(src,encoder):
    points=[n['ms']/1000 for n in notes(src) if 'u' in n]
    t=max(points,key=lambda t:sum(t<=v<t+25 for v in points)) if points else 0
    t=max(0,t-2)
    return export(src,t,t+30,True,encoder)
def package_tracks(src):
    inputs=[src]+[src.with_name(s+'.webm') for s in ['Voice','Music','Clicks','Screen'] if src.with_name(s+'.webm').exists() and s!=src.stem]
    cmd=['-nostdin','-n']
    for item in inputs:cmd+=['-i',item]
    cmd+=['-map','0:v:0']
    for i in range(len(inputs)):cmd+=['-map',f'{i}:a:0?']
    dest=fresh(src,'tracks','.mkv');run(cmd+['-c','copy',dest]);return dest
def replay(src,amount=1.6,style='ring'):
    # Redraw click cues from the editable sidecar on a clean screen source.
    import cv2,numpy as np,tempfile
    events=[(n['ms']/1000,n['u'],n['v']) for n in notes(src) if 'u' in n]
    if not events:raise ValueError('Enable Notes and tracking before recording. Select Screen.webm.')
    cap=cv2.VideoCapture(str(src));fps=cap.get(5) or 30
    w,h=int(cap.get(3)),int(cap.get(4))
    if w*h==0:raise ValueError('Could not read video')
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)/'render.avi';out=cv2.VideoWriter(str(path),cv2.VideoWriter_fourcc(*'MJPG'),fps,(w,h))
        if not out.isOpened():raise ValueError('MJPEG encoder unavailable')
        idx=-1;scale=1.;cx=cy=.5;i=0
        try:
            while True:
                ok,frame=cap.read()
                if not ok:break
                t=cap.get(cv2.CAP_PROP_POS_MSEC)/1000 or i/fps;i+=1
                while idx+1<len(events) and events[idx+1][0]<=t:idx+=1
                if idx>=0:
                    start,x,y=events[idx]
                    scale+=((amount if t-start<1.7 else 1)-scale)*.18
                    cx+=(x-cx)*.22;cy+=(y-cy)*.22
                    if scale>1.005:
                        dx,dy=int(w/scale),int(h/scale)
                        a,b=int(cx*(w-dx)),int(cy*(h-dy))
                        frame=cv2.resize(frame[b:b+dy,a:a+dx],(w,h))
                    if style=='ring' and t-start<.55:
                        cv2.circle(frame,(int(w*(scale*x-(scale-1)*cx)),int(h*(scale*y-(scale-1)*cy))),int(14+70*(t-start)),(176,245,35),4,cv2.LINE_AA)
                out.write(frame)
        finally:cap.release();out.release()
        dest=fresh(src,'replay','.mp4')
        run(['-nostdin','-n','-i',path,'-i',src,'-map','0:v:0','-map','1:a:0?','-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac',dest])
        return dest
def covers(src):
    d=duration(src)
    if not d:raise ValueError('Remux to MKV first to build a seekable timeline')
    return '\n'.join(str(thumbnail(src,d*t)) for t in (.12,.48,.82))

def audio_trim(src,start,stop):
    if not math.isfinite(start+stop) or start<0 or (stop and stop<=start):raise ValueError('Check start and end seconds')
    dest=fresh(src,'trim','.wav')
    args=['-v','error','-nostdin','-n','-i',src,'-ss',start,'-map','0:a:0']
    if stop:args+=['-t',stop-start]
    try:
        run(args+['-c:a','pcm_s16le',dest])
        if dest.stat().st_size<=80:raise ValueError('No audio at this time')
    except Exception:
        dest.unlink(missing_ok=True)
        raise
    return dest
