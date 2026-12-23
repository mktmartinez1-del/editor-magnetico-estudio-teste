// Polir: revisão automática de uma página de motion antes da prévia.
// Uso: node polir.js <pagina.html> ["query"] [--passo 0.25] [--de 0] [--ate 30] [--fotos <pasta>] [--json <arquivo>]
// Percorre o vídeo inteiro e aponta, com o segundo exato:
//  ERRO  texto saindo da tela · texto cortado pela moldura · texto escuro direto sobre vídeo/foto/fundo
//  AVISO texto na zona dos botões/legenda do Reels · palavra sozinha na última linha · textos encavalados · letra pequena demais
// Só conta o que fica na tela por pelo menos MIN segundos: entradas e saídas rápidas (deslizes, zooms) não viram alarme falso.
// Sai com código 1 se tiver ERRO. Com --fotos, salva um quadro de cada problema com o texto marcado em vermelho.
const path=require('path'),fs=require('fs'),{execSync}=require('child_process');
let pw;try{pw=require('playwright')}catch(e){pw=require('playwright-core')}
const A=process.argv.slice(2);const opt=k=>{const i=A.indexOf(k);if(i<0)return null;const v=A[i+1];A.splice(i,2);return v;};
const PASSO=+(opt('--passo')||.25),DE=opt('--de'),ATE=opt('--ate'),FOTOS=opt('--fotos'),JSONOUT=opt('--json'),MIN=+(opt('--min')||.5);
const [html,query='']=A;
// zona segura (px no quadro 1080×1920); a marca/@ do topo pode ficar acima com data-polir="ignorar"
const ZS={topo:+(process.env.ZS_TOPO||250),baixo:+(process.env.ZS_BAIXO||420),dir:+(process.env.ZS_DIR||160),dirDe:+(process.env.ZS_DIR_DE||1000)};
if(!html){console.log('uso: node polir.js <pagina.html> ["query"] [--passo 0.25] [--fotos pasta]');process.exit(2);}

