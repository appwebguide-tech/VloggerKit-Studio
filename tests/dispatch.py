import tempfile,sys,os
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
with tempfile.TemporaryDirectory(prefix='recordings test ') as d:
    os.environ.update(LOCALAPPDATA=d,TOONDESK_FOLDER=d)
    import studio
    sid='1234567890123-abcd1234'
    path=Path(d)/sid/'Screen.webm'
    path.parent.mkdir()
    path.write_bytes(b'placeholder')
    with patch.object(studio.subprocess,'Popen') as launch:
        studio.route('edit-take/'+sid+'/Screen',b'')
        launch.assert_called_once_with([sys.executable,str(studio.HOME/'editor.py'),str(path)])
        for key in [sid+'/Notes',sid+'/../Screen',sid+'/Voice','other/Screen']:
            try:studio.route('edit-take/'+key,b'')
            except ValueError:pass
            else:raise AssertionError(key)
        assert launch.call_count==1
    print('Editor path, missing tracks and invalid selection passed')
