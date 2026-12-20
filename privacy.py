"""Offline review pass. OCR cannot guarantee removal of private information."""
import re,tempfile
from pathlib import Path
from media import fresh,run
def redact(src):
    import cv2,pytesseract,shutil
    from dependencies import resolve
    pytesseract.pytesseract.tesseract_cmd=resolve('tesseract')
    cap=cv2.VideoCapture(str(src));fps=cap.get(5) or 30
    w,h=int(cap.get(3)),int(cap.get(4))
    if not w*h:raise ValueError('Unreadable video')
    hits=0
    with tempfile.TemporaryDirectory(dir=src.parent) as tmp:
        avi=Path(tmp)/'draft.avi';out=cv2.VideoWriter(str(avi),cv2.VideoWriter_fourcc(*'MJPG'),fps,(w,h))
        if not out.isOpened():raise ValueError('MJPEG encoder unavailable')
        i=0;boxes=[]
        try:
            while True:
                ok,frame=cap.read()
                if not ok:break
                if i%max(1,round(fps/3))==0:
                    data=pytesseract.image_to_data(cv2.cvtColor(frame,cv2.COLOR_BGR2RGB),output_type=pytesseract.Output.DICT)
                    boxes=[]
                    for j,word in enumerate(data['text']):
                        if '@' in word or len(re.sub(r'\D','',word))>=6:
                            x,y,a,b=[data[k][j] for k in ['left','top','width','height']]
                            boxes.append((max(0,x-12),max(0,y-10),x+a+12,y+b+10));hits+=1
                for x,y,u,v in boxes:cv2.rectangle(frame,(x,y),(u,v),(0,0,0),-1)
                out.write(frame);i+=1
        finally:cap.release();out.release()
        dest=fresh(src,'CHECK-MASKS','.mp4')
        run(['-nostdin','-n','-i',avi,'-i',src,'-map','0:v','-map','1:a:0?','-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac',dest])
        return f'{hits} OCR matches. Inspect for misses and sync. {dest}'
