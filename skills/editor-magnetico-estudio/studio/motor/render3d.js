// Renderiza um template do Studio: node render3d.js <template.html> <saida.mp4|.mov> [fps=30] [query, ex.: "tema=neon-azul&formato=metade"]
// 4 subquadros por quadro (desfoque de movimento). Formato transparente -> ProRes 4444 com alfa (.mov).
// Navegador: o Chrome do HyperFrames (npx hyperframes browser path) ou o do Playwright.
const path=require('path'),{spawn,execSync}=require('child_process');
let pw;try{pw=require('playwright')}catch(e){pw=require('playwright-core')}
(async()=>{
 const [html,out,fpsArg='30',query='']=process.argv.slice(2);const FPS=+fpsArg;
 let exe=process.env.CHROME;if(!exe){try{exe=execSync('npx --yes hyperframes@0.9.81 browser path',{stdio:['ignore','pipe','ignore']}).toString().trim().split('\n').pop()}catch(e){}}
 const b=await pw.chromium.launch(Object.assign(exe&&require('fs').existsSync(exe)?{executablePath:exe}:{},{args:['--allow-file-access-from-files','--ignore-gpu-blocklist','--enable-unsafe-swiftshader']}));
 const p=await b.newPage({viewport:{width:1080,height:1920}});const errs=[];p.on('pageerror',e=>errs.push(e.message));
 await p.goto('file://'+path.resolve(html)+'?render&'+query);await p.evaluate(()=>document.fonts.ready);
 const I=await p.evaluate(()=>({T:window.DURATION,W:document.getElementById('stage').offsetWidth,H:document.getElementById('stage').offsetHeight,alpha:document.documentElement.classList.contains('alpha')}));
 await p.setViewportSize({width:I.W,height:I.H});
 const N=Math.round(I.T*FPS),K=+(process.env.SUB||4),sub=1/(FPS*2*K);
 const vf=K>1?`format=gbrap,tmix=frames=${K}:weights='${Array(K).fill(1).join(' ')}',select='eq(mod(n\\,${K})\\,${K-1})',setpts=N/(${FPS})/TB`:`format=gbrap,setpts=N/(${FPS})/TB`;
 const enc=I.alpha?['-c:v','prores_ks','-profile:v','4','-pix_fmt','yuva444p10le','-vendor','apl0']:['-c:v','libx264','-crf','16','-preset','medium','-pix_fmt','yuv420p','-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart'];
 const ff=spawn('ffmpeg',['-loglevel','error','-y','-f','image2pipe','-framerate',String(FPS*K),'-c:v','png','-i','-','-vf',vf,'-r',String(FPS),...enc,out]);
 ff.stderr.on('data',d=>process.stderr.write(d));let code=null;const closed=new Promise(r=>ff.on('close',c=>{code=c;r();}));ff.stdin.on('error',()=>{});
 for(let f=0;f<N&&code===null;f++)for(let k=0;k<K&&code===null;k++){const t=Math.max(0,f/FPS+(k-1.5)*sub);await p.evaluate(async t=>{window.seek(t);if(window.esperar)await window.esperar();},t);
   const buf=await p.screenshot({type:'png',omitBackground:I.alpha,timeout:0});if(!ff.stdin.write(buf))await Promise.race([new Promise(r=>ff.stdin.once('drain',r)),closed]);}
 ff.stdin.end();await closed;await b.close();
 if(code!==0){console.error('ffmpeg falhou');process.exit(1);}
 if(errs.length){console.error('erros na página:\n'+errs.join('\n'));process.exit(1);}
 console.log('ok',out,N,'quadros');
})().catch(e=>{console.error(e);process.exit(1);});
