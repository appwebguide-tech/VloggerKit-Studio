;(async()=>{
;
const calls=[];api=async (path,body)=>{calls.push(path);return {}}
preset('vlog');for(const k of ['camera','voiceFile','camFile','clean','stems','disk','notes','raw'])$(k).checked=true;
await $('connect').onclick();$('rec').onclick();assert.equal(recorders.length,7)
for(const r of recorders)r.ondataavailable({data:new Blob(['first'])})
$('rec').onclick();await new Promise(r=>setImmediate(r))
assert(!finishing);assert.equal(waiting,0)
assert.equal(calls.filter(t=>t.startsWith('finish/')).length,8)
assert.equal(calls.filter(t=>t.startsWith('append/')).length,15)
assert($('writeLog').textContent.startsWith('Saved'))
$('end').onclick()
console.log('7 parallel disk queues + notes passed')
})().catch(e=>{console.error(e);process.exit(1)})
