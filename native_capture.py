"""Windows desktop recorder. GDI frames and WASAPI packets share one monotonic clock."""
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
from PIL import Image, ImageDraw
from media import RECORD

user = ctypes.windll.user32
clock = time.perf_counter


def overlay(image, pos, hits, pointer, pulse):
    d = ImageDraw.Draw(image, 'RGBA')
    x, y = pos
    if pointer == 'Spotlight':
        layer = Image.new('RGBA', image.size, (0, 5, 20, 115))
        ImageDraw.Draw(layer).ellipse((x-70,y-70,x+70,y+70), fill=(0,0,0,0))
        image.paste(layer, mask=layer)
    if pointer == 'Mint orbit':
        d.ellipse((x-17,y-17,x+17,y+17), (20,200,150,55), '#63ffda', 3)
    if pointer == 'Focus dot':
        d.ellipse((x-7,y-7,x+7,y+7),'#16caa5','white',2)
    elif pointer != 'Off':
        d.polygon([(x,y),(x+4,y+21),(x+9,y+15),(x+15,y+24),(x+19,y+21),
                   (x+13,y+12),(x+21,y+11)], '#ffffff', '#102331', 2)
    for a,b,t,right in hits:
        f = (clock()-t)/.55
        if not 0 <= f < 1:
            continue
        r = 10+int(40*(2*f-f*f))
        color = (255,160,50) if right else (35,250,180)
        ink = (*color, int(255*(1-f)))
        if pulse == 'Ripple':
            d.ellipse((a-r,b-r,a+r,b+r), outline=ink, width=4)
        elif pulse == 'Starburst':
            for i in range(10):
                u,v = math.cos(i*math.pi/5), math.sin(i*math.pi/5)
                d.line((a+r*u,b+r*v,a+(r+12)*u,b+(r+12)*v), ink, 4)


class Take:
    def __init__(self, monitor, width, pointer, pulse, system, mic):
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
            with mss.MSS() as screen, av.open(str(partial),'w',format='webm') as out:
                self.encode(screen,out,streams)
            if self.elapsed > 0:
                self.path = partial.rename(folder/'Combined.webm')
        except Exception as e:
            self.error = str(e) or repr(e)
        finally:
            self.stop.set()
            self.ready = False
            for _,stream,_ in streams:
                stream.close()
            if engine:
                engine.terminate()

    def encode(self,screen,out,streams):
        m = screen.monitors[self.monitor]
        w = min(self.width,m['width'])//2*2
        h = round(m['height']*w/m['width']/2)*2
        def xy(x,y):
            return round((x-m['left'])*w/m['width']),round((y-m['top'])*h/m['height'])
        v = out.add_stream('libvpx',rate=30)
        v.width,v.height,v.pix_fmt = w,h,'yuv420p'
        v.bit_rate = w*h*5
        v.options = {'deadline':'realtime','cpu-used':'8','lag-in-frames':'0','threads':'6'}
        if streams:
            audio = out.add_stream('libopus',rate=48000)
            audio.layout = 'stereo'
            audio.bit_rate = 128000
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
            tick = int(self.elapsed*30)
            if tick<=last:
                self.stop.wait(.003)
                continue
            snap = screen.grab(m)
            # Scale the packed screen pixels in libswscale before drawing overlays.
            raw = av.VideoFrame(snap.width,snap.height,'bgra')
            plane = raw.planes[0]
            if plane.line_size == snap.width*4:
                plane.update(snap.raw)
                im = raw.reformat(width=w,height=h,format='rgb24',interpolation='FAST_BILINEAR').to_image()
            else:
                im = Image.frombytes('RGB',snap.size,snap.bgra,'raw','BGRX').resize((w,h))
            while not self.events.empty():
                x,y,t,right = self.events.get()
                x,y = xy(x,y)
                if 0<=x<w and 0<=y<h:
                    hits.append((x,y,t,right))
                    self.clicks += 1
            hits = [hit for hit in hits if clock()-hit[2]<.55]
            user.GetCursorPos(ctypes.byref(p))
            overlay(im,xy(p.x,p.y),hits,self.pointer,self.pulse)
            frame = av.VideoFrame.from_image(im)
            frame.pts,frame.time_base = tick,Fraction(1,30)
            for packet in v.encode(frame):
                out.mux(packet)
            sound(self.elapsed-.12)
            if last//6 != tick//6:
                self.preview = im.resize((320,round(h*320/w)))
            last = tick
        sound(self.elapsed,True)
        for stream in ([v,audio] if streams else [v]):
            for packet in stream.encode(None):
                out.mux(packet)
