"""Verify a local --check recording with the native decoder, without uploading it."""
import sys
import math
from array import array
from pathlib import Path
import av


def verify(path):
    peaks = []
    sound = array('h')
    resampler = av.AudioResampler(format='s16',layout='mono',rate=8000)
    with av.open(str(path)) as take:
        for frame in take.decode():
            if isinstance(frame,av.AudioFrame):
                for chunk in resampler.resample(frame):
                    sound.frombytes(bytes(chunk.planes[0])[:chunk.samples*2])
            else:
                image = frame.to_image().resize((640,400))
                pixels = sum(1 for r,g,b in image.getdata() if r<125 and g>145 and 95<b<235)
                peaks.append((frame.time or 0,pixels))
    assert len(peaks)>50 and peaks[-1][0]>11, 'Short or missing video'
    assert abs(len(sound)/8000-peaks[-1][0])<0.5, 'Audio and video lengths differ'
    assert sum(p>=25 for _,p in peaks)>20, 'Pointer missing'
    assert max(p for _,p in peaks)>95, 'No ripple detected. Click a target during the test.'
    tones = []
    for i in range(0,len(sound)-2000,2000):
        samples = sound[i:i+2000]
        omega = 2*math.pi*523/8000
        power = math.hypot(sum(x*math.cos(j*omega) for j,x in enumerate(samples)),
                           sum(x*math.sin(j*omega) for j,x in enumerate(samples)))/len(samples)
        if power>10:
            tones.append(i/8000)
    assert all(any(abs(t-target)<.65 for t in tones) for target in (1,4,7,10)), tones
    print('Verified',len(peaks),'frames, pointer, click effect and four 523 Hz tone windows')


if __name__=='__main__':
    verify(Path(sys.argv[1]))
