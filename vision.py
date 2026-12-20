"""Optional local webcam models. Frames stay in memory."""
from pathlib import Path
import threading,io
lock=threading.Lock()
models={}
class DetectionMiss(ValueError):
    """Normal frame without a usable foreground."""

MODES=('anime','matte','portrait','rembg','matte-anime','portrait-anime','rembg-anime')

def anime(im):
    import numpy as np
    from PIL import Image
    import onnxruntime as rt
    path=Path(__file__).with_name('anime.onnx')
    if not path.exists():raise ValueError('Place a compatible AnimeGAN RGB ONNX model beside studio.py')
    if 'anime' not in models:models['anime']=rt.InferenceSession(str(path),providers=['CPUExecutionProvider'])
    session=models['anime'];inp=session.get_inputs()[0]
    nchw=inp.shape[1]==3
    dims=inp.shape[2:4] if nchw else inp.shape[1:3]
    h,w=[v if isinstance(v,int) and v>0 else base for v,base in zip(dims,(192,320))]
    a=np.asarray(im.resize((w,h)),dtype=np.float32)/127.5-1
    out=session.run(None,{inp.name:(a.transpose(2,0,1) if nchw else a)[None]})[0][0]
    if out.shape[0]==3:out=out.transpose(1,2,0)
    return Image.fromarray(np.clip((out+1)*127.5,0,255).astype('uint8')).resize(im.size)

def transform(data,mode):
    if mode not in MODES:raise ValueError('Unknown camera mode')
    try:
        from PIL import Image,ImageFilter
        from portrait import create
        with Image.open(io.BytesIO(data)) as src:
            if src.size!=(640,360):raise ValueError('Unexpected camera size')
            im=src.convert('RGB')
        with lock:
            if mode=='anime':result=anime(im)
            else:
                engine=mode.split('-')[0]
                if engine=='matte':engine='auto'
                if engine not in models:models[engine]=create(engine)
                predict=models[engine]
                mask=predict(im)
                # Retry a dim miss with locally enhanced contrast, keeping the
                # unmodified preview colors for the final foreground.
                if sum(mask.histogram()[128:])<1152:
                    low,high=im.convert('L').getextrema()
                    if 24<high<160 and high-low>20:
                        from PIL import ImageOps
                        mask=predict(ImageOps.autocontrast(im,cutoff=1))
                if mask.size!=im.size or mask.mode!='L':raise ValueError('Invalid mask')
                hist=mask.histogram()
                if sum(hist[128:])<1152:
                    raise DetectionMiss('No person detected. Face the camera in good light. Retrying automatically. Try another engine if needed.')
                if sum(hist[:100])<1152:
                    raise DetectionMiss('No background detected. Step back from the camera. Retrying automatically.')
                # Remove low-confidence background haze and isolated speckles.
                mask=mask.point(lambda p:(p-65)*255/140).filter(ImageFilter.MedianFilter(3))
                mask=mask.filter(ImageFilter.GaussianBlur(1.1))
                # Send actual camera pixels and their matching alpha as one RGBA image.
                result=anime(im) if mode.endswith('-anime') else im
                result.putalpha(mask)
    except ImportError as e:
        option='4' if 'anime' in mode or 'rembg' in mode else '8'
        raise RuntimeError('Camera dependency unavailable. Run Setup_Optional.cmd option '+option+' and restart.') from e
    buf=io.BytesIO()
    if mode=='anime':result.save(buf,'JPEG',quality=85)
    else:result.save(buf,'PNG',compress_level=1)
    return buf.getvalue()

def check(engine):
    """Warm up the selected model without touching any device or recording."""
    import time
    try:
        from PIL import Image
        from portrait import create
        with lock:
            if engine not in models:models[engine]=create(engine)
            frame=Image.new('RGB',(640,360),(95,95,95))
            predict=models[engine]
            predict(frame)
            start=time.perf_counter()
            mask=predict(frame)
            if mask.size!=frame.size or mask.mode!='L':raise ValueError('Unexpected mask dimensions')
            return {'time':round((time.perf_counter()-start)*1000,1),
                    'name':getattr(predict,'engine','Person detection')}
    except ImportError as e:
        option='4' if engine=='rembg' else '8'
        raise RuntimeError('Run Setup_Optional.cmd option '+option+', then restart VloggerKit.') from e
