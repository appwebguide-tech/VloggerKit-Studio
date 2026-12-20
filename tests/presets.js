;(async()=>{

assert.equal(gainTarget(-60,1000),.45);assert.equal(gainTarget(-25,1100),.1);assert.equal(gainTarget(-60,1600),.1);assert.equal(gainTarget(-60,2000),.45)
for(const [mode,n] of [['recommended',1],['quiet',1],['tutorial',1],['vlog',4],['live',0]]){
if(mode!=='live')preset(mode)
else {preset('quiet');$('combined').checked=false}
if(mode==='vlog')for(const k of ['camFile','clean','voiceFile'])$(k).checked=true;
if(mode==='tutorial'){track.getSettings=()=>({displaySurface:'monitor'});$('monitor').value=0;$('sound').selectedIndex=3}
await $('connect').onclick();console.log(mode,$('status').textContent)
if(mode==='tutorial'){feed.onmessage({data:'[960,540,0]'});feed.onmessage({data:'[960,540,1]'});assert.equal(bursts.length,1);assert.equal(point.u,.5);frame()}
assert.equal($('rec').disabled,!n)
if(n){$('rec').onclick();assert.equal(recorders.length,n);$('pause').onclick();assert(pauseAt);$('pause').onclick();assert(!pauseAt);$('rec').onclick();await new Promise(r=>setImmediate(r));assert.equal(links.length,n);links.length=0}
$('end').onclick()
}
assert.deepEqual(requests.map(o=>!!o.video),[false,false,true]);console.log('pass')
preset('quiet');$('capture').checked=false;$('camera').checked=true;await $('connect').onclick();assert(cam);assert(!screenVideo);$('end').onclick();
preset('recommended');$('capture').checked=false;$('combined').checked=false;$('voiceFile').checked=true;await $('connect').onclick();$('rec').onclick();assert.equal(recorders.length,1);$('rec').onclick();await new Promise(r=>setImmediate(r));assert(links[0].endsWith('Voice.webm'));$('end').onclick();
for(let i=0;i<3;i++){$('tune').selectedIndex=i;$('loop').onclick();assert(instrumental.size>700000)}console.log('voice-only, camera-only and 3 music loops passed')
})().catch(e=>{console.error(e);process.exit(1)})
