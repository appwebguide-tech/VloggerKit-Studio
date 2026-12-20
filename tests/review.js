;(async()=>{
 const log=[];api=async path=>{log.push(path);return {}};
 preset('vlog');$('disk').checked=true;$('clean').checked=$('voiceFile').checked=true;
 await $('connect').onclick();await $('rec').onclick();await $('rec').onclick();
 await new Promise(r=>setImmediate(r))
 assert(!finishing&&!$('review').hidden);assert.equal(chosen.label,'Combined');const id=chosen.id;
 await $('watchTake').onclick();assert(!watch.paused);assert.equal(watch.src,'play/'+id+'/Combined');
 $('trackList').value='Voice';selectRecording();assert(watch.paused);
 await $('editTake').onclick();assert.equal(log.at(-1),'edit-take/'+id+'/Voice');
 await $('showTake').onclick();assert.equal(log.at(-1),'show-take/'+id+'/Voice')
 $('end').onclick();preset('quiet');$('disk').checked=false;
 await $('connect').onclick();await $('rec').onclick();await $('rec').onclick();await new Promise(r=>setImmediate(r))
 assert(!chosen.disk&&chosen.blob);assert.equal(takes.size,2);
 await $('editTake').onclick();assert(chosen.disk);assert(log.at(-1).startsWith('edit-take/'));
 $('closeReview').onclick();assert($('review').hidden)
 console.log('Review, parallel tracks, direct editor hand-off, folder, memory save and edit passed')
})().catch(e=>{console.error(e);process.exit(1)})
