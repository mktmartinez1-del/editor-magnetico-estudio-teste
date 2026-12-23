// Folha de quadros para conferir um template: node quadros.js <template.html> <saida.jpg> "<query>" t1 t2 t3 ...
// A moldura vermelha marca a zona segura do Reels (no formato cheia).
const path=require('path'),{execSync}=require('child_process'),fs=require('fs');
let pw;try{pw=require('playwright')}catch(e){pw=require('playwright-core')}
(async()=>{const [html,out,query,...ts]=process.argv.slice(2);let exe=process.env.CHROME;
 const b=await pw.chromium.launch(Object.assign(exe?{executablePath:exe}:{},{args:['--allow-file-access-from-files','--ignore-gpu-blocklist','--enable-unsafe-swiftshader']}));const p=await b.newPage({viewport:{width:1080,height:1920}});
 const errs=[];p.on('pageerror',e=>errs.push(e.message));
 await p.goto('file://'+path.resolve(html)+'?render&'+(query||''));await p.evaluate(()=>document.fonts.ready);
 const H=await p.evaluate(()=>document.getElementById('stage').offsetHeight);const files=[];
 for(const t of ts){await p.evaluate(async t=>{window.seek(+t);if(window.esperar)await window.esperar();},t);const f=out.replace(/\.jpg$/,'')+'_'+t+'.png';await p.screenshot({path:f,clip:{x:0,y:0,width:1080,height:H}});files.push(f);}
 await b.close();
 const box=H>1000?',drawbox=x=15:y=50:w=220:h=335:color=red@0.5:t=1':'';
 execSync(`ffmpeg -loglevel error -y ${files.map(f=>'-i '+f).join(' ')} -filter_complex "${files.map((f,i)=>`[${i}]scale=270:-1${box}[v${i}]`).join(';')};${files.map((f,i)=>`[v${i}]`).join('')}${files.length>1?'hstack=inputs='+files.length:'null'}" ${out}`);
 files.forEach(f=>fs.unlinkSync(f));if(errs.length)console.log('ERROS',errs);console.log('ok',out);})();
