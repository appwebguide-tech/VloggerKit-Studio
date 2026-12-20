"""Linux Chromium integration test with simulated capture devices and real WebM encoding."""
from playwright.sync_api import sync_playwright
from pathlib import Path
import tempfile,subprocess,base64,shutil
import numpy as np
html=Path(__file__).resolve().parents[1]/'VloggerKit.html'
with sync_playwright() as pw,tempfile.TemporaryDirectory() as tmp:
    browser=pw.chromium.launch(executable_path=shutil.which('chromium') if Path('/usr/lib/chromium/chromium').exists() else None,args=['--autoplay-policy=no-user-gesture-required'])
    page=browser.new_page()
    page.on('pageerror',lambda e:print('Browser error',e))
    page.route(html.as_uri(),lambda r:r.fulfill(content_type='text/html',body=html.read_text(encoding='utf8').replace('/*MONITORS*/[]','[[0,0,1280,720]]')))
    page.goto(html.as_uri())
    page.set_default_timeout(6000)
    page.evaluate("""async()=>{
    window.EventSource=class {close(){}};
    const c=document.createElement('canvas'); c.width=1280;c.height=720;
    const brush=c.getContext('2d');brush.fillStyle='#333';
    const stream=c.captureStream(30);
    setInterval(()=>brush.fillRect(0,0,1280,720),32);
    stream.getVideoTracks()[0].getSettings=()=>({displaySurface:'monitor'});
    const ac=window.generator=new AudioContext(),tone=ac.createOscillator(),dest=ac.createMediaStreamDestination();
    tone.frequency.value=440;tone.connect(dest);tone.start();await ac.resume();
    stream.addTrack(dest.stream.getAudioTracks()[0]);
    navigator.mediaDevices.getDisplayMedia=async opts=>{if(!opts.audio)throw Error('missing audio request');return stream};
    preset('recommended');$('mic').checked=false;
    $('pointer').selectedIndex=0;$('sound').selectedIndex=3;
    await $('connect').onclick();
    feed.onmessage({data:'[200,200,0]'});feed.onmessage({data:'[200,200,1]'});feed.onmessage({data:'[200,200,0]'});
    }""")
    page.wait_for_function('heard && !pointerIssue() && !audioIssue()')
    page.wait_for_timeout(650)
    page.evaluate('begin()')
    page.wait_for_timeout(450)
    page.evaluate("feed.onmessage({data:'[640,360,1]'})")
    page.wait_for_timeout(650)
    page.evaluate("feed.onmessage({data:'[200,200,0]'})")
    page.wait_for_timeout(350)
    page.evaluate('stopTake()')
    page.wait_for_function('chosen?.blob && !finishing')
    blob=page.evaluate("""async()=>new Promise(resolve=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result);reader.readAsDataURL(chosen.blob)})""")
    browser.close()
    path=Path(tmp)/'Combined.webm'
    path.write_bytes(base64.b64decode(blob.split(';base64,',1)[1]))
    def decode(*args):
        return subprocess.check_output(['ffmpeg','-v','error','-i',str(path),*args,'-'])
    sound=np.frombuffer(decode('-ac','1','-ar','8000','-f','f32le'),dtype='<f4')
    hz=np.abs(np.fft.rfft(sound)).argmax()*8000/len(sound)
    assert abs(hz-440)<3 and sound.std()>.01,hz
    frames=np.frombuffer(decode('-vf','crop=120:120:580:300','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo'),dtype=np.uint8).reshape(-1,120,120,3)
    green=(frames[:,:,:,1]>135)&(frames[:,:,:,0]<110)
    y,x=np.ogrid[-60:60,-60:60]
    radius=np.hypot(x,y)
    orbit=green[:,(radius>14)&(radius<20)].sum(axis=1)
    ripple=green[:,radius>24].sum(axis=1)
    assert ((orbit>50)&(ripple==0)).any() and (orbit==0).any(),orbit
    assert (ripple>50).any(),ripple
    print('Combined WebM decoded',round(hz,1),'Hz, pointer frames',sum(orbit>50),'ripple frames',sum(ripple>50),'total',len(frames))
