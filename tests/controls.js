const fs=require('fs'),path=require('path')
const read=p=>fs.readFileSync(path.join(__dirname,p),'utf8')
const app=read('../VloggerKit.html').split('<script>')[1].split('</script>')[0].replace('/*MONITORS*/[]','[[0,0,1920,1080]]')
for(const test of ['capture.js','presets.js','queue.js','music_icon.js','mixer.js','backgrounds.js','review.js']){
 const mock=read('mock.js')+(['backgrounds.js','review.js'].includes(test)?'\nglobal.location={protocol:"http:",hostname:"127.0.0.1"};global.fetch=async()=>{throw Error("mock")}':'')
 const p=require('child_process').spawnSync(process.execPath,[],{input:[mock,app,read(test)].join('\n'),encoding:'utf8'})
 console.log(p.stdout)
 if(p.status!==0){console.error(p.stderr);process.exit(1)}
}
