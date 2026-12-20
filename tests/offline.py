import os,sys,tempfile,subprocess,urllib.request,json
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[1]);sys.path.insert(0,str(Path.cwd()))
with tempfile.TemporaryDirectory() as d:
 os.environ.update(NO_BROWSER='1',TOONDESK_FOLDER=d)
 import media,dependencies
 src=Path(d)/'input.webm'
 media.run(['-loglevel','error','-f','lavfi','-i','testsrc2=size=640x360:rate=30:duration=4','-f','lavfi','-i','sine=duration=4','-c:v','libvpx','-speed','8','-threads','3','-c:a','libopus',src])
 p=subprocess.Popen([sys.executable,'studio.py'],stdout=subprocess.PIPE,text=True)
 try:
  p.stdout.readline();url=p.stdout.readline().strip()
  assert 'VloggerKit Studio '+dependencies.VERSION in urllib.request.urlopen(url).read().decode()
  def post(q,body=b''):
   req=urllib.request.Request(url+q,body,{'Origin':url.rsplit('/',2)[0],'X-Studio':'4'})
   return json.load(urllib.request.urlopen(req))
  assert post('health')['free']>0
  sid='1234567890123-aaaa1234'
  for label in ('Combined','Camera','Voice','Raw','Music','Clicks','Screen'):
   t='/'+sid+'/'+label+'/'
   assert 'error' in post('append'+t+'1',b'bad')
   b=src.read_bytes()
   for i in range(4):
    chunk=b[len(b)*i//4:len(b)*(i+1)//4]
    assert 'file' in post('append'+t+str(i),chunk)
   if label!='Raw':
    dst=Path(post('finish'+t+'4')['file']);assert dst.read_bytes()==b
  takes=post('recent')['takes']
  assert len(takes)==1 and takes[0]['tracks'][0]=='Combined' and 'Raw' not in takes[0]['tracks']
  play=url+'play/'+sid+'/Combined'
  assert urllib.request.urlopen(play).read()==b
  for chunk,expected in [('bytes=10-19',b[10:20]),('bytes=-6',b[-6:]),('bytes=30-',b[30:])]:
   resp=urllib.request.urlopen(urllib.request.Request(play,headers={'Range':chunk}))
   assert resp.status==206 and resp.read()==expected
  for target,code in [(play+'/extra',404),(url+'play/'+sid+'/Raw',404),(play,416)]:
   try:urllib.request.urlopen(urllib.request.Request(target,headers={'Range':'bytes=99999999999-'}))
   except urllib.error.HTTPError as e:assert e.code==code
   else:raise AssertionError(target)
  assert 'error' in post('edit-take/'+sid+'/Raw')
  assert abs(media.duration(media.audio_trim(dst,1,2))-1)<0.1
  print('HTTP playback, ranges, audio trim, incomplete file rejection and multipart disk checks passed')
 finally:p.terminate();p.wait()
 print(media.recover())
 print(media.remux(dst),media.thumbnail(dst,1),media.analyse(dst))
 print(media.export(dst,0,2,True,noise=True))
 print(media.export(dst,1,3,False,'libx264',1.3,voice=src))
 print('duration',media.duration(dst))
 print(media.covers(dst),media.package_tracks(dst))
 (dst.parent/'Notes.json').write_text('[{"ms":0,"title":"Intro"},{"ms":500,"u":0.5,"v":0.4,"title":"Demo"}]')
 (dst.parent/'Screen-captions.srt').write_text("1\n00:00:00,200 --> 00:00:01,300\nA quick demo.\n")
 print(media.plan(dst,'A quick demo').read_text())
 print(media.smart_short(dst,'libx264'))
 truncated=dst.with_name('Partial.webm.part')
 truncated.write_bytes(src.read_bytes()[:int(.7*src.stat().st_size)])
 salvaged=media.remux(truncated,'salvaged')
 print('salvaged seconds',media.duration(salvaged))
 assert media.duration(salvaged)>0
