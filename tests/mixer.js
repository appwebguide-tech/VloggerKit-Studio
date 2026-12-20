;(async()=>{
const fs=require('node:fs'),path=require('node:path')
const base=process.env.VKS_WAV_DIR;
if(base){
 for(const name of ['s16','s24','s32','f32']){
 const file=new File([fs.readFileSync(path.join(base,name+'.wav'))],name+'.WAV',{type:'application/octet-stream'})
 const normalized=await playableTrack(file);
 assert.equal(normalized.type,'audio/wav')
 fs.writeFileSync(path.join(base,'normalized-'+name+'.wav'),Buffer.from(await normalized.arrayBuffer()))
 }
}
const first=renderLoop('acoustic 84 bpm',1)
const second=renderLoop('quiet 65 bpm',2)
$('musicPanel').scrollIntoView=()=>{}
$('openMix').onclick()
$('mixFile').files=[first];await $('mixFile').onchange()
assert.equal(instrumental,first);assert.equal($('nowMusic').textContent,first.name)
assert.equal($('play').disabled,true);assert(!$('listenMix').disabled)
await $('listenMix').onclick();assert(audition);stopListen()
await $('connect').onclick()
assert.equal($('play').disabled,false);assert(player.paused)
$('rec').onclick();await Promise.resolve();assert(!player.paused);assert(managed);musicAnalyser.getFloatTimeDomainData=data=>data.fill(.125);duck();assert.equal($('musicDb').textContent,'-18 dB')
$('pause').onclick();assert(player.paused);$('pause').onclick();assert(!player.paused)
$('rec').onclick();await new Promise(r=>setImmediate(r));assert(player.paused)
await $('mixDrop').ondrop({preventDefault(){},dataTransfer:{files:[second]}})
assert.equal(instrumental,second);assert.equal($('nowMusic').textContent,second.name)
$('tune').value='Window light';await $('loop').onclick();assert.equal(instrumental.name,'Window light.wav')
await $('useCustom').onclick();assert.equal(instrumental,second)
$('withRec').checked=false;$('rec').onclick();assert(player.paused);$('rec').onclick();await new Promise(r=>setImmediate(r))
await $('play').onclick();assert(!player.paused)
$('music').checked=false;$('music').onchange();assert(player.paused)
$('clearMix').onclick();assert(!instrumental&&!prepared&&$('play').disabled);assert(!selectedTrack&&!customTrack&&!audition&&!downloadUrl&&player.paused);assert($('wavOffer').hidden)
await applyTrack(new File(['not audio'],'bad.wav'));assert(mixError&&$('play').disabled)
await applyTrack(first);assert(!mixError)
$('end').onclick();await $('connect').onclick();assert.equal(instrumental,first);assert(player.paused)
$('end').onclick()
console.log('Mixer file picker, Listen, auto-start, pause, stop, drop, preset switching, manual start, invalid WAV and preview restart passed.')
})().catch(e=>{console.error(e);process.exit(1)})
