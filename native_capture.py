"""Windows desktop recorder. DirectX frames and WASAPI packets share one monotonic clock."""
import audioop
import ctypes
import math
import os
import queue
import secrets
import threading
import time
from ctypes import wintypes
from fractions import Fraction

import av
import mss
import pyaudiowpatch as pa
from PIL import Image
import cv2
import numpy as np
from media import RECORD

user = ctypes.windll.user32
clock = time.perf_counter


def overlay(image, pos, hits, pointer, pulse):
    x,y = pos
    mint = (218,255,99,255)
    if 0<=x<image.shape[1] and 0<=y<image.shape[0]:
        if pointer=='Spotlight':
            mask = np.zeros(image.shape[:2],np.uint8)
            cv2.circle(mask,pos,80,255,-1)
            dim = cv2.convertScaleAbs(image,alpha=.5)
            cv2.copyTo(image,mask,dim)
            image[:] = dim
        if pointer=='Mint orbit':
            cv2.circle(image,pos,22,mint,4,cv2.LINE_AA)
        if pointer=='Focus dot':
            cv2.circle(image,pos,9,mint,-1,cv2.LINE_AA)
        elif pointer!='Off':
            arrow = np.array([(0,0),(4,24),(10,16),(16,26),(21,23),(14,13),(24,12)],np.int32)+pos
            cv2.fillPoly(image,[arrow],(255,255,255,255))
            cv2.polylines(image,[arrow],True,(40,25,10,255),2,cv2.LINE_AA)
    for a,b,t,right in hits:
        f = (clock()-t)/.55
        if not 0<=f<1: continue
        r = 12+int(58*(2*f-f*f))
        pen = (50,160,255,255) if right else (180,250,35,255)
        size = max(1,round(6*(1-f)))
        if pulse=='Ripple':
            cv2.circle(image,(a,b),r,pen,size,cv2.LINE_AA)
        elif pulse=='Starburst':
            for angle in range(10):
                u,v = math.cos(angle*math.pi/5),math.sin(angle*math.pi/5)
                cv2.line(image,(a+int(r*u),b+int(r*v)),
                         (a+int((r+14)*u),b+int((r+14)*v)),pen,size,cv2.LINE_AA)


def directx(m):
    # DXcam selects the primary output by default. Never substitute another monitor.
    if m['left'] or m['top']:
        return None
    cam = None
    try:
        import dxcam
        cam = dxcam.create(output_color='BGRA')
        if (cam.width,cam.height)==(m['width'],m['height']):
            return cam
    except Exception:
        pass
    if cam:
        cam.release()
    return None


def encoder(w,h,fps):
    for name,fmt,opts in [
        ('h264_nvenc','bgra',dict(preset='p1',tune='ull',zerolatency='1')),
        ('libx264','yuv420p',dict(preset='ultrafast',tune='zerolatency'))]:
        try:
            ctx = av.CodecContext.create(name,'w')
            ctx.width,ctx.height,ctx.pix_fmt = w,h,fmt
            ctx.time_base = Fraction(1,fps)
            ctx.options = opts
            ctx.open()
            return name,fmt,opts
        except av.FFmpegError:
            continue
    raise RuntimeError('No usable H.264 encoder')


