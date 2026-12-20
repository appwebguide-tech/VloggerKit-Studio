;(async()=>{
const box={width:200,height:100}
for(const h of [720,1080]){
 const b=badgeBox(h*16/9,h,box,{size:10,gap:3,shape:0})
 assert(Math.abs(b.y+b.height-h*.97)<1e-5)
 assert(Math.abs(b.x+b.width-(h*16/9-h*.03))<1e-5)
 assert.equal(b.width/b.height,2)
}
badge=box;$('iconGap').value=3;$('iconOpacity').value=95;$('iconSize').value=10
const log=[],mockCtx=document.createElement('canvas').getContext('2d')
mockCtx.drawImage=(...a)=>log.push(a)
drawBadge(mockCtx,1280,720,false);assert(!log.length)
for(const i of [0,1,2]){$('iconMode').selectedIndex=i;drawBadge(mockCtx,1280,720,true)}
assert.equal(log.length,3)
assert.deepEqual(log[1].slice(1,5),[50,0,100,100])
$('ccOnly').checked=true;$('provider').selectedIndex=8;sourceUI()
assert.equal($('provider').selectedIndex,0)
$('ccOnly').checked=false;$('provider').selectedIndex=7;sourceUI()
assert($('visit').href.includes('soundza'))
$('topic').value='how to plant tomatoes';buildPrompt();assert($('brief').value.includes('tomatoes'))
const sizes=new Set()
for(let i=0;i<6;i++){
 $('vibe').selectedIndex=i;buildPrompt()
 const f=renderLoop($('brief').value,i),b=Buffer.from(await f.arrayBuffer())
 sizes.add(b.length);assert.equal(b.toString('ascii',0,4),'RIFF');assert.equal(b.readUInt32LE(40),b.length-44)
 assert.equal(b.readUInt32LE(24),24000)
 if(process.env.VKS_SAMPLE_DIR)require('fs').writeFileSync(require('path').join(process.env.VKS_SAMPLE_DIR,i+'.wav'),b)
}
assert.equal(sizes.size,6)

$('iconOn').checked=true;await $('iconRemove').onclick();assert(!badge&&!$('iconOn').checked);
const first=renderLoop('light piano',0)
await importSong(first);assert.equal(selectedTrack.file,first);assert.equal(instrumental,first)
$('musicPanel').scrollIntoView=()=>{}
assert($('music').checked);assert.equal(instrumental,first)
await $('connect').onclick();assert(player.loop);$('loopOnce').checked=true;$('loopOnce').onchange();assert(!player.loop)
$('end').onclick()
console.log('Icon geometry, visibility, licence filter, six WAV styles, import, use and play-once checks passed')
})().catch(e=>{console.error(e);process.exit(1)})