// roda dentro da página: mede cada texto visível neste instante
function medir(ZS){
 const W=innerWidth,H=innerHeight,st=document.getElementById('stage')||document.body,out=[];
 const cor=c=>{if(/^(lab|lch|oklab|oklch)/.test(c))return null;const m=c.match(/[\d.]+/g);if(!m)return null;let v=m.map(Number);if(/^color\(/.test(c))v=v.map((x,i)=>i<3?x*255:x);return v;};
 const lum=c=>{const m=cor(c);if(!m)return 1;const[r,g,b]=m;const f=v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)};return .2126*f(r)+.7152*f(g)+.0722*f(b);};
 const alpha=c=>{const m=cor(c);return !m?1:(m.length>3?+m[3]:1);};
 // dentro de algo girado em 3D (celular, notebook): a medida da caixa não bate com a tela, e a letra pequena é de propósito
 const em3d=el=>{let e=el;while(e&&e!==st){const t=getComputedStyle(e).transform;if(t.startsWith('matrix3d')){const m=t.slice(9,-1).split(',').map(Number);if([m[2],m[6],m[8],m[9]].some(v=>Math.abs(v)>.03))return true;}e=e.parentElement;}return false;};
 const visivel=el=>{let op=1,e=el;while(e&&e!==document.documentElement){const s=getComputedStyle(e);if(s.display==='none'||s.visibility==='hidden')return 0;op*=+s.opacity;e=e.parentElement;}return op;};
 const nome=el=>{let e=el;while(e&&e!==st){if(e.id)return '#'+e.id;e=e.parentElement;}return el.tagName.toLowerCase();};
 const costas=el=>{let e=el;while(e&&e!==st){if(getComputedStyle(e).backfaceVisibility==='hidden')return true;e=e.parentElement;}return false;};
 // retângulos de cada linha de texto, apertados na altura da letra (a caixa da fonte é maior que a tinta)
 const linhasDe=(raiz,so)=>{const ls=[];const walk=document.createTreeWalker(raiz,NodeFilter.SHOW_TEXT);let n;
  while(n=walk.nextNode()){if(!n.textContent.trim())continue;if(so&&n.parentElement!==raiz)continue;const fs=parseFloat(getComputedStyle(n.parentElement).fontSize);
   const r=document.createRange();r.selectNodeContents(n);for(const q of r.getClientRects()){if(q.width<1||q.height<2)continue;const c=(q.top+q.bottom)/2;ls.push({l:q.left,r:q.right,t:c-fs*.36,b:c+fs*.36,c});}}return ls;};
 const decor=(el,cs,op)=>parseFloat(cs.fontSize)>500||(alpha(cs.color)*op<.3&&!/text/.test(cs.backgroundClip+cs.webkitBackgroundClip+getComputedStyle(el.parentElement).backgroundClip))||el.closest('[data-polir="ignorar"]');
 const els=[...st.querySelectorAll('*')].filter(el=>!['SCRIPT','STYLE','svg'].includes(el.tagName)&&[...el.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()));
 const blocos=new Set();
 for(const el of els){
  const op=visivel(el);if(op<.6)continue;
  const cs=getComputedStyle(el);if(decor(el,cs,op))continue;
  let bl=false,e=el;while(e&&e!==st){const f=getComputedStyle(e).filter.match(/blur\(([\d.]+)px/);if(f&&+f[1]>3){bl=true;break;}e=e.parentElement;}if(bl)continue;
  const ls=linhasDe(el,true);if(!ls.length)continue;
  const L=Math.min(...ls.map(q=>q.l)),T=Math.min(...ls.map(q=>q.t)),R=Math.max(...ls.map(q=>q.r)),B=Math.max(...ls.map(q=>q.b));
  const dentro=R>0&&L<W&&B>0&&T<H;if(!dentro)continue; // fora por inteiro = invisível, não é problema
  const txt=el.textContent.trim().replace(/\s+/g,' ').slice(0,40);
  const d3=em3d(el);const it={txt,id:nome(el),box:[L,T,R,B].map(Math.round),probs:[],costas:costas(el)||d3};
  if(!d3&&(L<-2||R>W+2||T<-2||B>H+2))it.probs.push(['ERRO','sai da tela']);
  let a=d3?null:el.parentElement;while(a&&a!==st&&a!==document.documentElement){const s=getComputedStyle(a);if(/hidden|clip/.test(s.overflow+s.overflowX+s.overflowY)){if(a.dataset.polir==='corte')break;const q=a.getBoundingClientRect();
   const parcial=R>q.left&&L<q.right&&B>q.top&&T<q.bottom;if(parcial&&(L<q.left-3||R>q.right+3||T<q.top-3||B>q.bottom+3))it.probs.push(['ERRO','cortado pela moldura '+nome(a)]);break;}a=a.parentElement;}
  const corTransp=alpha(cs.color)<.2||cs.webkitTextFillColor==='transparent';
  if(!corTransp&&lum(cs.color)<.18){let e=el,tem=false;while(e&&e!==st){const s=getComputedStyle(e);if(alpha(s.backgroundColor)>.5||(s.backgroundImage!=='none'&&!/text/.test(s.backgroundClip+s.webkitBackgroundClip))){tem=true;break;}e=e.parentElement;}
   if(!tem)it.probs.push(['ERRO','texto escuro direto sobre o fundo (use branco com borda ou caixinha)']);}
  // zona segura do guia de estilo: 250 px em cima, 420 px embaixo, coluna de 160 px à direita a partir de y≈1000
  if(d3){}
  else if(T<ZS.topo)it.probs.push(['AVISO','muito no topo (barra do Reels)']);
  else if(B>H-ZS.baixo)it.probs.push(['AVISO','embaixo, na área da legenda do Reels']);
  else if(R>W-ZS.dir&&B>ZS.dirDe)it.probs.push(['AVISO','atrás dos botões do Reels (curtir, comentar)']);
  if(!d3&&parseFloat(cs.fontSize)<24)it.probs.push(['AVISO',`letra pequena (${Math.round(parseFloat(cs.fontSize))}px)`]);
  let b=el;while(b!==st&&getComputedStyle(b).display==='inline')b=b.parentElement;if(!d3)blocos.add(b);
  out.push(it);
 }
 // palavra/pedaço sozinho na última linha (olha o bloco inteiro, não cada pedaço colorido)
 for(const b of blocos){const ls=linhasDe(b,false).sort((x,y)=>x.c-y.c);const G=[];
  for(const q of ls){const g=G[G.length-1];if(g&&q.c<g.b&&q.c>g.t){g.l=Math.min(g.l,q.l);g.r=Math.max(g.r,q.r);g.t=Math.min(g.t,q.t);g.b=Math.max(g.b,q.b);}else G.push({...q});}
  if(G.length<2)continue;const por=G.map(g=>[g.l,g.r]),ks=por.map((x,i)=>i);const larg=por.map(x=>x[1]-x[0]);const lu=larg[larg.length-1];
  if(lu<Math.max(...larg)*.3&&b.textContent.trim().split(/\s+/).length>1){const txt=b.textContent.trim().replace(/\s+/g,' ').slice(0,40);
   out.push({txt,id:nome(b),box:[G.at(-1).l,G.at(-1).t,G.at(-1).r,G.at(-1).b].map(Math.round),costas:true,probs:[['AVISO','sobrou um pedacinho sozinho na última linha']]});}}
 // textos encavalados (caixas apertadas na altura da letra)
 const base=out.filter(o=>o.box[3]>o.box[1]&&!o.costas);
 for(let i=0;i<base.length;i++)for(let j=i+1;j<base.length;j++){const a=base[i].box,b=base[j].box;
  const ix=Math.max(0,Math.min(a[2],b[2])-Math.max(a[0],b[0])),iy=Math.max(0,Math.min(a[3],b[3])-Math.max(a[1],b[1]));
  const ar=Math.min((a[2]-a[0])*(a[3]-a[1]),(b[2]-b[0])*(b[3]-b[1]));
  if(ar>0&&ix*iy>ar*.25&&!base[i].txt.includes(base[j].txt)&&!base[j].txt.includes(base[i].txt))base[i].probs.push(['AVISO','encavalado com "'+base[j].txt+'"']);}
 const ok=out.filter(o=>o.probs.length);
 // um pedaço colorido dentro de uma frase já apontada pelo mesmo motivo não precisa aparecer de novo
 return ok.filter(o=>!ok.some(x=>x!==o&&x.txt.length>o.txt.length&&x.txt.includes(o.txt)&&o.probs.every(p=>x.probs.some(q=>q[1]===p[1]))));
}
(async()=>{
 let exe=process.env.CHROME;if(!exe){try{exe=execSync('npx --yes hyperframes@0.9.81 browser path',{stdio:['ignore','pipe','ignore']}).toString().trim().split('\n').pop()}catch(e){}}
 const b=await pw.chromium.launch(Object.assign(exe&&fs.existsSync(exe)?{executablePath:exe}:{},{args:['--allow-file-access-from-files','--ignore-gpu-blocklist','--enable-unsafe-swiftshader']}));
 const p=await b.newPage({viewport:{width:1080,height:1920}});const errs=[];p.on('pageerror',e=>errs.push(e.message));
 await p.goto('file://'+path.resolve(html)+'?render&'+query);await p.evaluate(()=>document.fonts.ready);
 const dur=await p.evaluate(()=>window.DURATION);if(!dur){console.log('a página não tem window.DURATION/window.seek');process.exit(2);}
 const t0=DE?+DE:0,t1=ATE?+ATE:dur;const G={};
 for(let t=t0;t<=t1+1e-6;t+=PASSO){const tt=+t.toFixed(3);
  await p.evaluate(async t=>{window.seek(t);if(window.esperar)await window.esperar();},tt);
  const r=await p.evaluate(medir,ZS);
  for(const it of r)for(const [nv,msg] of it.probs){const k=nv+'|'+msg+'|'+it.id+'|'+it.txt;(G[k]=G[k]||{nv,msg,id:it.id,txt:it.txt,ts:[],box:it.box}).ts.push(tt);}}
 // agrupa em trechos e descarta o que é só passagem
 const lista=[];
 for(const g of Object.values(G)){let ini=g.ts[0],ant=g.ts[0];const tr=[];
  for(const t of g.ts.slice(1).concat([1e9])){if(t-ant>PASSO*1.5){tr.push([ini,ant]);ini=t;}ant=t;}
  for(const [a,z] of tr){if(z-a+PASSO>=MIN)lista.push({...g,de:a,ate:+(z+PASSO).toFixed(2)});}}
 lista.sort((x,y)=>(x.nv>y.nv?1:-1)||x.de-y.de);
 const ne=lista.filter(x=>x.nv==='ERRO').length,na=lista.length-ne;
 console.log(`\nPolir · ${path.basename(html)} · ${t0}s a ${t1.toFixed(1)}s, a cada ${PASSO}s`);
 if(!lista.length)console.log('✓ Nada para corrigir.');
 for(const x of lista)console.log(`${x.nv==='ERRO'?'✗ ERRO ':'• aviso'}  ${x.de.toFixed(2)}–${x.ate.toFixed(2)}s  "${x.txt}" (${x.id}): ${x.msg}`);
 console.log(`\n${ne} erro(s), ${na} aviso(s).${errs.length?' Erros de script na página: '+errs.join(' | '):''}`);
 if(JSONOUT)fs.writeFileSync(JSONOUT,JSON.stringify(lista,null,1));
 if(FOTOS&&lista.length){fs.mkdirSync(FOTOS,{recursive:true});const fs2=[];
  for(const [i,x] of lista.slice(0,24).entries()){const tm=+((x.de+x.ate)/2).toFixed(2);
   await p.evaluate(async t=>{window.seek(t);if(window.esperar)await window.esperar();},tm);
   await p.evaluate(([bx,rot])=>{const d=document.createElement('div');d.id='__polir';d.style.cssText=`position:fixed;left:${bx[0]-6}px;top:${bx[1]-6}px;width:${bx[2]-bx[0]+12}px;height:${bx[3]-bx[1]+12}px;border:6px solid #ff2a2a;z-index:99999;pointer-events:none`;
    const l=document.createElement('div');l.id='__polirL';l.textContent=rot;l.style.cssText='position:fixed;left:20px;bottom:20px;right:20px;z-index:99999;background:#ff2a2a;color:#fff;font:700 34px Arial;padding:14px 18px;border-radius:10px';document.body.append(d,l);},[x.box,`${tm}s · ${x.msg}`]);
   const f=path.join(FOTOS,`problema_${String(i+1).padStart(2,'0')}.jpg`);await p.screenshot({path:f,type:'jpeg',quality:80});fs2.push(f);
   await p.evaluate(()=>{['__polir','__polirL'].forEach(i=>document.getElementById(i)?.remove());});}
  try{execSync(`ffmpeg -loglevel error -y ${fs2.map(f=>'-i "'+f+'"').join(' ')} -filter_complex "${fs2.map((f,i)=>`[${i}]scale=270:-1[v${i}]`).join(';')};${fs2.map((f,i)=>`[v${i}]`).join('')}${fs2.length>1?'xstack=inputs='+fs2.length+':layout='+fs2.map((f,i)=>`${(i%6)*270}_${Math.floor(i/6)*480}`).join('|'):'null'}" "${path.join(FOTOS,'folha.jpg')}"`);console.log('Fotos dos problemas:',path.join(FOTOS,'folha.jpg'));}catch(e){console.log('Fotos salvas em',FOTOS);}}
 await b.close();process.exit(ne?1:0);
})().catch(e=>{console.error(e);process.exit(2);});