class Take:
    def __init__(self, monitor, width, pointer, pulse, system, mic, fps=30, preview=True):
        self.fps,self.show_preview = fps,preview
        self.backend,self.frames,self.cam = "",0,None
        self.monitor, self.width = monitor, width
        self.pointer, self.pulse = pointer, pulse
        self.sources = [k for k,on in [('system',system),('mic',mic)] if on]
        self.stop = threading.Event()
        self.paused = False
        self.elapsed = self.clicks = self.level = 0
        self.heard = False
        self.error = self.path = self.preview = None
        self.ready = False
        self.events = queue.SimpleQueue()
        self.thread = threading.Thread(target=self.run)

    def mouse(self):
        p = wintypes.POINT()
        last = 0
        while not self.stop.wait(.006):
            buttons = sum(k for k in (1,2) if user.GetAsyncKeyState(k)&0x8000)
            if buttons & ~last and not self.paused and user.GetCursorPos(ctypes.byref(p)):
                self.events.put((p.x,p.y,clock(),bool(buttons&2)))
            last = buttons

    def run(self):
        streams = []
        timer = ctypes.windll.winmm.timeBeginPeriod(1)==0
        engine = None
        try:
            if self.sources:
                engine = pa.PyAudio()
            for kind in self.sources:
                info = (engine.get_default_wasapi_loopback() if kind=='system'
                        else engine.get_default_input_device_info())
                rate = int(info['defaultSampleRate'])
                channels = min(2, int(info['maxInputChannels']))
                packets = queue.SimpleQueue()

                def receive(data, count, timing, flags, q=packets, ch=channels, hz=rate):
                    if self.ready and not self.paused and data:
                        if ch==1:
                            data = audioop.tostereo(data,2,1,1)
                        if hz!=48000:
                            data = audioop.ratecv(data,2,2,hz,48000,None)[0]
                        q.put((clock(),data))
                    return (None, pa.paContinue)

                stream = engine.open(format=pa.paInt16, channels=channels, rate=rate,
                                     input=True, input_device_index=info['index'],
                                     frames_per_buffer=rate//50, stream_callback=receive)
                streams.append((kind,stream,packets))
            folder = RECORD/(str(int(time.time()*1000))+'-'+secrets.token_hex(4))
            folder.mkdir(parents=True)
            partial = folder/'Combined.partial'
            with mss.MSS() as screen, av.open(str(partial),'w',format='mp4') as out:
                self.encode(screen,out,streams)
            if self.frames > 0:
                self.path = partial.rename(folder/'Combined.mp4')
        except Exception as e:
            self.error = str(e) or repr(e)
        finally:
            if timer:
                ctypes.windll.winmm.timeEndPeriod(1)
            self.stop.set()
            self.ready = False
            if self.cam:
                self.cam.release()
            for _,stream,_ in streams:
                stream.close()
            if engine:
                engine.terminate()

    def encode(self,screen,out,streams):
        m = screen.monitors[self.monitor]
        fps = self.fps
        w,h = self.width,round(self.width*9/32)*2
        scale = min(w/m['width'],h/m['height'])
        sw,sh = round(scale*m['width']),round(scale*m['height'])
        left,top = (w-sw)//2,(h-sh)//2
        def xy(x,y):
            return left+round((x-m['left'])*scale),top+round((y-m['top'])*scale)
        # Initialize desktop duplication before NVENC on hybrid graphics laptops.
        self.cam = directx(m)
        name,fmt,opts = encoder(w,h,fps)
        v = out.add_stream(name,rate=fps)
        v.width,v.height,v.pix_fmt = w,h,fmt
        v.bit_rate = int(w*h*(8 if fps==60 else 5))
        v.options = opts
        self.backend = ('DXGI' if self.cam else 'GDI')+' / '+name
        canvas = np.zeros((h,w,4),dtype=np.uint8)
        view = canvas[top:top+sh,left:left+sw]
        if streams:
            audio = out.add_stream('aac',rate=48000)
            audio.layout = 'stereo'
            audio.bit_rate = 128000
        out.start_encoding()
        pending = [{} for _ in streams]
        cursor = 0

        def sound(until,final=False):
            nonlocal cursor
            if not streams:
                return
            for buf,(kind,stream,q) in zip(pending,streams):
                if not stream.is_active() and not final:
                    raise RuntimeError(kind+' device disconnected')
                while not q.empty():
                    stamp,data = q.get()
                    if stamp < resume:
                        continue
                    end = round((stamp-start)*48000)
                    offset = max(cursor,end-len(data)//4)
                    if abs(offset-buf.get('end',-99999))<1440:
                        offset = max(cursor,buf['end'])
                    buf['end'] = offset+len(data)//4
                    if kind=='system':
                        self.level = audioop.rms(data,2)
                        self.heard |= self.level>5
                    while data:
                        index,shift = divmod(offset,960)
                        block = buf.setdefault(index,bytearray(3840))
                        n = min(len(data),3840-shift*4)
                        block[shift*4:shift*4+n] = data[:n]
                        data = data[n:]
                        offset += n//4
            while cursor+960 <= until*48000:
                pcm = bytes(3840)
                for buf in pending:
                    part = buf.pop(cursor//960,None)
                    if part:
                        pcm = audioop.add(pcm,bytes(part),2)
                frame = av.AudioFrame(format='s16',layout='stereo',samples=960)
                frame.planes[0].update(pcm)
                frame.sample_rate,frame.pts,frame.time_base = 48000,cursor,Fraction(1,48000)
                for packet in audio.encode(frame):
                    out.mux(packet)
                cursor += 960

        threading.Thread(target=self.mouse,daemon=True).start()
        # Hold one video packet until its actual display duration is known.
        held = None
        def emit(packet):
            nonlocal held
            if held is not None:
                held.duration = max(1,packet.pts-held.pts)
                out.mux(held)
            held = packet
        previous = None
        pixels = None
        last_preview = -1
        start = resume = clock()
        last = -1
        hits = []
        p = wintypes.POINT()
        self.ready = True
        while not self.stop.is_set():
            if self.paused:
                before = clock()
                while self.paused and not self.stop.wait(.02):
                    pass
                resume = clock()
                start += resume-before
                hits.clear()
                continue
            self.elapsed = clock()-start
            tick = int(self.elapsed*fps)
            if tick<=last:
                self.stop.wait(min(.002,max(.0001,(last+1)/fps-self.elapsed)))
                continue
            if self.cam:
                # Allow a late desktop refresh to arrive without missing the next tick.
                deadline = start+(tick+.32)/fps
                while True:
                    fresh = self.cam.grab(copy=False,new_frame_only=True)
                    if fresh is not None:
                        pixels = fresh
                        break
                    if clock()>=deadline or self.stop.wait(.0007):
                        break
                if pixels is None:
                    if self.elapsed>1:
                        self.cam.release()
                        self.cam = None
                        self.backend = 'GDI / '+name
                    continue
            else:
                pixels = np.asarray(screen.grab(m))
            if pixels.shape[:2]!=(m['height'],m['width']):
                raise RuntimeError('Display size changed. Restart capture.')
            if left or top:
                canvas.fill(0)
            cv2.resize(pixels,(sw,sh),dst=view,interpolation=cv2.INTER_LINEAR)
            while not self.events.empty():
                x,y,t,right = self.events.get()
                x,y = xy(x,y)
                if left<=x<left+sw and top<=y<top+sh:
                    hits.append((x,y,t,right))
                    self.clicks += 1
            hits = [hit for hit in hits if clock()-hit[2]<.55]
            user.GetCursorPos(ctypes.byref(p))
            pos = xy(p.x,p.y)
            if not (left<=pos[0]<left+sw and top<=pos[1]<top+sh): pos=(-100,-100)
            overlay(canvas,pos,hits,self.pointer,self.pulse)
            # Compare after compositing so mouse movement and ripples survive idle desktops.
            sound(self.elapsed-.12)
            if previous is not None and cv2.norm(canvas,previous,cv2.NORM_INF)<=2:
                last = tick
                continue
            frame = av.VideoFrame.from_ndarray(canvas,format="bgra")
            frame.pts,frame.time_base = (tick if self.frames else 0),Fraction(1,fps)
            for packet in v.encode(frame):
                emit(packet)
            self.frames += 1
            if self.show_preview and self.elapsed-last_preview>=.2:
                self.preview = Image.fromarray(cv2.cvtColor(cv2.resize(canvas,(320,180)),cv2.COLOR_BGRA2RGB))
                last_preview = self.elapsed
            last = tick
            previous,canvas = canvas,previous if previous is not None else np.zeros_like(canvas)
            view = canvas[top:top+sh,left:left+sw]
        sound(self.elapsed,True)
        for packet in v.encode(None):
            emit(packet)
        if held is not None:
            held.duration = max(1,round(self.elapsed*fps)-held.pts)
            out.mux(held)
        if streams:
            for packet in audio.encode(None):
                out.mux(packet)
