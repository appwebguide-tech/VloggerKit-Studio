import os,sys,tempfile,json,base64
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
with tempfile.TemporaryDirectory() as tmp:
    os.environ['LOCALAPPDATA']=tmp
    import studio
    data=dict(gap=3,size=11,opacity=90,shape=1,image='data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jR6kAAAAASUVORK5CYII=')
    assert studio.route('badge-get',b'')=={}
    studio.route('badge-save',json.dumps(data).encode())
    assert studio.route('badge-get',b'')==data
    for change in [dict(gap=30),dict(opacity=0),dict(image='data:image/png;base64,eHl6')]:
        try:studio.route('badge-save',json.dumps({**data,**change}).encode())
        except ValueError:pass
        else:raise AssertionError('Bad data accepted')
    assert studio.route('badge-get',b'')==data
    studio.route('badge-clear',b'')
    assert studio.route('badge-get',b'')=={}
    print('Local icon save, validation and removal passed')
