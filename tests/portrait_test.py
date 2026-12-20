"""Exercise real localhost PNG transport, model caching and compositing with a synthetic mask."""
import sys,os,tempfile,io,threading,json,urllib.request
from pathlib import Path
from unittest.mock import patch
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
with tempfile.TemporaryDirectory() as directory:
    os.environ.update(LOCALAPPDATA=directory,TOONDESK_FOLDER=directory)
    import studio,vision,portrait
    from http.server import ThreadingHTTPServer
    marker=b'1234TFL3'+b'0'*180000
    with patch.object(portrait.urllib.request,'urlopen',return_value=io.BytesIO(marker)) as fetch:
        assert portrait.load_model()==marker and portrait.load_model()==marker
        assert fetch.call_count==1
    with patch.object(portrait,'make_portrait',side_effect=ImportError()),patch.object(portrait,'make_rembg',return_value='existing'):
        assert portrait.create('auto')=='existing'
    def cut(im):
        m=Image.new('L',im.size,0)
        m.paste(255,(160,40,480,360))
        return m
    cut.engine='test'
    studio.root='/test-only/'
    server=ThreadingHTTPServer(('127.0.0.1',0),studio.Handler)
    studio.host='127.0.0.1:'+str(server.server_port)
    origin='http://'+studio.host
    def post(path,body=b''):
        req=urllib.request.Request(origin+studio.root+path,body,{'Origin':origin,'X-Studio':'4'})
        return urllib.request.urlopen(req,timeout=5)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        with urllib.request.urlopen(origin+studio.root+'backdrops.png') as r:
            assert r.headers['Content-Type']=='image/png'
            im=Image.open(io.BytesIO(r.read()))
            assert im.size==(1672,941)
            im.verify()
        jpeg=io.BytesIO()
        Image.new('RGB',(640,360),(250,30,45)).save(jpeg,'JPEG')
        with patch.object(portrait,'create',return_value=cut) as factory,patch.object(vision,'anime',side_effect=lambda im:im.copy()):
            for action in ('matte','portrait','rembg'):
                assert json.load(post('check-'+action))['name']=='test'
                for mode in (action,action+'-anime'):
                    r=post(mode,jpeg.getvalue())
                    assert r.headers['Content-Type']=='image/png'
                    data=Image.open(io.BytesIO(r.read())).convert('RGBA')
                    assert data.size==(640,360)
                    a=data.getchannel('A')
                    assert a.getpixel((1,1))==0 and a.getpixel((300,200))==255
                    assert 0<a.getpixel((160,100))<255
                    assert data.getpixel((300,200))[1]<40 and data.getpixel((300,200))[0]>220
                    # Regression check. The actual Restroom crop must retain the foreground.
                    with Image.open(studio.HOME/'backdrops.png') as sheet:
                        room=sheet.crop((562,318,1110,623)).resize((640,360)).convert('RGBA')
                    mixed=Image.alpha_composite(room,data)
                    assert mixed.getpixel((300,200))==data.getpixel((300,200))
                    assert mixed.getpixel((2,2))==room.getpixel((2,2))
            assert factory.call_count==3
            for fill,expected in [(0,'No person'),(255,'No background')]:
                vision.models['auto']=lambda im:Image.new('L',im.size,fill)
                assert expected in json.load(post('matte',jpeg.getvalue()))['error']
            vision.models['auto']=cut
            assert post('matte',jpeg.getvalue()).headers['Content-Type']=='image/png'
            assert post('anime',jpeg.getvalue()).headers['Content-Type']=='image/jpeg'
            assert 'error' in json.load(post('matte',b'broken'))
        print('Cache reuse, fallback, gallery, model check, mask PNG, anime pairing, feathering and invalid frame passed')
    finally:server.shutdown();server.server_close()
