// Editor Magnético Studio · cena 3D real (Three.js)
// Carregue depois do motor3d.js:  <script src="../motor/vendor/three-estudio.js"></script><script src="../motor/cena3d.js"></script>
// Uso dentro do montar(C):  const G=Cena3D({fov:28});  ...  e no quadro(t,C):  G.render();
// Tudo determinístico: posicione câmera e objetos só a partir de t, depois chame G.render().
// Cores sempre do tema: G.cor('ac'), G.cor('bg'), G.cor('ink')...
// Texturas (fotos e telas) entram com G.textura(url) e G.tela(w,h): o render espera elas carregarem (window.esperar).
(function(){
const T3=window.THREE;
// Inter da marca disponível para o canvas e para o HTML
if(!document.getElementById('fonte-inter')){const s=document.createElement('style');s.id='fonte-inter';
  s.textContent="@font-face{font-family:Inter;src:url(../../assets/fonts/Inter.ttf);font-weight:100 900}";document.head.appendChild(s);}

function Cena3D(o={}){
  const st=document.getElementById('stage'),alvo=document.getElementById(o.dentro||'world')||document.getElementById('cena');
  const W=1080,H=1920;
  const cv=document.createElement('canvas');cv.id=o.id||'gl';cv.width=W;cv.height=H;
  Object.assign(cv.style,{position:'absolute',left:0,top:0,width:W+'px',height:H+'px',zIndex:o.z??5});
  alvo.appendChild(cv);
  const r=new T3.WebGLRenderer({canvas:cv,antialias:true,alpha:true,preserveDrawingBuffer:true,powerPreference:'high-performance'});
  r.setPixelRatio(1);r.setSize(W,H,false);r.setClearColor(0x000000,0);
  r.outputColorSpace=T3.SRGBColorSpace;r.toneMapping=T3.ACESFilmicToneMapping;r.toneMappingExposure=o.exposicao??1.05;
  if(o.sombra){r.shadowMap.enabled=true;r.shadowMap.type=T3.PCFSoftShadowMap;}
  const scene=new T3.Scene();
  const pm=new T3.PMREMGenerator(r);scene.environment=pm.fromScene(new T3.RoomEnvironment(),.04).texture;
  scene.environmentIntensity=o.ambiente??.9;
  const cam=new T3.PerspectiveCamera(o.fov??28,W/H,.1,400);cam.position.set(0,0,30);
  const pend=[];
  const css=n=>getComputedStyle(st).getPropertyValue('--'+n).trim();
  const cor=(n,fallback='#ffffff')=>{const v=css(n)||fallback;const m=v.match(/rgba?\(([^)]+)\)/);
    if(m){const p=m[1].split(',').map(Number);return new T3.Color(p[0]/255,p[1]/255,p[2]/255);}
    try{return new T3.Color(v);}catch(e){return new T3.Color(fallback);}};
  const textura=url=>{const tx=new T3.Texture();tx.colorSpace=T3.SRGBColorSpace;tx.anisotropy=8;
    pend.push(new Promise(ok=>{const im=new Image();im.onload=()=>{tx.image=im;tx.needsUpdate=true;ok();};im.onerror=()=>{console.warn('sem imagem',url);ok();};im.src=url;}));return tx;};
  // tela desenhada em canvas 2D (interface do app, post, cartão): desenhe em t e chame atualizar()
  const tela=(w,h)=>{const c=document.createElement('canvas');c.width=w;c.height=h;const ctx=c.getContext('2d');
    const tx=new T3.CanvasTexture(c);tx.colorSpace=T3.SRGBColorSpace;tx.anisotropy=8;return{c,ctx,tx,w,h,atualizar(){tx.needsUpdate=true;}};};
  // carrega as fontes antes de desenhar telas
  pend.push(Promise.all(['800 60px Inter','600 40px Inter','400 40px Inter','italic 60px S','800 60px Marca','800 60px S'].map(f=>document.fonts.load(f).catch(()=>{}))));
  const pronto=Promise.all(pend.slice());
  // guarda o último t pedido; quando as texturas terminam de carregar, redesenha esse quadro
  if(!window.__seek3d){window.__seek3d=1;let fn=window.seek,ult=0;
    Object.defineProperty(window,'seek',{configurable:true,get:()=>fn&&(t=>{ult=t;return fn(t);}),set:f=>{fn=f;}});
    window.__ultT=()=>ult;}
  let carregou=false;const antes=window.esperar;
  window.esperar=async()=>{const n=pend.length;await Promise.all(pend);if(!carregou||pend.length!==n){carregou=true;window.seek(window.__ultT());}if(antes)await antes();};
  // projeta um ponto 3D para pixels da tela (para rótulos em HTML que acompanham o 3D)
  const projetar=v=>{cam.updateMatrixWorld(true);const p=v.clone().project(cam);return[(p.x+1)/2*W,(1-p.y)/2*H,p.z];};
  // câmera orbital: alvo [x,y,z], distância, ângulo horizontal e vertical em graus
  const orbita=(alvo,dist,az,el,rol=0)=>{const a=az*Math.PI/180,e=el*Math.PI/180;
    cam.position.set(alvo[0]+dist*Math.cos(e)*Math.sin(a),alvo[1]+dist*Math.sin(e),alvo[2]+dist*Math.cos(e)*Math.cos(a));
    cam.up.set(Math.sin(rol*Math.PI/180),Math.cos(rol*Math.PI/180),0);cam.lookAt(alvo[0],alvo[1],alvo[2]);cam.updateMatrixWorld(true);};
  const render=()=>{if(C.formato==='transparente')r.setClearColor(0x000000,0);r.render(scene,cam);};
  return{THREE:T3,r,scene,cam,cor,css,textura,tela,pronto,projetar,orbita,render,canvas:cv};
}

// retângulo arredondado como Shape
function rrShape(w,h,rad){const s=new T3.Shape(),x=-w/2,y=-h/2;rad=Math.min(rad,w/2,h/2);
  s.moveTo(x+rad,y);s.lineTo(x+w-rad,y);s.quadraticCurveTo(x+w,y,x+w,y+rad);s.lineTo(x+w,y+h-rad);s.quadraticCurveTo(x+w,y+h,x+w-rad,y+h);
  s.lineTo(x+rad,y+h);s.quadraticCurveTo(x,y+h,x,y+h-rad);s.lineTo(x,y+rad);s.quadraticCurveTo(x,y,x+rad,y);return s;}
// placa plana arredondada com UV 0..1 (telas, fotos)
function placa(w,h,rad,seg=8){const g=new T3.ShapeGeometry(rrShape(w,h,rad),seg);const uv=g.attributes.uv,p=g.attributes.position;
  for(let i=0;i<uv.count;i++)uv.setXY(i,p.getX(i)/w+.5,p.getY(i)/h+.5);return g;}
// bloco arredondado com espessura e borda chanfrada (corpo de celular, cartão grosso). Grupo 0 = frente/trás, 1 = laterais
function bloco(w,h,rad,prof,bisel=.08,seg=6){const g=new T3.ExtrudeGeometry(rrShape(w-2*bisel,h-2*bisel,Math.max(.01,rad-bisel)),
  {depth:prof,bevelEnabled:bisel>0,bevelThickness:bisel,bevelSize:bisel,bevelSegments:seg,curveSegments:24});
  g.translate(0,0,-prof/2);const uv=g.attributes.uv,p=g.attributes.position;for(let i=0;i<uv.count;i++)uv.setXY(i,p.getX(i)/w+.5,p.getY(i)/h+.5);return g;}
// barra vertical arredondada de altura 1 (escale em y sem deformar os cantos)
function barra(lado,rad){const g=new T3.ExtrudeGeometry(rrShape(lado,lado,rad),{depth:1,bevelEnabled:false,curveSegments:16});g.rotateX(-Math.PI/2);return g;}
// sombra macia no chão (textura radial), sem custo de shadow map
function sombraChao(G,w,h,forca=.55){const c=document.createElement('canvas');c.width=c.height=256;const x=c.getContext('2d');
  const gr=x.createRadialGradient(128,128,0,128,128,128);gr.addColorStop(0,`rgba(0,0,0,${forca})`);gr.addColorStop(1,'rgba(0,0,0,0)');x.fillStyle=gr;x.fillRect(0,0,256,256);
  const m=new T3.Mesh(new T3.PlaneGeometry(w,h),new T3.MeshBasicMaterial({map:new T3.CanvasTexture(c),transparent:true,depthWrite:false}));m.rotation.x=-Math.PI/2;return m;}
// desenho 2D arredondado
function rr(ctx,x,y,w,h,r){ctx.beginPath();ctx.moveTo(x+r,y);ctx.arcTo(x+w,y,x+w,y+h,r);ctx.arcTo(x+w,y+h,x,y+h,r);ctx.arcTo(x,y+h,x,y,r);ctx.arcTo(x,y,x+w,y,r);ctx.closePath();}
const css2=c=>'#'+c.getHexString();
Object.assign(window,{Cena3D,rrShape,placa,bloco,barra,sombraChao,rr,css2});
})();
