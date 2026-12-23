// Editor Magnético Studio · motor 3D
// Cada template é uma página 1080×1920 com window.seek(t) determinístico (renderizado por render3d.js).
// Conteúdo: window.CONTEUDO (definido antes deste script, ou em conteudo.js ao lado do template) sobrescreve o padrão do template.
// Tema: ?tema=<nome> na URL, ou CONTEUDO.tema. Lista em temas3d.js.
(function(){
const $=id=>document.getElementById(id);
const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)), lerp=(a,b,k)=>a+(b-a)*k;
const e5=x=>x<.5?16*x**5:1-Math.pow(-2*x+2,5)/2, e3=x=>x<.5?4*x**3:1-Math.pow(-2*x+2,3)/2;
const eo=x=>1-Math.pow(1-cl(x),3), eo5=x=>1-Math.pow(1-cl(x),5), ei=x=>cl(x)**3;
// mola fechada: w = rigidez, z = amortecimento
const sp=(t,w=22,z=.6)=>{if(t<=0)return 0;const wd=w*Math.sqrt(1-z*z);return 1-Math.exp(-z*w*t)*(Math.cos(wd*t)+z*w/wd*Math.sin(wd*t));};
// caminho por quadros-chave: K([[t,[valores...]],[t2,[...],ease?]])(t)
const K=keys=>t=>{if(t<=keys[0][0])return keys[0][1];for(let i=0;i<keys.length-1;i++){const[a,va]=keys[i],[b,vb,ez]=keys[i+1];if(t<b){const k=(ez||e5)(cl((t-a)/(b-a)));return va.map((v,j)=>lerp(v,vb[j],k));}}return keys[keys.length-1][1];};
const show=(el,o)=>{el.style.opacity=o;el.style.visibility=o<0.003?'hidden':'visible';};
// [x,y,z,rx,ry,rz,escala]
const TR=v=>`translate3d(${v[0].toFixed(2)}px,${v[1].toFixed(2)}px,${v[2].toFixed(2)}px) rotateX(${v[3].toFixed(3)}deg) rotateY(${v[4].toFixed(3)}deg) rotateZ(${v[5].toFixed(3)}deg) scale(${(v[6]??1).toFixed(4)})`;
const rise=(el,t,t0,dy=36,t1=null,bl=10)=>{const k=sp(t-t0,24,.72),out=t1==null?0:cl((t-t1)/.18);el.style.transform=`translateY(${((1-k)*dy-out*24).toFixed(2)}px)`;el.style.opacity=cl((t-t0)/.12)*(1-out);const b=(1-cl((t-t0)/.2))*bl+out*bl;el.style.filter=b>.05?`blur(${b.toFixed(2)}px)`:'none';el.style.visibility=(t<t0||(t1!=null&&t>t1+.2))?'hidden':'visible';};
const pop=(el,t,t0,base='')=>{const k=sp(t-t0,22,.55);el.style.transform=`${base} scale(${Math.max(0,k).toFixed(4)})`;el.style.opacity=cl(k*1.6);el.style.visibility=t<t0?'hidden':'visible';};
// palavras que sobem uma a uma: lista [[html,t0],...], tout = saída
// tempo da fala: C.fala = [[palavra, segundo em relação ao início do motion], ...] (o compor.py/escolher_motions.py preenchem
// pela transcrição). Cada palavra do título entra no instante em que é dita, nunca antes; sem C.fala, vale o tempo do template.
const normW=w=>String(w).replace(/<[^>]*>/g,'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]/g,'');
const naFala=list=>{const F=(window.C&&window.C.fala)||null;if(!F||!F.length||list._sync)return list;let j=0,ult=-1;
  const out=list.map(([w,t0])=>{if(w==='<br>')return[w,t0];const ks=String(w).replace(/<[^>]*>/g,' ').split(/\s+/).map(normW).filter(Boolean);
    for(let i=j;i<F.length&&ks.length;i++){if(normW(F[i][0])===ks[0]){j=i+1;ult=Math.max(ult,F[i][1]);return[w,F[i][1]];}}
    return[w,ult>=0?Math.max(t0,ult+.05):Math.max(t0,F[0][1])];});out._sync=1;return out;};
const words=(el,list,t,tout,gap=14)=>{list=naFala(list);let h='';for(const[w,t0]of list){if(w==='<br>'){h+='<br>';continue;}const k=sp(t-t0,20,.72),o=cl((t-t0)/.16)*(1-cl((t-tout)/.22));const b=(1-cl((t-t0)/.22))*14+cl((t-tout)/.22)*14;
  h+=`<span style="opacity:${o.toFixed(3)};transform:translateY(${((1-k)*44-cl((t-tout)/.3)*30).toFixed(1)}px);filter:blur(${b.toFixed(1)}px);margin:0 ${gap/2}px">${w}</span>`;}
  el.innerHTML=h;el.style.visibility=(!list.length||t<list[0][1]-.05||t>tout+.3)?'hidden':'visible';};
// distribui palavras de uma frase entre t0 e t1
const spread=(frase,t0,t1)=>{const ws=frase.split(' ');return ws.map((w,i)=>[w,t0+(t1-t0)*i/Math.max(1,ws.length)]);};
const typedC=(str,t,t0,t1)=>str.slice(0,Math.round(cl((t-t0)/(t1-t0))*str.length));
const caret=(t,ativo)=>`<span class="car" style="opacity:${(ativo||Math.floor(t*2.4)%2===0)?1:0}"></span>`;
const count=(t,t0,t1,a,b,casas=0)=>{const v=lerp(a,b,eo5(cl((t-t0)/(t1-t0))));return v.toLocaleString('pt-BR',{minimumFractionDigits:casas,maximumFractionDigits:casas});};
const tapFx=(tap,ring,t,t0)=>{const d=t-t0;tap.style.opacity=d>0&&d<.35?(1-d/.35)*.85:0;tap.style.transform=`scale(${(.6+.6*eo(d/.35)).toFixed(3)})`;
  ring.style.opacity=d>0&&d<.55?1-d/.55:0;ring.style.transform=`scale(${(1+2.4*eo(d/.55)).toFixed(3)})`;};
const specSweep=(el,t,vel=22,forca=.5)=>{const sx=((t*vel)%260)-80;el.style.background=`linear-gradient(115deg,transparent ${sx}%,rgba(255,255,255,${forca}) ${sx+8}%,transparent ${sx+16}%)`;};

// ---------- conteúdo e tema ----------
const q=new URLSearchParams(location.search);
function conteudo(padrao){const c=Object.assign({},padrao,window.CONTEUDO||{});if(q.get('tema'))c.tema=q.get('tema');
  // marca salva: preenche @, nome, cargo, logo e marca nos campos que o motion tem e que o conteúdo não trouxe
  const M=c.perfil,dado=window.CONTEUDO||{};if(M){const poe=(k,v)=>{if(v&&k in padrao&&!(k in dado))c[k]=v;};
    poe('usuario',M.arroba);poe('funcao',M.cargo);
    poe('nome',('funcao' in padrao)?M.nome:[M.nome_marca,M.cargo].filter(Boolean).join(' · '));
    if(typeof padrao.marca==='string')poe('marca',(M.nome_marca||'').toUpperCase());
    if(M.logo&&'foto' in padrao&&!('funcao' in padrao))poe('foto',M.logo);}
  return c;}
function tema(nome){const T=window.TEMAS3D[nome]||window.TEMAS3D['claro-laranja'];const st=$('stage');
  for(const[k,v]of Object.entries(T))if(typeof v==='string')st.style.setProperty('--'+k,v);st.classList.toggle('claro',!!T.claro);st.style.fontFamily=T.fonte||'';
  marca(st);return T;}
// ---------- marca da pessoa (perfil salvo): cores e fonte por cima do tema ----------
// C.perfil = perfil de marca salvo {cores:{bg,ac,ink,sub,onac,ac2}, fonte:{arquivo:'file:///…/Fonte.ttf', uma:true}, arroba, nome, cargo, logo} (o preencher.py poe aqui)
// "uma fonte só": nenhuma letra serifada/itálica; tudo (HTML e telas 3D desenhadas em canvas) com a fonte da marca ou a Inter
const hexA=(h,a)=>{const m=String(h).match(/^#?([0-9a-f]{6})$/i);if(!m)return h;const n=parseInt(m[1],16);return `rgba(${n>>16&255},${n>>8&255},${n&255},${a})`;};
function marca(st){const M=C.perfil||{},K=M.cores||{};
  for(const k of['bg','bg2','ink','sub','ac','ac2','onac','card','chip'])if(K[k])st.style.setProperty('--'+k,K[k]);
  if(K.ac){st.style.setProperty('--acglow',hexA(K.ac,.45));st.style.setProperty('--glowA',K.ac);if(!K.ac2)st.style.setProperty('--ac2',K.ac);}
  if(K.bg&&!K.bg2)st.style.setProperty('--bg2',K.bg);
  const F=M.fonte||{},arq=F.arquivo||'';if(F.uma!==false&&(arq||M.fonte))C.fonte=C.fonte||'uma';
  const uma=C.fonte==='uma';if(!uma&&!arq)return;
  const src=arq?`url("${arq}")`:'url(../../assets/fonts/Inter.ttf)';
  // os nomes que os templates usam (S = serifada itálica, Instrument Serif, M = Manrope, Inter) passam a apontar para a fonte única
  const nomes=arq?['Marca','Inter','M','S','Instrument Serif']:['S','Instrument Serif'];
  const css=nomes.map(n=>`@font-face{font-family:"${n}";src:${src};font-weight:100 900;font-style:normal}@font-face{font-family:"${n}";src:${src};font-weight:100 900;font-style:italic}`).join('');
  let el=document.getElementById('fonte-marca');if(!el){el=document.createElement('style');el.id='fonte-marca';document.head.appendChild(el);}el.textContent=css;
  if(arq)st.style.fontFamily='Marca,Inter,sans-serif';}
// fonte para telas desenhadas em canvas (celular, TV, posts): respeita a marca e a "uma fonte só"
window.FAM=()=>(C.perfil&&C.perfil.fonte&&C.perfil.fonte.arquivo)?'Marca,Inter,sans-serif':'Inter,M,sans-serif';
window.FDEST=px=>C.fonte==='uma'?`800 ${Math.round(px*.82)}px ${window.FAM()}`:`italic ${px}px S,serif`;

// ---------- cenário padrão: fundo, luzes, profundidade, vinheta, legenda ----------
function cenario(){const st=$('stage');
  st.insertAdjacentHTML('afterbegin','<div id="bg2"></div><div id="dots"></div><div class="glow" id="glowA" style="width:900px;height:900px;background:var(--glowA)"></div><div class="glow" id="glowB" style="width:720px;height:720px;background:var(--glowB)"></div>');
  st.insertAdjacentHTML('beforeend','<div id="dofT"></div><div id="dofB"></div><div id="vig"></div><div id="cap"></div><div id="flash"></div>');}
const GA0=K([[0,[-120,160]],[3,[-220,320]],[7,[260,560]],[12,[-80,380]],[18,[220,480]],[26,[60,260]],[40,[-100,300]]]);
const GB0=K([[0,[620,1250]],[4,[580,1180]],[9,[-80,1280]],[15,[480,1080]],[22,[380,1180]],[30,[620,1200]],[40,[300,1100]]]);
function fundo(t,o={}){if(C.formato==='transparente')return;const T=window.TEMAS3D[C.tema]||{},op=(o.glow??1)*(T.glowOp??.6);
  const a=(o.ga||GA0)(t),b=(o.gb||GB0)(t),inA=cl(t/.6);
  $('glowA').style.transform=`translate(${a[0]}px,${a[1]}px)`;$('glowA').style.opacity=(op*inA).toFixed(3);
  $('glowB').style.transform=`translate(${b[0]}px,${b[1]}px)`;$('glowB').style.opacity=(op*.8*inA).toFixed(3);
  $('dots').style.transform=`translate(${(-t*6)%44}px,${(-t*10)%44}px)`;
  const d=o.dof??0;$('dofT').style.opacity=d;$('dofB').style.opacity=d;}
// legenda curta: lista [[t0,t1,html],...]
function legenda(t,lista,top=1450){if(C.formato!=='cheia'){$('cap').innerHTML='';return;}let h='';for(const[a,b,s]of lista||[]){if(t>=a-.02&&t<b){const k=sp(t-a,24,.7),o=cl((t-a)/.1)*(1-cl((t-b+.12)/.12));
  h=`<span style="opacity:${o.toFixed(3)};transform:translateY(${((1-k)*26).toFixed(1)}px) scale(${(0.94+0.06*cl(k)).toFixed(3)})">${s}</span>`;}}
  $('cap').innerHTML=h;$('cap').style.top=top+'px';}
function flash(t,t0,forca=.35,dur=.24){$('flash').style.opacity=(t>t0&&t<t0+dur?forca*(1-(t-t0)/dur):0).toFixed(3);}

// ---------- dispositivos ----------
const celular=(id,telas,hora='9:41')=>`<div class="ph" id="${id}"><div class="bez"></div><div class="scr"><div class="isl"></div><div class="sb" id="${id}H">${hora}</div><div class="sbr"></div>${telas}<div class="spec" id="${id}S"></div></div></div>`;
const notebook=(id,tela)=>`<div class="lap" id="${id}"><div class="base"></div><div class="lid" id="${id}L"><div class="lidb"></div><div class="lscr">${tela}<div class="spec" id="${id}S"></div></div></div></div>`;
const icone=(nome,estilo='')=>`<div class="icon" style="background-image:url(../../assets/icons/dynamic-color/${nome}.png);${estilo}"></div>`;

// ---------- registro ----------
let C={};
// formato: 'cheia' (1080×1920), 'metade' (1080×960, motion em cima da pessoa) ou 'transparente' (sem fundo, .mov com alfa)
// metade: título do motion abaixo de y 200 (faixa do nome do perfil no Reels) e fim do conteúdo dentro dos 960 px
function formato(f){const st=$('stage'),cena=$('cena');st.classList.add('f-'+f);
  if(f==='metade'){st.style.height='960px';cena.style.transformOrigin='540px 930px';cena.style.transform=`translateY(${Math.max(C.metadeY??-300,-300)}px) scale(${C.escalaMetade||.6})`;/* nunca acima de -300: título abaixo dos 200 px do topo (zona segura do Reels) */}
  if(f==='transparente'){document.documentElement.classList.add('alpha');}}
function iniciar(padrao,montar,quadro,dur){C=conteudo(padrao);C.formato=q.get('formato')||C.formato||'cheia';if(C.formato==='dividido')C.formato='metade';window.C=C;tema(C.tema);$('stage').classList.toggle('umafonte',C.fonte==='uma');cenario();montar(C);formato(C.formato);
  const D=C.dur||dur;window.DURATION=D;window.seek=t=>quadro(Math.min(t,D),C);
  // HyperFrames: expoe a mesma animação como timeline pausada, se o GSAP estiver na página
  if(window.gsap){const tl=gsap.timeline({paused:true});const o={t:0};tl.to(o,{t:D,duration:D,ease:'none',onUpdate:()=>window.seek(o.t)});window.__timelines=window.__timelines||{};window.__timelines.main=tl;}
  document.fonts.ready.then(()=>window.seek(0));
  if(!q.has('render')&&!navigator.webdriver){const s=$('stage');const fit=()=>{const k=Math.min(innerWidth/1080,innerHeight/1920);s.style.transform=`scale(${k})`;s.style.transformOrigin='0 0';};fit();addEventListener('resize',fit);
    const t0=performance.now();const loop=()=>{window.seek(((performance.now()-t0)/1000)%D);requestAnimationFrame(loop);};requestAnimationFrame(loop);}}

Object.assign(window,{$,cl,lerp,e5,e3,eo,eo5,ei,sp,K,show,TR,rise,pop,words,spread,typedC,caret,count,tapFx,specSweep,fundo,legenda,flash,celular,notebook,icone,Studio:{iniciar,tema}});
})();
