// Editor Magnético Pro · recursos de corte: impulso e clarão (r01 e r02). Determinístico: só depende de t.
//   impulsos: [{t, forca?}]          o plano entra ampliado e borrado e assenta em ~0,45 s (forca .12 = 12% de zoom)
//   claroes:  [{t, forca?, lado?}]   luz quente que sobe em 3 quadros, varre a tela e some em ~0,35 s (lado 'esq' | 'dir')
(function(){
const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),eo5=x=>1-Math.pow(1-cl(x),5);
let el=null;
function impulso(t,L){let s=1,b=0;for(const I of L||[]){const u=t-I.t;if(u<-1e-6||u>=.5)continue;const f=I.forca??.12;s*=1+f*(1-eo5(u/.48));b=Math.max(b,(f/.12)*13*Math.pow(1-cl(u/.24),2));}return{s,b};}
// aplica num elemento que não tenha transform próprio
function aplicar(x,t,L){const{s,b}=impulso(t,L);x.style.transform=s>1.0002?`scale(${s.toFixed(4)})`:'none';x.style.filter=b>.15?`blur(${b.toFixed(1)}px)`:'none';}
function clarao(t,L,pai){if(!el){el=document.createElement('div');el.id='clarao';Object.assign(el.style,{position:'absolute',inset:'0',zIndex:70,pointerEvents:'none',mixBlendMode:'screen',visibility:'hidden'});pai.appendChild(el);}
  let k=0,C=null;for(const c of L||[]){const u=t-c.t,v=u<-.1||u>.38?0:u<0?Math.pow(1+u/.1,1.6):Math.pow(1-u/.38,2.2);if(v>k){k=v;C=c;}}
  if(!C||k<.004){el.style.visibility='hidden';return;}
  const f=C.forca??.85,u=cl((t-C.t+.1)/.48),x=C.lado==='esq'?100-u*110:-5+u*110,r=60+90*k;
  el.style.visibility='visible';el.style.opacity=(k*f).toFixed(3);
  el.style.background=`radial-gradient(${r.toFixed(0)}% ${(r*.8).toFixed(0)}% at ${x.toFixed(1)}% 38%,#fff 0%,#FFEBD0 34%,rgba(255,196,128,.55) 62%,rgba(255,170,90,.12) 88%,transparent 100%),rgba(255,236,214,${(.55*k*k).toFixed(3)})`;}
// travessia (padrão do Editor Magnético): a câmera entra na cena seguinte. A que sai cresce e passa pela lente; a que chega cresce de dentro dela.
//   devolve {s,o,b,r} para o elemento que está na tela de ini a fim. lado 'dentro' (mergulha) alterna com 'fora' (a nova cena assenta por trás)
const E5=x=>x<.5?16*x**5:1-Math.pow(-2*x+2,5)/2,VA=.24,VD=.30;
function chega(t,T,janela){const k=E5(cl((t-T+VA)/(VA+VD)));return janela?{s:.6+.4*k,o:cl((k-.1)/.42),b:10*(1-k),r:1-k}:{s:.84+.16*k,o:cl((k-.15)/.5),b:12*(1-k),r:0};}
function sai(t,T){const k=E5(cl((t-T+VA)/(VA+VD)));return{s:1+1.25*k,o:1-cl((k-.2)/.42),b:16*k,r:0};}
function viagem(x,t,ini,fim,op={}){const vis=(ini==null||t>=ini-VA)&&(fim==null||t<fim+VD);x.style.visibility=vis?'visible':'hidden';if(!vis){x.style.opacity=0;return false;}
  let v={s:1,o:1,b:0,r:0};if(ini!=null&&t<ini+VD)v=chega(t,ini,op.janela);if(fim!=null&&t>fim-VA){const w=sai(t,fim);v={s:v.s*w.s,o:v.o*w.o,b:Math.max(v.b,w.b),r:v.r};}
  x.style.transform=Math.abs(v.s-1)>.0003?`scale(${v.s.toFixed(4)})`:'none';x.style.opacity=v.o.toFixed(3);x.style.filter=v.b>.2?`blur(${v.b.toFixed(1)}px)`:'none';if(op.janela)x.style.webkitMaskImage=v.r>.004?`radial-gradient(ellipse ${(40+90*(1-v.r)).toFixed(1)}% ${(34+90*(1-v.r)).toFixed(1)}% at 50% 45%,#000 45%,transparent 100%)`:'none';return true;}
// objetos em camadas: [{ini,fim,icone|img|cartao:{titulo,icone},x,y,tam,rot,de:'esq|dir|baixo|cima',prof,camada:'frente|atras'}] entram com mola, flutuam e andam com a câmera
const mola=(t,w=15,z=.66)=>{if(t<=0)return 0;const d=w*Math.sqrt(1-z*z);return 1-Math.exp(-z*w*t)*(Math.cos(d*t)+z*w/d*Math.sin(d*t));};
const ICO='../../assets/icons/dynamic-color/',E=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;');
function montarProps(L,frente,atras){(L||[]).forEach((P,i)=>{const d=document.createElement('div');d.className='prop';d.id='P'+i;const w=P.tam||230;
    Object.assign(d.style,{position:'absolute',left:(P.x-w/2)+'px',top:(P.y-w/2)+'px',width:w+'px',visibility:'hidden'});
    d.innerHTML=P.cartao?`<div style="padding:${w*.1}px;border-radius:${w*.15}px;background:linear-gradient(165deg,color-mix(in srgb,var(--pcard) 84%,var(--tinta)),var(--pcard));border:2px solid var(--plinha);box-shadow:0 30px 70px rgba(0,0,0,.45);color:var(--tinta);font-weight:750;font-size:${w*.135}px;letter-spacing:-.04em;line-height:1.05"><img src="${ICO}${P.cartao.icone||'star'}.png" style="display:block;width:${w*.42}px;margin:0 0 ${w*.07}px"/>${E(P.cartao.titulo||'')}</div>`
      :`<img src="${P.img||ICO+P.icone+'.png'}" style="display:block;width:100%;filter:drop-shadow(0 26px 34px rgba(0,0,0,.5))"/>`;(P.camada==='atras'?atras:frente).appendChild(d);});}
function quadroProps(L,t,z=1){(L||[]).forEach((P,i)=>{const d=document.getElementById('P'+i);if(!d)return;const u=t-P.ini,on=u>=0&&t<P.fim+.35;d.style.visibility=on?'visible':'hidden';if(!on)return;
    const k=mola(u),o=Math.pow(cl((t-P.fim)/.32),2),de=P.de||(P.x<540?'esq':'dir'),dx=de==='esq'?-520:de==='dir'?520:0,dy=de==='baixo'?620:de==='cima'?-520:0,pf=(P.prof??1.6)*(z-1);
    const x=dx*(1-k)+(P.x-540)*(pf+o*.9),y=dy*(1-k)+(P.y-960)*(pf+o*.5)+Math.sin(t*1.5+i*1.9)*9,b=Math.max(12*(1-cl(u/.24)),14*o);
    d.style.transform=`translate(${x.toFixed(1)}px,${y.toFixed(1)}px) rotate(${((P.rot||0)+(1-k)*(dx<0?-34:34)+Math.sin(t*1.1+i)*2.2).toFixed(2)}deg) scale(${(1+o*.5).toFixed(3)})`;d.style.opacity=(cl(u/.08)*(1-o)).toFixed(3);d.style.filter=b>.3?`blur(${b.toFixed(1)}px)`:'none';});}
// selo de etapa: [{ini,fim,n,titulo}] número no círculo + nome da etapa, no topo, enquanto a etapa durar
function montarSelos(L,pai){pai.insertAdjacentHTML('beforeend',(L||[]).map((S,i)=>`<div class="seloN" id="S${i}" style="position:absolute;left:80px;top:${S.y||236}px;display:flex;align-items:center;gap:26px;visibility:hidden;color:var(--tinta);font-weight:750;font-size:92px;letter-spacing:-.055em;line-height:1;white-space:nowrap"><i style="flex:none;width:100px;height:100px;border-radius:50%;background:var(--pac);color:var(--ponac);display:flex;align-items:center;justify-content:center;font-style:normal;font-size:58px;letter-spacing:0">${E(S.n)}</i><b style="font-weight:inherit;display:block">${E(S.titulo||'')}</b></div>`).join(''));}
function quadroSelos(L,t){(L||[]).forEach((S,i)=>{const d=document.getElementById('S'+i),u=t-S.ini,on=u>=0&&t<S.fim+.25;d.style.visibility=on?'visible':'hidden';if(!on)return;const o=cl((t-S.fim)/.22),k=mola(u,20,.6),k2=mola(u-.16,20,.72);
    d.style.opacity=(1-o).toFixed(3);d.style.filter=o>0?`blur(${(o*12).toFixed(1)}px)`:'none';d.children[0].style.transform=`scale(${Math.max(0,k).toFixed(3)})`;const b=d.children[1];b.style.opacity=cl((u-.16)/.1).toFixed(3);b.style.transform=`translateY(${((1-k2)*56).toFixed(1)}px)`;});}
// fundo de palco (a pessoa recortada na frente): cor da marca, pontos discretos e uma luz atrás dela
function palco(x,K){x.style.background=`radial-gradient(60% 34% at 50% 52%,color-mix(in srgb,${K.ac} 13%,${K.bg}),${K.bg} 100%)`;x.innerHTML=`<div style="position:absolute;inset:0;background-image:radial-gradient(color-mix(in srgb,${K.ink} 11%,transparent) 1.6px,transparent 2.2px);background-size:44px 44px"></div>`;}
function cores(x,K){for(const[k,v]of Object.entries({tinta:K.ink,pac:K.ac,ponac:K.onac,pcard:K.card,plinha:`color-mix(in srgb,${K.ink} 14%,transparent)`}))x.style.setProperty('--'+k,v);}
window.TELA={impulso,aplicar,clarao,viagem,montarProps,quadroProps,montarSelos,quadroSelos,palco,cores};
})();
