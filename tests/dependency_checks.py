"""Offline regression checks. Requires working FFmpeg and FFprobe on PATH."""
import os,sys,tempfile,shutil,subprocess,json,contextlib,io
from pathlib import Path
from unittest.mock import patch
from email import policy
from email.parser import BytesParser
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
with tempfile.TemporaryDirectory() as tmp:
    os.environ['LOCALAPPDATA']=tmp
    import dependencies as d,media,launcher,support,setup
    ff=Path(shutil.which('ffmpeg'));probe=Path(shutil.which('ffprobe'))
    a=Path(tmp)/'portable with spaces'/'bin';a.mkdir(parents=True)
    b=Path(tmp)/'other';b.mkdir()
    # Use hard links or copies for the portable builds. Shared DLL builds may require their original directory.
    def put(p,where):
        try:os.link(p,where)
        except OSError:shutil.copy2(p,where)
    tool=a/d.NAMES['ffmpeg'];sibling=a/d.NAMES['ffprobe']
    put(ff,tool)
    with patch.object(d,'common',return_value=[a.parent]):
        state=d.scan()
        assert state['tools']['ffmpeg']['path']==str(tool)
        assert not state['tools']['ffprobe']
        put(probe,sibling)
        assert d.scan(True)['tools']['ffprobe']['path']==str(sibling)
        assert media.ff()==str(tool) and media.ff('ffprobe')==str(sibling)
    assert d.FILE.exists()
    with patch.object(d,'common',return_value=[]):
        d._verified.clear()
        assert d.resolve()==str(tool)
        assert d.resolve('ffprobe')==str(sibling)
    print('Portable paths, independent FFprobe status and persisted cache passed')
    moved=b/tool.name;tool.rename(moved)
    with patch.object(d,'common',return_value=[b]):
        assert d.resolve()==str(moved)
        assert d.read()['tools']['ffmpeg']['path']==str(moved)
        try:d.scan(True,{'ffmpeg':sibling})
        except ValueError:pass
        else:raise AssertionError('Invalid program accepted')
        assert d.resolve()==str(moved)
        d.FILE.write_text('invalid',encoding='utf8')
        assert d.resolve()==str(moved)
    print('Stale path repair, wrong executable rejection and corrupt cache checks passed')
    with patch.object(d,'common',return_value=[ff.parent,probe.parent]):
        state=d.scan(True,{'ffmpeg':ff,'ffprobe':probe})
    with patch.object(setup,'scan',return_value=state),patch('builtins.input',return_value='1'),patch('subprocess.check_call') as install,contextlib.redirect_stdout(io.StringIO()):
        setup.main();install.assert_not_called()
    launcher.remember(Path(sys.executable));assert launcher.environment()==Path(sys.executable)
    print('Existing installation skipped and Python selection restored')
    try:raise RuntimeError('private detail XYZ')
    except Exception as e:support.record('Editor',e)
    uid,subject,body=support.draft()
    assert 'VloggerKit Studio' in subject
    assert 'XYZ' not in body and tmp not in body and d.VERSION in body
    msg=BytesParser(policy=policy.default).parsebytes(support.store(uid,subject,body).read_bytes())
    assert str(msg['To'])=='appwebguide@gmail.com' and 'Editor' in msg.get_content()
    print('Local draft, version, address, sanitized diagnostics passed')
