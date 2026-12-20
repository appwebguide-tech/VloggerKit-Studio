"""On-demand camera, microphone and MediaPipe check. No media files are retained."""
import audioop
import cv2
import numpy as np
import pyaudiowpatch as pa
import vision


def devices():
    messages = []
    try:
        with pa.PyAudio() as engine:
            device = engine.get_default_input_device_info()
            hz = int(device['defaultSampleRate'])
            stream = engine.open(format=pa.paInt16,rate=hz,channels=1,input=True,
                                 input_device_index=device['index'],frames_per_buffer=hz//50)
            try:
                peak = max(audioop.rms(stream.read(hz//50,exception_on_overflow=False),2)
                           for _ in range(100))
                messages.append(f'Microphone {hz} Hz, peak RMS {peak}'+(' (quiet)' if peak<8 else ''))
            finally:
                stream.close()
    except Exception as exc:
        messages.append('Microphone unavailable: '+str(exc))
    try:
        camera = cv2.VideoCapture(0,cv2.CAP_DSHOW)
        try:
            if not camera.isOpened():
                raise RuntimeError('Cannot open default camera')
            for _ in range(24):
                ok,frame = camera.read()
                if not ok:
                    raise RuntimeError('No camera frames')
            h,w = frame.shape[:2]
            gray = cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
            white = float(np.percentile(gray,90))
            dim = white<30 or gray.std()<5
            if 7<=white<135:
                gamma=max(.48,np.log(135/255)/np.log(white/255))
                frame=cv2.LUT(frame,np.rint(255*(np.arange(256)/255)**gamma).astype('uint8'))
                messages.append('Low-light correction active')
            messages.append(f'Camera {w} x {h}'+(' (dark image, check light and shutter)' if dim else ''))
        finally:
            camera.release()
        photo = cv2.imencode('.jpg',cv2.resize(frame,(640,360)))[1].tobytes()
        mask = vision.transform(photo,'portrait')
        messages.append(f'Portrait AI: RGBA output ({len(mask)} bytes)')
    except vision.DetectionMiss:
        messages.append('Portrait AI ran. No usable foreground or background.')
    except Exception as exc:
        messages.append('Camera / AI: '+str(exc.__cause__ or exc))
    return ' | '.join(messages)
