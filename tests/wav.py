import os, pathlib, tempfile,subprocess,sys,wave,array
def audio(p):
    with wave.open(str(p),'rb') as f:
        assert f.getsampwidth()==2 and f.getframerate()==48000 and f.getnchannels()==2
        return array.array('h',f.readframes(f.getnframes()))
with tempfile.TemporaryDirectory() as d:
    p=pathlib.Path(d)
    for code in ['s16','s24','s32','f32']:
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=frequency=440:duration=1.6:sample_rate=48000','-ac','2','-c:a','pcm_'+code+'le',str(p/(code+'.wav'))],check=True)
    subprocess.run(['node',str(pathlib.Path(__file__).with_name('controls.js'))],env=dict(os.environ,VKS_WAV_DIR=d),check=True)
    expected=audio(p/'s16.wav')
    for item in p.glob('normalized*.wav'):
        a=audio(item)
        assert len(a)==len(expected) and max(a)>2000
        err=max(abs(x-y) for x,y in zip(a,expected))
        print(item.name, len(a)//2,'frames, peak error',err)
        assert err<=1
