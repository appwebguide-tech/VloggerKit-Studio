;(async()=>{
 $('lowLight').checked=true;
 let corrected;
 const testExposure=value=>{
  corrected=null;
  correctLight({getImageData:()=>({data:new Uint8ClampedArray(640*360*4).fill(value)}),
                putImageData:f=>corrected=f.data})
 };
 testExposure(190);assert.equal(corrected,null);
 testExposure(25);assert(corrected[0]>25);assert.equal(corrected[3],25);
 testExposure(2);assert.equal(corrected,null);assert.match($('lightStatus').textContent,/shutter/);
 $('lowLight').checked=false;testExposure(25);assert.equal(corrected,null);
 preset('vlog');assert.equal(bgNumber(),0);assert.equal(cameraMode(),'');
 api=async path=>{assert.equal(path,'check-matte');return {time:14,name:'Test'}};await $('checkPortrait').onclick();assert.match($('checkResult').textContent,/Test ready/);
 const draws=[],targets=[],calls=[],completed=[];
 ctx.drawImage=(...args)=>draws.push(args);
 plate.naturalWidth=1672;plate.naturalHeight=941;plate.complete=true;
 const source=c=>targets.push(c);
 cameraAI(source);assert.deepEqual(targets,[ctx]);targets.length=0;
 inputFrame.toBlob=cb=>completed.push(cb);
 const apiResult=()=>({width:640,height:360,close(){this.closed=true}});
 api=async m=>{calls.push(m);return apiResult()};
 $('pick0').onclick();assert.equal(bgNumber(),4);
 cameraAI(source);cameraAI(source);
 assert.equal(completed.length,1);assert.equal(targets.length,1);
 assert.equal(targets[0],inputCtx);assert.equal(aiFrame,null);
 await completed.shift()(new Blob());assert.equal(calls[0],'matte');assert(aiFrame);
 const original=aiFrame;
 for(let i=0;i<9;i++){
   $('pick'+i).onclick();assert.equal(bgNumber(),4+i);
   assert.equal($('pick'+i)['aria-pressed'],'true');
   draws.length=0;cameraAI(source);
   assert.equal(draws[0][0],plate);assert.equal(draws[1][0],person);
   const [,x,y,w,h]=draws[0],cw=plate.naturalWidth/3,ch=plate.naturalHeight/3;
   assert.equal(Math.floor(x/cw),i%3);assert.equal(Math.floor(y/ch),Math.floor(i/3));
   assert(x+w<cw*(i%3+1)&&y+h<ch*(Math.floor(i/3)+1));
   assert(Math.abs(w/h-16/9)<1e-6);assert.equal(aiFrame,original)
 }
 $('backdrop').selectedIndex=1;refreshBackground();draws.length=0;cameraAI(source);
 assert.equal(draws[0][0],matched);assert.equal(draws[1][0],person);
 $('backdrop').selectedIndex=2;$('bgColor').value='#332211';refreshBackground();cameraAI(source);
 assert.equal(ctx.fillStyle,'#332211');
 $('backdrop').selectedIndex=3;refreshBackground();draws.length=0;cameraAI(source);assert(!draws.length);
 $('photoBg').files=[{name:'choice.jpg',type:'image/jpeg',size:200}];
 global.createImageBitmap=async()=>({width:400,height:900,close(){}});
 await $('photoBg').onchange();cameraAI(source);assert(bgPhoto);assert.equal(draws[0][0],bgPhoto);
 $('clearPhoto').onclick();assert(!bgPhoto);
 $('pick6').onclick();$('engine').selectedIndex=1;$('engine').onchange();
 assert(original.closed);assert(!aiFrame);await completed.shift()(new Blob());assert(!aiFrame);
 let finish,stale=apiResult();api=()=>new Promise(r=>{finish=r});
 cameraAI(source);const old=completed.shift()(new Blob());
 $('ai').value='anime';$('ai').onchange();finish(stale);await old;
 assert.equal(cameraMode(),'portrait-anime');assert(stale.closed);assert(!aiFrame);
 $('ai').value='';$('engine').selectedIndex=2;refreshBackground();assert.equal(cameraMode(),'rembg');
 api=async()=>{throw Error('Missing model')};
 cameraAI(source);await completed.shift()(new Blob());assert(modelError);
 draws.length=0;cameraAI(source);assert.equal(draws.length,1);assert.equal(draws[0][0],plate);
 assert(!completed.length);assert(!targets.includes(ctx));$('retryCut').onclick();assert(!modelError);
 cam={};$('combined').checked=true;
 api=async()=>{throw Error('No person detected.')};
 cameraAI(source);await completed.shift()(new Blob());assert(miss&&cameraPending());assert(!aiFrame);
 retryAt=0;api=async()=>apiResult();
 cameraAI(source);await completed.shift()(new Blob());assert(aiFrame);assert(!cameraPending());cam=null;
 lastCut=performance.now()-3000;cameraAI(source);assert(!aiFrame);
 preset('recommended');assert.equal(bgNumber(),0);assert($('backgrounds').hidden);
 console.log('Nine crops, no raw fallback, original, blur, solid, custom, engines, one in flight, stale results, retry and preset reset passed')
})().catch(e=>{console.error(e);process.exitCode=1})
