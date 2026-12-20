"""Validate desktop --check or --check60 motion, timing and four tone bursts."""
import sys
import av
import cv2
import numpy as np


def verify(path, fps):
    times, motion, levels = [], [], []
    with av.open(path) as container:
        video = container.streams.video[0]
        assert (video.codec_context.width, video.codec_context.height) == (1920,1080)
        assert video.codec_context.name == 'h264'
        assert container.streams.audio[0].codec_context.name == 'aac'
        for frame in container.decode(video=0):
            times.append(frame.time)
            gray = frame.reformat(width=480,height=270,format='gray').to_ndarray()
            if len(times)>1:
                motion.append(int((cv2.absdiff(gray,last)>6).sum()))
            last = gray
    with av.open(path) as container:
        resampler = av.AudioResampler(format='flt',layout='mono',rate=8000)
        for frame in container.decode(audio=0):
            for block in resampler.resample(frame):
                levels.append(block.to_ndarray().ravel())
    samples = np.concatenate(levels)
    duration = times[-1] + 1/fps
    print(f'{len(times)} frames in {duration:.3f}s, {len(times)/duration:.2f} fps, {sum(n>3 for n in motion)} visible changes, longest interval {max(np.diff(times)):.3f}s, audio {len(samples)/8000:.3f}s')
    assert 11.9<duration<12.4 and abs(len(samples)/8000-duration)<.25
    assert len(times)/duration >= fps*.95 and min(np.diff(times))>0
    assert sum(n>3 for n in motion)>len(times)*.5, 'Too few changes on moving test screen'
    matches=[]
    for i in range(0,len(samples)-2000,2000):
        spec=np.abs(np.fft.rfft(samples[i:i+2000]))
        if max(spec[130:132])>1:
            matches.append(i/8000)
    print('523 Hz windows',matches)
    assert all(any(abs(t-target)<.65 for t in matches) for target in [1,4,7,10])


if __name__=='__main__':
    verify(sys.argv[1],int(sys.argv[2]))
