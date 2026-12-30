// Editor Magnético Studio · 23 animações de texto (letreiros)
// Uso no r01 (ou em qualquer template): letras:[{ini,fim,texto:'*SORTE*',ani:'cacaniquel',y,tam,camada}]
// TXA.montar(el,L) monta o HTML uma vez; TXA.quadro(el,L,t) desenha o quadro t (determinístico).
// Regra da marca: texto sobre vídeo nunca preto: branco com borda preta, destaque (*x*) em lima.
// Campos extras: antes (digita: texto errado que vira o certo), img (imagem: foto dentro do texto), faces (cubo: 'A|B|C'), raio (circulo).
(function(){
const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),lerp=(a,b,k)=>a+(b-a)*k;
const e5=x=>x<.5?16*x**5:1-Math.pow(-2*x+2,5)/2,eo=x=>1-Math.pow(1-cl(x),3),eo5=x=>1-Math.pow(1-cl(x),5);
const sp=(t,w=22,z=.6)=>{if(t<=0)return 0;const wd=w*Math.sqrt(1-z*z);return 1-Math.exp(-z*w*t)*(Math.cos(wd*t)+z*w/wd*Math.sin(wd*t));};
const hs=(i,s=0)=>{const x=Math.sin(i*127.1+s*311.7)*43758.5453;return x-Math.floor(x);};
const esc=c=>c===' '?'&nbsp;':String(c).replace(/&/g,'&amp;').replace(/</g,'&lt;');
const partes=s=>String(s).split(/(\*[^*]+\*)/).filter(Boolean).map(p=>p.startsWith('*')?{tx:p.slice(1,-1),ac:1}:{tx:p,ac:0});
const letras=s=>partes(s).flatMap(p=>[...p.tx].map(c=>({c,ac:p.ac})));
const palavras=s=>{const out=[];partes(s).forEach(p=>p.tx.split(/(\s+)/).forEach(w=>{if(w.trim())out.push({w,ac:p.ac});}));return out;};
const spanC=(l,cls='c')=>`<span class="${cls}${l.ac?' ac':''}">${esc(l.c)}</span>`;
const plano=s=>partes(s).map(p=>p.tx).join('');
const ACC=window.TXA_COR||'#CEFA20',ACR=[1,3,5].map(i=>parseInt(ACC.slice(i,i+2),16)).join(',');  // cor de destaque da marca
const des=(s,k,o,px=16,sobe=.16)=>{const e=eo5(k);s.style.opacity=(cl(k*1.6)*(1-o)).toFixed(3);s.style.filter=(k<1||o>0)?`blur(${((1-e)*px+o*px*.8).toFixed(1)}px)`:'none';s.style.transform=`translateY(${((1-e)*sobe-o*.08).toFixed(3)}em)`;};

// CSS das animações (uma vez)
if(!document.getElementById('txa-css')){const st=document.createElement('style');st.id='txa-css';st.textContent=`
.txa{--bd:#000;color:#fff;-webkit-text-stroke:var(--sw,.06em) var(--bd);paint-order:stroke fill;text-shadow:0 .08em .25em rgba(0,0,0,.45)}
.txa .ac{color:${ACC}}
.txa span{display:inline-block;white-space:pre}
.txa .mk{overflow:hidden;vertical-align:bottom;padding:0 .04em .12em}
.txa .slot{overflow:hidden;height:1.1em;line-height:1.1em;vertical-align:bottom;padding:0 .02em}.txa .slot>span{display:block}.txa .slot>span>span{display:block;height:1.1em;line-height:1.1em}
.txa .cort{position:absolute;top:-.1em;bottom:-.1em;width:52%;background:${ACC};-webkit-text-stroke:0}
.txa .fat{position:absolute;left:0;right:0;top:0}
.txa-composto,.txa-desfoque{-webkit-text-stroke:0;text-shadow:0 .02em .08em rgba(0,0,0,.55),0 0 .45em rgba(0,0,0,.4)}
.txa-composto em,.txa-desfoque em{background:none!important;box-shadow:none!important;padding:0!important}
.txa .cmp{display:inline-block;text-align:left}.txa .cmp.cen{text-align:center}
.txa .ln{display:block;width:max-content}.txa .cen .ln{margin-left:auto;margin-right:auto}
.txa .ln.ap{font-size:.38em;font-weight:500;letter-spacing:-.02em;line-height:1.12;padding-left:.12em;text-shadow:0 0 .06em rgba(0,0,0,.7),0 .03em .22em rgba(0,0,0,.65),0 0 .9em rgba(0,0,0,.5)}
.txa .ln.ft .w+span{width:.2em}.txa .ln.ft{font-size:1em;font-weight:900;letter-spacing:-.055em;line-height:.94}
.txa .ser .ln.ft,.txa .ser .ln.ft span{font-family:SerifaForte,Georgia,serif!important}
.txa .ser .ln.ft{font-style:italic;font-weight:400;letter-spacing:-.03em;font-size:1.2em;line-height:.86}
.txa .ln.ft .ac{text-shadow:0 .03em .12em rgba(0,0,0,.45),0 0 .3em rgba(${ACR},.35)}
.txa.txa-gigante{-webkit-text-stroke:0;text-shadow:none;color:var(--tinta,#fff);text-align:left!important;box-sizing:border-box;padding-left:80px;font-weight:500}
.txa.txa-gigante.meio{text-align:center!important;padding-left:0}
.txa-gigante em{background:none!important;box-shadow:none!important;padding:0!important}
.txa .gg{display:inline-block;text-align:left}.txa .gg.cen{text-align:center}
.txa .gg .l{display:block;width:max-content;font-size:var(--ap,60px);font-weight:500;letter-spacing:-.045em;line-height:1.1}.txa .gg.cen .l{margin:0 auto}
.txa .gg .l.md{font-weight:750}
.txa .gg .l.gt{font-size:1em;font-weight:750;letter-spacing:-.065em;line-height:.92;color:${ACC};filter:drop-shadow(0 0 .12em rgba(${ACR},.28))}
.txa .gg.som .l{text-shadow:0 0 .08em rgba(0,0,0,.6),0 .03em .3em rgba(0,0,0,.6)}
.txa .kar{padding:.06em .22em;border-radius:.25em;margin:0 .06em}
.txa .car{display:inline-block;width:.08em;height:.9em;background:${ACC};vertical-align:-.08em;margin-left:.04em;-webkit-text-stroke:0}
.txa .selo{padding:.1em .3em;border:.09em solid ${ACC};border-radius:.18em;color:${ACC};-webkit-text-stroke:.03em #000}
.txa .ring{position:relative;display:inline-block}
.txa .ring span{position:absolute;left:50%;top:50%;font-size:.34em;transform-origin:0 0}
.txa .dot{position:absolute;left:50%;top:50%;border-radius:50%;background:${ACC};-webkit-text-stroke:0;box-shadow:0 0 .4em rgba(${ACR},.6)}
.txa .mq{display:block;overflow:visible;white-space:nowrap}
.txa .cubo{position:relative;display:inline-block;perspective:8em;height:1.05em}
.txa .cubo>span{position:relative;display:inline-block;transform-style:preserve-3d;height:1.05em}
.txa .cubo .fc{position:absolute;left:50%;top:0;transform-origin:50% 50% -.52em;backface-visibility:hidden;white-space:nowrap}
.txa .img{background-size:cover;background-position:center;-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;-webkit-text-stroke:.02em rgba(255,255,255,.9);text-shadow:none;filter:drop-shadow(0 .06em .18em rgba(0,0,0,.55))}
`;document.head.appendChild(st);}

const A={};
// 01 máscara subindo: cada palavra sobe de dentro de uma janela
A.mascara={m:L=>palavras(L.texto).map(p=>`<span class="mk"><span class="in${p.ac?' ac':''}">${esc(p.w)}</span></span>`).join('<span> </span>'),
  q:(el,L,u,o)=>el.querySelectorAll('.in').forEach((s,i)=>{const k=e5(cl((u-i*.09)/.45)),ko=e5(cl((o-i*.05)/.35));s.style.transform=`translateY(${((1-k)*110-ko*110).toFixed(1)}%)`;})};
// 02 pop por letra
A.pop={m:L=>letras(L.texto).map(l=>spanC(l)).join(''),
  q:(el,L,u,o)=>el.querySelectorAll('.c').forEach((s,i)=>{const k=sp(u-i*.045,24,.45);s.style.transform=`scale(${Math.max(0,k*(1-o)).toFixed(3)})`;s.style.opacity=cl(k*3);})};
// 03 caça-níquel: cada letra gira como rolo e para na certa
const ROLO='ABCDEFGHIJKLMNOPRSTUVXZ0123456789';
A.cacaniquel={m:L=>letras(L.texto).map((l,i)=>{if(l.c===' ')return'<span> </span>';let r='';for(let k=0;k<9;k++)r+=`<span>${ROLO[Math.floor(hs(i,k)*ROLO.length)]}</span>`;
    return `<span class="slot${l.ac?' ac':''}"><span class="rl">${r}<span>${esc(l.c)}</span></span></span>`;}).join(''),
  q:(el,L,u,o)=>el.querySelectorAll('.rl').forEach((s,i)=>{const k=eo5(cl((u-.0)/(.55+i*.07)));s.style.transform=`translateY(${(-k*9*1.1).toFixed(3)}em)`;s.parentNode.style.opacity=1-o;})};
// 04 neon acendendo: pisca e acende com brilho
A.neon={m:L=>letras(L.texto).map(l=>spanC(l)).join(''),
  q:(el,L,u,o)=>{el.querySelectorAll('.c').forEach((s,i)=>{const t0=i*.03,f=u<t0?0:u<t0+.5?(hs(i,Math.floor(u*24))>.45?1:.15):1,on=f*(1-o);
    s.style.opacity=on.toFixed(3);const g=s.classList.contains('ac')?ACR:'255,255,255';s.style.textShadow=`0 0 .08em rgba(${g},${.9*on}),0 0 .3em rgba(${g},${.7*on}),0 0 .7em rgba(${g},${.45*on})`;});}};
// 05 brilho passando: uma faixa de luz atravessa as letras
A.brilho={m:L=>`<span class="br">${partes(L.texto).map(p=>p.ac?`<span class="ac">${esc(p.tx)}</span>`:esc(p.tx)).join('')}</span>`,
  q:(el,L,u,o)=>{const s=el.querySelector('.br'),x=(-40+cl((u-.2)/.9)*180);s.style.backgroundImage=`linear-gradient(105deg,transparent ${x-14}%,rgba(255,255,255,.95) ${x}%,transparent ${x+14}%)`;
    s.style.webkitBackgroundClip='text';s.style.backgroundClip='text';const k=e5(cl(u/.35));s.style.opacity=k*(1-o);s.style.transform=`translateY(${((1-k)*.3).toFixed(3)}em)`;
    s.style.filter=`brightness(${(1+.5*Math.max(0,1-Math.abs(x-50)/40)).toFixed(3)})`;}};
// 06 contorno se desenhando, depois preenche
A.contorno={m:L=>{const t=esc(plano(L.texto)).replace(/&nbsp;/g,' ');return `<svg class="ctn" width="1080" height="1.3em" style="overflow:visible;height:1.3em"><text x="540" y="1em" text-anchor="middle" font-size="1em" font-weight="900" style="paint-order:normal;-webkit-text-stroke:0;letter-spacing:-.04em" stroke="${partes(L.texto).some(p=>p.ac)?ACC:'#fff'}" stroke-width="3" fill="#fff" stroke-dasharray="900" >${t}</text></svg>`;},
  q:(el,L,u,o)=>{const tx=el.querySelector('text');tx.setAttribute('stroke-dashoffset',(900*(1-eo(cl(u/.9)))).toFixed(1));tx.setAttribute('fill-opacity',(cl((u-.75)/.35)*(1-o)).toFixed(3));tx.setAttribute('stroke-opacity',(1-o).toFixed(3));
    tx.style.filter='drop-shadow(0 .06em .2em rgba(0,0,0,.6))';}};
// 07 cortina abrindo: duas faixas lima se afastam e revelam
A.cortina={m:L=>`<span style="position:relative"><span class="tx">${partes(L.texto).map(p=>p.ac?`<span class="ac">${esc(p.tx)}</span>`:esc(p.tx)).join('')}</span><span class="cort" style="left:-.15em"></span><span class="cort" style="right:-.15em"></span></span>`,
  q:(el,L,u,o)=>{const k=e5(cl((u-.15)/.5)),c=el.querySelectorAll('.cort'),a=cl(u/.15);c[0].style.transform=`translateX(${(-k*110).toFixed(1)}%) scaleY(${a.toFixed(3)})`;c[1].style.transform=`translateX(${(k*110).toFixed(1)}%) scaleY(${a.toFixed(3)})`;
    c.forEach(x=>x.style.opacity=1-k*.999);const t=el.querySelector('.tx');t.style.transform=`scale(${(.9+.1*e5(cl((u-.2)/.5))).toFixed(3)})`;t.style.opacity=(cl((u-.18)/.1)*(1-o)).toFixed(3);}};
// 08 fatiado: três fatias entram de lados opostos e se juntam
A.fatiado={m:L=>{const h=partes(L.texto).map(p=>p.ac?`<span class="ac">${esc(p.tx)}</span>`:esc(p.tx)).join('');return `<span style="position:relative"><span style="visibility:hidden">${h}</span>`+[0,1,2].map(i=>`<span class="fat" style="clip-path:inset(${i*33.3}% 0 ${(2-i)*33.3}% 0)">${h}</span>`).join('')+'</span>';},
  q:(el,L,u,o)=>el.querySelectorAll('.fat').forEach((s,i)=>{const k=e5(cl((u-i*.08)/.5)),d=(i%2?1:-1);s.style.transform=`translateX(${((1-k)*d*1.4+o*-d*1.4).toFixed(3)}em)`;s.style.opacity=(cl(u/.1)*(1-o)).toFixed(3);})};
// 09 letras se encaixando: vêm espalhadas e giradas para o lugar
A.encaixe={m:L=>letras(L.texto).map(l=>spanC(l)).join(''),
  q:(el,L,u,o)=>el.querySelectorAll('.c').forEach((s,i)=>{const k=sp(u-i*.03,14,.62),x=(hs(i,1)-.5)*3,y=(hs(i,2)-.5)*2.2,r=(hs(i,3)-.5)*120;
    s.style.transform=`translate(${((1-k)*x).toFixed(3)}em,${((1-k)*y-o*.6).toFixed(3)}em) rotate(${((1-k)*r).toFixed(1)}deg)`;s.style.opacity=(cl(u*5)*(1-o)).toFixed(3);})};
// 10 explosão de letras: nascem num ponto e explodem para o lugar; saem voando
A.explosao={m:L=>letras(L.texto).map(l=>spanC(l)).join(''),
  q:(el,L,u,o)=>{const ss=[...el.querySelectorAll('.c')],n=ss.length;ss.forEach((s,i)=>{const k=sp(u,16,.5),cx=((n-1)/2-i)*.55,ko=eo(o);
    const ox=(hs(i,4)-.5)*6*ko,oy=(-1.5-hs(i,5)*3)*ko;s.style.transform=`translate(${((1-k)*cx+ox).toFixed(3)}em,${oy.toFixed(3)}em) scale(${(Math.max(0,k)).toFixed(3)}) rotate(${((hs(i,6)-.5)*300*ko).toFixed(1)}deg)`;s.style.opacity=(1-ko).toFixed(3);});}};
// 11 digita e corrige: digita "antes", apaga o que muda e digita o certo
A.digita={m:L=>`<span class="dg"></span><span class="car"></span>`,
  q:(el,L,u,o)=>{const certo=letras(L.texto),antes=L.antes?letras(L.antes):null;let pref=0;if(antes)while(pref<antes.length&&pref<certo.length&&antes[pref].c===certo[pref].c)pref++;
    const v=.055;let vis;if(!antes)vis=certo.slice(0,Math.floor(u/v));else{const t1=antes.length*v,t2=t1+.35,t3=t2+(antes.length-pref)*.035;
      vis=u<t1?antes.slice(0,Math.floor(u/v)):u<t2?antes:u<t3?antes.slice(0,antes.length-Math.floor((u-t2)/.035)):certo.slice(0,pref+Math.floor((u-t3)/v));}
    el.querySelector('.dg').innerHTML=vis.map(l=>spanC(l)).join('');const c=el.querySelector('.car');c.style.opacity=(Math.floor(u*2.5)%2?0:1)*(1-o);el.querySelector('.dg').style.opacity=1-o;}};
// 12 legenda karaokê: palavras acendem uma a uma com fundo lima
A.karaoke={m:L=>palavras(L.texto).map(p=>`<span class="kar">${esc(p.w)}</span>`).join(''),
  q:(el,L,u,o)=>{const ws=[...el.querySelectorAll('.kar')],d=Math.max(.6,(L.fim-L.ini)*.85),n=ws.length,cur=Math.min(n-1,Math.floor(u/d*n));
    ws.forEach((s,i)=>{const on=i===cur,dita=i<=cur;s.style.background=on?ACC:'transparent';s.style.color=on?'#090B0A':'#fff';s.style.webkitTextStroke=on?'0':'';s.style.opacity=((dita?1:.45)*(1-o)).toFixed(3);
      s.style.transform=`scale(${on?(1+.08*sp(u-i*d/n,26,.5)).toFixed(3):1})`;});}};
// 13 foco que anda: tudo desfocado, o foco passa de palavra em palavra
A.foco={m:L=>palavras(L.texto).map(p=>`<span class="fw${p.ac?' ac':''}">${esc(p.w)}</span>`).join('<span> </span>'),
  q:(el,L,u,o)=>{const ws=[...el.querySelectorAll('.fw')],n=ws.length,d=Math.max(.6,(L.fim-L.ini)*.85),pos=cl(u/d)*(n-1);
    ws.forEach((s,i)=>{const dist=Math.abs(i-pos);s.style.filter=`blur(${(Math.min(1,dist)*10).toFixed(1)}px)`;s.style.opacity=((.55+.45*(1-Math.min(1,dist)))*cl(u/.2)*(1-o)).toFixed(3);});}};
// 14 efeito rastro: entra de lado deixando rastros
A.rastro={m:L=>{const h=partes(L.texto).map(p=>p.ac?`<span class="ac">${esc(p.tx)}</span>`:esc(p.tx)).join('');return `<span style="position:relative">`+[4,3,2,1].map(i=>`<span class="rs" data-i="${i}" style="position:absolute;left:0;top:0">${h}</span>`).join('')+`<span class="rs" data-i="0" style="position:relative">${h}</span></span>`;},
  q:(el,L,u,o)=>el.querySelectorAll('.rs').forEach(s=>{const i=+s.dataset.i,k=e5(cl((u-i*.05)/.5)),ko=e5(cl((o*.25-i*.012)/.25));
    s.style.transform=`translateX(${((1-k)*-6+ko*6).toFixed(3)}em)`;s.style.opacity=(i?(.32/i)*(1-k*.999)*(k>0?1:0)+(ko>0&&ko<1?.25/i:0):(k>0?1:0)*(1-o)).toFixed(3);})};
// 15 carimbo: cai do alto, bate e treme
A.carimbo={m:L=>`<span class="selo">${partes(L.texto).map(p=>esc(p.tx)).join('')}</span>`,
  q:(el,L,u,o)=>{const s=el.querySelector('.selo'),k=eo5(cl(u/.18)),tr=u>.18&&u<.45?Math.sin((u-.18)*80)*(1-(u-.18)/.27)*.04:0;
    s.style.transform=`translate(${tr.toFixed(3)}em,${(-tr).toFixed(3)}em) rotate(-6deg) scale(${(2.4-1.4*k).toFixed(3)})`;s.style.opacity=(cl(u/.08)*(1-o)).toFixed(3);}};
// 16 texto em círculo: letras ao redor de um ponto, girando
A.circulo={m:L=>{const t=plano(L.texto).toUpperCase()+' · ',ls=[...t];const R=L.raio||1.15;return `<span class="ring" style="width:${2*R}em;height:${2*R}em">`+(()=>{const w=c=>/[IÍ1.·:,!]/.test(c)?.45:c===' '?.5:/[MWÉ]/.test(c)?1.2:1,tot=ls.reduce((s,c)=>s+w(c),0);let acc=0;return ls.map(c=>{const ang=(acc+w(c)/2)/tot*360;acc+=w(c);return `<span data-a="${ang.toFixed(2)}" data-r="${R}">${esc(c)}</span>`;}).join('');})()+`<span class="dot" style="width:${R*.55}em;height:${R*.55}em;margin:${-R*.275}em 0 0 ${-R*.275}em"></span></span>`;},
  q:(el,L,u,o)=>{const k=sp(u,14,.7);el.querySelectorAll('.ring span[data-a]').forEach(s=>{const a=+s.dataset.a+u*40,R=+s.dataset.r/.34;s.style.transform=`rotate(${a}deg) translate(0,${-R}em) scale(${Math.max(0,k).toFixed(3)}) translateX(-50%)`;});
    el.querySelector('.ring').style.opacity=(1-o).toFixed(3);el.querySelector('.dot').style.transform=`scale(${Math.max(0,sp(u-.15,20,.5)).toFixed(3)})`;}};
// 17 letreiro correndo: duas faixas em sentidos opostos
A.letreiro={m:L=>{const t=(plano(L.texto).toUpperCase()+' · ').repeat(6);return `<span class="mq" style="font-size:.6em"><span class="m1">${esc(t)}</span></span><span class="mq" style="font-size:.6em"><span class="m2 ac">${esc(t)}</span></span>`;},
  q:(el,L,u,o)=>{const a=el.querySelector('.m1'),b=el.querySelector('.m2'),k=cl(u/.25)*(1-o);a.style.transform=`translateX(${(-u*2.2%30).toFixed(3)}em)`;b.style.transform=`translateX(${(-30+u*2.2%30).toFixed(3)}em)`;a.style.opacity=b.style.opacity=k;}};
// 18 cubo girando: palavras em faces de um cubo (faces:'A|B|C')
A.cubo={m:L=>{const f=(L.faces||plano(L.texto)).split('|');return `<span class="cubo"><span class="cb" style="width:${Math.max(...f.map(x=>x.length))*.6}em">`+f.map((x,i)=>`<span class="fc${i===f.length-1?' ac':''}" data-i="${i}">${esc(x)}</span>`).join('')+'</span></span>';},
  q:(el,L,u,o)=>{const fs=[...el.querySelectorAll('.fc')],n=fs.length,per=Math.max(.5,(L.fim-L.ini)/n);let ang=0;for(let i=1;i<n;i++)ang+=90*e5(cl((u-i*per+.25)/.4));
    fs.forEach((s,i)=>{const a=i*-90+ang;s.style.transform=`translateX(-50%) rotateX(${a.toFixed(2)}deg)`;s.style.opacity=cl((Math.cos(a*Math.PI/180)-.2)*3).toFixed(3);});el.querySelector('.cb').style.transform=`rotateX(${(sp(u,16,.6)*0).toFixed(1)}deg)`;el.querySelector('.cubo').style.opacity=(cl(u/.15)*(1-o)).toFixed(3);}};
// 19 imagem dentro do texto
A.imagem={m:L=>`<span class="img" style="background-image:url('${L.img||''}');font-weight:900">${esc(plano(L.texto))}</span>`,
  q:(el,L,u,o)=>{const s=el.querySelector('.img'),k=e5(cl(u/.45));s.style.backgroundSize=`${(160-40*cl(u/Math.max(1,L.fim-L.ini))).toFixed(1)}% auto`;s.style.opacity=(k*(1-o)).toFixed(3);s.style.transform=`scale(${(.85+.15*k).toFixed(3)})`;}};
// 21 desfoque: cada palavra surge borrada, entra em foco e some do mesmo jeito. tempos (opcional) = segundo de cada palavra
A.desfoque={m:L=>palavras(L.texto).map(p=>`<span class="w${p.ac?' ac':''}">${esc(p.w)}</span>`).join('<span> </span>'),
  q:(el,L,u,o)=>el.querySelectorAll('.w').forEach((s,i)=>des(s,cl((u-(L.tempos?Math.max(0,L.tempos[i]-L.ini):i*.08))/.36),o))};
// 22 composto: linhas coladas separadas por '|': apoio fino e pequeno + palavra forte (*entre asteriscos*) grande com brilho suave
//    campos: tempos (segundo de cada palavra), forte:'serifa' (só quando a pessoa deixou a letra com o Claude), alinha:'centro'|'esq'
A.composto={m:L=>`<span class="cmp${L.alinha==='centro'?' cen':''}${L.forte==='serifa'?' ser':''}">`+String(L.texto).split('|').map(x=>{const f=/\*/.test(x);return`<span class="ln ${f?'ft':'ap'}">`+palavras(x.trim()).map(p=>`<span class="w${p.ac?' ac':''}">${esc(p.w)}</span>`).join('<span> </span>')+'</span>';}).join('')+'</span>',
  q:(el,L,u,o)=>{const ls=[...el.querySelectorAll('.ln')];
    if(!el._cabe&&document.fonts.status==='loaded'){el._cabe=1;ls.forEach(l=>{l.style.fontSize='';const w=l.offsetWidth;if(w>930)l.style.fontSize=(parseFloat(getComputedStyle(l).fontSize)*930/w).toFixed(1)+'px';});} // nunca passa da área segura
    let i=0;ls.forEach(l=>{const ft=l.classList.contains('ft');l.querySelectorAll('.w').forEach(s=>{const k=cl((u-(L.tempos?Math.max(0,L.tempos[i]-L.ini):i*.1))/(ft?.42:.34));i++;des(s,k,o,ft?22:12,ft?.1:.3);if(ft)s.style.transform+=` scale(${(1.1-.1*eo5(k)).toFixed(4)})`;});});
    el.querySelector('.cmp').style.transform=`scale(${(1+.025*cl(u/Math.max(.5,L.fim-L.ini))).toFixed(4)})`;}};
// 23 gigante (padrão do Editor Magnético): apoio pequeno no segundo da fala + palavra gigante que sobe letra por letra, para ficar atrás da pessoa
//    linhas por '|': normal = apoio leve, _linha_ = apoio forte, *linha* = gigante. campos: tempos, apoio (px), alinha:'centro', sombra (sobre vídeo real)
A.gigante={m:L=>`<span class="gg${L.alinha==='centro'?' cen':''}${L.sombra?' som':''}" style="--ap:${L.apoio||60}px">`+String(L.texto).split('|').map(x=>{x=x.trim();const g=x[0]==='*',m=x[0]==='_',tx=x.replace(/^[*_]|[*_]$/g,'');
    return `<span class="l${g?' gt':m?' md':''}">`+tx.split(/\s+/).map(w=>g?`<span class="w">${[...w].map(c=>`<span class="c">${esc(c)}</span>`).join('')}</span>`:`<span class="w">${esc(w)}</span>`).join('<span> </span>')+'</span>';}).join('')+'</span>',
  q:(el,L,u,o)=>{const ls=[...el.querySelectorAll('.l')];
    if(!el._cabe&&document.fonts.status==='loaded'){el._cabe=1;ls.forEach(l=>{l.style.fontSize='';const w=l.offsetWidth,mx=L.larg||920;if(w>mx)l.style.fontSize=(parseFloat(getComputedStyle(l).fontSize)*mx/w).toFixed(1)+'px';});}
    let i=0;ls.forEach(l=>{const g=l.classList.contains('gt');l.querySelectorAll('.w').forEach(s=>{const a=u-(L.tempos?Math.max(0,L.tempos[i]-L.ini):i*.1);i++;
      if(!g){des(s,cl(a/.3),o,9,.22);return;}
      s.querySelectorAll('.c').forEach((c,j)=>{const b=a-j*.026,k=sp(b,17,.74),sai=Math.pow(cl(o*1.25-j*.03),2);c.style.opacity=(cl(b/.09)*(1-sai)).toFixed(3);
        c.style.transform=`translateY(${((1-k)*.62+sai*.3).toFixed(3)}em) rotate(${((1-Math.min(1,k))*7).toFixed(2)}deg)`;const bl=Math.max((1-cl(b/.2))*14,sai*16);c.style.filter=bl>.2?`blur(${bl.toFixed(1)}px)`:'none';});});});
    el.querySelector('.gg').style.transform=`scale(${(1+.02*cl(u/Math.max(.5,L.fim-L.ini))).toFixed(4)})`;}};
// 20 atravessar a tela: vem do fundo, para, e passa pela câmera
A.atravessa={m:L=>`<span class="tv">${partes(L.texto).map(p=>p.ac?`<span class="ac">${esc(p.tx)}</span>`:esc(p.tx)).join('')}</span>`,
  q:(el,L,u,o)=>{const s=el.querySelector('.tv'),k=eo5(cl(u/.45)),ko=Math.pow(cl(o*.25/.3),2.2);const sc=lerp(.08,1,k)*(1+ko*9);
    s.style.transform=`scale(${sc.toFixed(3)})`;s.style.opacity=(cl(u/.12)*(1-cl((ko-.35)/.4))).toFixed(3);s.style.filter=`blur(${((1-k)*6+ko*14).toFixed(1)}px)`;}};

const NOMES={mascara:'Máscara subindo',pop:'Pop por letra',cacaniquel:'Caça-níquel',neon:'Neon acendendo',brilho:'Brilho passando',contorno:'Contorno se desenhando',
  cortina:'Cortina abrindo',fatiado:'Fatiado',encaixe:'Letras se encaixando',explosao:'Explosão de letras',digita:'Digita e corrige',karaoke:'Legenda karaokê',
  foco:'Foco que anda',rastro:'Efeito rastro',carimbo:'Carimbo',circulo:'Texto em círculo',letreiro:'Letreiro correndo',cubo:'Cubo girando',imagem:'Imagem dentro do texto',desfoque:'Entra e sai em desfoque',composto:'Letreiro composto',gigante:'Palavra gigante atrás',atravessa:'Atravessar a tela'};
function montar(el,L){const a=A[L.ani];if(!a)return false;el.classList.add('txa','txa-'+L.ani);el.innerHTML=a.m(L);if(L.alinha==='centro')el.classList.add('meio');return true;}
// o: saída de 0 a 1 (0,35 s depois do fim; o atravessa usa a saída mais longa)
function quadro(el,L,t){const a=A[L.ani];if(!a)return;const u=t-L.ini,dur=L.ani==='atravessa'||L.ani==='explosao'?.5:.3;a.q(el,L,Math.max(0,u),cl((t-L.fim)/dur));}
window.TXA={montar,quadro,nomes:NOMES,lista:Object.keys(NOMES)};
})();
