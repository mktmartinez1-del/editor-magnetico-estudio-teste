// Quadros parados dos templates, para o storyboard: node storyboard.js jobs.json
// jobs.json = [{"html": ".../00_m12.html", "query": "tema=...&formato=cheia", "fracs": [0.35, 0.75], "saida": ".../00"}]
// Grava <saida>_a.png, <saida>_b.png ... (transparente: PNG com alfa) e imprime a duração de cada template.
const path=require('path'),fs=require('fs'),{execSync}=require('child_process');
let pw;try{pw=require('playwright')}catch(e){pw=require('playwright-core')}
(async()=>{
 const jobs=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
 let exe=process.env.CHROME;if(!exe){try{exe=execSync('npx --yes hyperframes@0.9.81 browser path',{stdio:['ignore','pipe','ignore']}).toString().trim().split('\n').pop()}catch(e){}}
 const b=await pw.chromium.launch(Object.assign(exe&&fs.existsSync(exe)?{executablePath:exe}:{},{args:['--allow-file-access-from-files','--ignore-gpu-blocklist','--enable-unsafe-swiftshader']}));
 const res=[];
 for(const j of jobs){
  const p=await b.newPage({viewport:{width:1080,height:1920}});const errs=[];p.on('pageerror',e=>errs.push(e.message));
  await p.goto('file://'+path.resolve(j.html)+'?render&'+(j.query||''));await p.evaluate(()=>document.fonts.ready);
  const I=await p.evaluate(()=>({T:window.DURATION,W:document.getElementById('stage').offsetWidth,H:document.getElementById('stage').offsetHeight,alpha:document.documentElement.classList.contains('alpha')}));
  await p.setViewportSize({width:I.W,height:I.H});const files=[];
  for(const [k,f] of (j.fracs||[0.4,0.8]).entries()){
   await p.evaluate(async t=>{window.seek(t);if(window.esperar)await window.esperar();},I.T*f);
   const out=j.saida+'_'+'abcdef'[k]+'.png';await p.screenshot({path:out,omitBackground:I.alpha});files.push(out);}
  res.push({dur:I.T,arquivos:files,alfa:I.alpha,erros:errs});await p.close();}
 await b.close();console.log(JSON.stringify(res));})();
