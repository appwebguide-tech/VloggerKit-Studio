"""Local landscape portrait segmentation. Cache the model separately from app upgrades."""
from pathlib import Path
import os,tempfile,urllib.request
from dependencies import STATE

NAME='selfie_segmenter_landscape.tflite'
FILE=STATE/'models'/NAME
URLS=('https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_segmenter_landscape/float16/latest/'+NAME,
      'https://huggingface.co/litert-community/MediaPipe-ImageSegmenter-Selfie-Landscape/resolve/main/'+NAME)

def load_model():
    def valid(data):
        return 100000<len(data)<4000000 and data[4:8]==b'TFL3'
    if FILE.is_file():
        data=FILE.read_bytes()
        if valid(data):return data
    FILE.parent.mkdir(parents=True,exist_ok=True)
    for url in URLS:
        try:
            with urllib.request.urlopen(url,timeout=25) as response:
                data=response.read(4000000)
            if not valid(data):continue
        except OSError:continue
        fd,name=tempfile.mkstemp(dir=FILE.parent)
        try:
            with os.fdopen(fd,'wb') as f:f.write(data)
            os.replace(name,FILE)
        finally:Path(name).unlink(missing_ok=True)
        return data
    raise RuntimeError('Portrait model download failed. Check internet and retry, or select rembg if installed.')

def make_portrait():
    import mediapipe as mp
    from mediapipe.tasks import python
    from mediapipe.tasks.python import vision
    import numpy as np
    from PIL import Image
    options=vision.ImageSegmenterOptions(base_options=python.BaseOptions(model_asset_buffer=load_model()),
        output_category_mask=False,output_confidence_masks=True)
    segmenter=vision.ImageSegmenter.create_from_options(options)
    def predict(im):
        rgb=np.array(im.resize((256,144)),dtype=np.uint8)
        result=segmenter.segment(mp.Image(image_format=mp.ImageFormat.SRGB,data=rgb))
        masks=result.confidence_masks
        if not masks or len(masks)>2:raise ValueError('Unexpected portrait model output')
        pixels=masks[-1].numpy_view().squeeze()
        if pixels.shape!=(144,256) or not np.isfinite(pixels).all():raise ValueError('Invalid portrait mask')
        return Image.fromarray((np.clip(pixels,0,1)*255).astype('uint8')).resize(im.size,Image.Resampling.BILINEAR)
    predict.engine='MediaPipe'
    return predict

def make_rembg():
    from rembg import new_session,remove
    session=new_session('u2netp')
    def predict(im):return remove(im,session=session,only_mask=True).convert('L')
    predict.engine='rembg'
    return predict

def create(engine):
    if engine=='auto':
        failure=None
        for factory in (make_portrait,make_rembg):
            try:return factory()
            except ImportError:continue
            except Exception as exc:failure=exc
        if failure:raise failure
        raise RuntimeError('Run Setup_Optional.cmd, option 8 for webcam backgrounds, then restart VloggerKit.')
    return {'portrait':make_portrait,'rembg':make_rembg}[engine]()
