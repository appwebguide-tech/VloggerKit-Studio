;(async()=>{
 const request=navigator.mediaDevices.getDisplayMedia;
 let options;
 navigator.mediaDevices.getDisplayMedia=async o=>{options=o;return {...stream(),getAudioTracks:()=>[]}};
 preset('quiet');assert(!$('system').checked);
 $('pointer').selectedIndex=1;$('pointer').onchange();assert($('track').checked);
 $('system').checked=true;
 window.confirm=message=>{assert.match(message,/Computer audio unavailable/);return false};
 await $('connect').onclick();assert.equal(options.systemAudio,'include');
 assert.match($('status').textContent,/Also share system audio/);
 assert(!active&&$('rec').disabled&&!$('connect').disabled&&streams.length===0);
 navigator.mediaDevices.getDisplayMedia=request;
 $('mic').checked=true;
 $('pulse').selectedIndex=1;$('pulse').onchange();assert($('track').checked);
 await $('connect').onclick();assert.match(pointerIssue(),/Entire Screen/);
 assert.equal(meters.length,2);
 meters[1][0].getFloatTimeDomainData=a=>a.fill(.4);duck();assert(!heard);
 sharedNode.getFloatTimeDomainData=a=>a.fill(.2);duck();assert(heard&&!audioIssue());
 track.muted=true;assert(audioIssue());window.confirm=()=>true;begin();assert(!active);track.muted=false;
 track.getSettings=()=>({displaySurface:'monitor'});$('monitor').value=0;syncFeed();
 const old=feed;syncFeed();old.onmessage({data:'[30,30,1]'});assert(!clickCount);
 $('sound').selectedIndex=3;
 feed.onmessage({data:'[400,200,0]'});feed.onmessage({data:'[400,200,1]'});
 assert.equal(clickCount,1);assert(!pointerIssue());
 $('combined').checked=false;assert.match(pointerIssue(),/Combined/);$('combined').checked=true;
 begin();assert(active);let rays=0;g.lineTo=()=>rays++;
 feed.onmessage({data:'[400,200,0]'});feed.onmessage({data:'[400,200,1]'});
 assert(rays>=8);assert.equal(clickCount,2);stopTake();$('end').onclick();
 console.log('Audio request, missing track, separate mic levels, mute, desktop checks, stale events and recorded starburst draw passed')
})().catch(e=>{console.error(e);process.exitCode=1})
