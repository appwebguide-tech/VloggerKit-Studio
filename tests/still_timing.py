'Windows-only regression check for held frames and preserved MP4 presentation time.'
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import av,numpy as np
from io import BytesIO
import native_capture as nc
class Screen:
 monitors=[None,dict(width=320,height=180,left=0,top=0)]
 def grab(self,m):
  if take.elapsed>1.1:take.stop.set()
  return np.full((180,320,4),80 if take.elapsed<.5 else 180,np.uint8)
nc.directx=lambda m:None
sink=BytesIO()
take=nc.Take(1,320,'Off','Off',False,False,60,False)
with av.open(sink,'w',format='mp4') as out: take.encode(Screen(),out,[])
sink.seek(0)
with av.open(sink) as f:
 times=[v.time for v in f.decode(video=0)]
 assert len(times)==2 and times[0]==0 and .49<=times[1]<.56,times
 assert 1.09<f.duration/av.time_base<1.25,f.duration
 print('Two stills, two encoded frames, full duration preserved')
