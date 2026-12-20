const assert=require('node:assert/strict'),links=[],nodes={},track={stop(){},readyState:'live'},stream=()=>({getVideoTracks:()=>[track],getTracks:()=>[track],getAudioTracks:()=>[track],addTrack(){}})
global.window={confirm:()=>true,addEventListener(){}}
global.document={createElement:()=>({play(){},videoWidth:640,videoHeight:360,style:{},captureStream:stream,getContext:()=>new Proxy({getImageData:()=>({data:new Uint8ClampedArray(640*360*4)})},{get:(o,k)=>o[k]||(()=>{})})}),getElementById:k=>nodes[k]??={...document.createElement(),selectedIndex:0,setAttribute(k,v){this[k]=v},value:k==='res'?1280:.25,prepend:a=>links.push(a.download)}}
Object.defineProperty(global,'navigator',{value:{mediaDevices:{getDisplayMedia:stream,getUserMedia:stream}}})
global.AudioContext=class{resume(){} close(){} createMediaStreamDestination(){return {stream:stream()}} createMediaStreamSource(){return {connect(){}}}}
global.MediaRecorder=class{state='inactive';start(){this.state='recording'}stop(){this.state='inactive';this.ondataavailable({data:new Blob(['x'])});this.onstop()}}
track.getSettings=()=>({displaySurface:'browser'})
global.Audio=class{constructor(){this.paused=true;this.currentTime=0}pause(){this.paused=true}async play(){this.paused=false}}
function unit(){return {threshold:{},knee:{},gain:{setTargetAtTime(){}},connect(){return this},disconnect(){},getFloatTimeDomainData(){}}}
Object.assign(AudioContext.prototype,{createAnalyser:unit,createMediaElementSource:unit,createGain:unit,createDynamicsCompressor:unit,createMediaStreamSource:unit})
global.cancelAnimationFrame=()=>{}
global.MediaStream=class{constructor(a=[]){this.a=a}getAudioTracks(){return this.a}getVideoTracks(){return []}getTracks(){return this.a}}
let requests=[];navigator.mediaDevices.getDisplayMedia=async opts=>({...stream(),getAudioTracks:()=>opts.audio?[track]:[]})
navigator.mediaDevices.getUserMedia=async opts=>{requests.push(opts);return {...stream(),getVideoTracks:()=>opts.video?[track]:[],getAudioTracks:()=>opts.audio?[track]:[]}}
global.EventSource=class{close(){}}
global.Option=class{}
document.getElementById('monitor').add=()=>{}
global.location={protocol:"file:"}
global.setInterval=()=>1
MediaRecorder.prototype.pause=function(){this.state='paused'}
MediaRecorder.prototype.resume=function(){this.state='recording'}
document.getElementById('ai').value=''
global.AbortSignal=AbortSignal
global.File=global.File||require('node:buffer').File
for(const k of ['takeList','trackList']){
 const n=document.getElementById(k)
 n.replaceChildren=()=>{n.value=''}
 n.add=o=>{if(!n.value)n.value=o.value}
}
global.Option=class{constructor(k,v){this.value=v}}
Object.assign(document.getElementById('watch'),{paused:true,load(){},removeAttribute(){},pause(){this.paused=true},play(){this.paused=false}})
