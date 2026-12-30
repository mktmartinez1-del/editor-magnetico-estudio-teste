"""Gera index.html da galeria do Editor Magnético Pro a partir de studio/indice.json e das amostras em motions/ e reels/.
uso: python3 gerar.py"""
import json, pathlib, html
G = pathlib.Path(__file__).parent
ST = G.parent
IDX = json.loads((ST / 'indice.json').read_text())
e = html.escape
REELS = [('react-dividida', 'React · tela dividida', 'O vídeo de outra pessoa em cima, você reagindo embaixo.'),
         ('react-janela', 'React · janela', 'Você na tela inteira e o vídeo de referência numa janela.'),
         ('comparativo', 'Comparativo', 'Duas opções lado a lado, com o vencedor no final.'),
         ('dor-solucao', 'Dor e solução', 'A dor em vermelho, a virada e a solução em verde.'),
         ('numeros-vidro', 'Números em vidro', 'Cartões de vidro com números que sobem enquanto você fala.'),
         ('tela-verde', 'Tela verde', 'Você recortado na frente de um print, site ou notícia.'),
         ('letreiro-realtor', 'Letreiro atrás da cabeça', 'Palavras grandes passando atrás de você.'),
         ('livre-motion', 'Motion livre', 'Motion 3D entrando e saindo da sua fala.'),
         ('corte-seco', 'Corte seco com legenda', 'Sem pausas, legenda forte e zoom nos pontos altos.')]
mot = ''
n = 0
for m in IDX['motions']:
    f = G / 'motions' / (m['arquivo'].replace('.html', '') + '.mp4')
    if not f.exists(): continue
    n += 1
    gat = ' · '.join(m.get('gatilhos', [])[:2])
    mot += f'<figure><video src="motions/{f.name}" muted loop playsinline preload="none"></video><figcaption><b>{n}. {e(m["nome"])}</b><span>Peça: "{e(gat)}"</span></figcaption></figure>'
ree = ''.join(f'<figure><video src="reels/{k}.mp4" muted loop playsinline preload="none"></video><figcaption><b>{i}. {e(t)}</b><span>{e(d)}</span></figcaption></figure>' for i, (k, t, d) in enumerate(REELS, 1))
page = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Editor Magnético Pro</title><style>
@font-face{{font-family:Inter;src:url(../../assets/fonts/Inter.ttf);font-weight:100 900}}
*{{box-sizing:border-box}}body{{margin:0;background:#090B0A;color:#E7E9EC;font:15px/1.5 Inter,system-ui,sans-serif}}
header{{position:sticky;top:0;z-index:5;background:rgba(9,11,10,.92);backdrop-filter:blur(10px);border-bottom:1px solid #1d2321;padding:16px 28px;display:flex;align-items:center;gap:28px;flex-wrap:wrap}}
header img{{height:40px}}nav{{display:flex;gap:6px;flex-wrap:wrap}}
nav button{{background:#121614;color:#A4AAB2;border:1px solid #23292A;border-radius:99px;padding:8px 16px;font:600 14px Inter;cursor:pointer}}
nav button.on{{background:#CEFA20;color:#090B0A;border-color:#CEFA20}}
main{{max-width:1240px;margin:0 auto;padding:28px}}section{{display:none}}section.on{{display:block}}
h1{{font-size:40px;letter-spacing:-.04em;line-height:1.05;margin:8px 0 8px}}h1 b{{color:#CEFA20}}
.sub{{color:#A4AAB2;max-width:720px;margin:0 0 24px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:18px}}
figure{{margin:0;background:#121614;border:1px solid #23292A;border-radius:16px;overflow:hidden}}
video{{display:block;width:100%;aspect-ratio:9/16;background:#050605;object-fit:cover}}
figcaption{{padding:10px 12px 12px}}figcaption b{{display:block;font-size:14px}}figcaption span{{color:#8b9199;font-size:12.5px}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px}}
.card{{background:#121614;border:1px solid #23292A;border-radius:18px;padding:22px;cursor:pointer}}.card:hover{{border-color:#CEFA20}}
.card .n{{width:34px;height:34px;border-radius:50%;background:#CEFA20;color:#090B0A;font-weight:800;display:grid;place-items:center;margin-bottom:12px}}
.card b{{font-size:18px}}.card p{{color:#A4AAB2;margin:6px 0 0}}
ol.passos{{color:#C9CDD2;max-width:720px}}ol.passos li{{margin:8px 0}}code{{color:#CEFA20}}
   .extras{{margin-top:22px;background:#121614;border:1px solid #23292A;border-radius:16px;padding:16px 20px;color:#C9CDD2;max-width:980px}}.extras b{{color:#CEFA20}}
.dica{{border:1px solid #CEFA20;border-radius:14px;padding:14px 18px;max-width:720px;margin-top:20px}}
</style></head><body>
<header><img src="../assets/marca/horizontal-principal.svg" alt="Editor Magnético Pro"><nav>
<button data-t="inicio" class="on">Começar</button><button data-t="motion">Motion 3D</button><button data-t="reels">Formatos de Reels</button><button data-t="cortes">Cortes</button><button data-t="classico">Estilos clássicos</button></nav></header>
<main>
<section id="inicio" class="on"><h1>O que vamos <b>criar hoje?</b></h1><p class="sub">Responda no Claude com o número. Se você já mandou o vídeo ou a copy, eu sigo daqui.</p>
<div class="cards">
<div class="card" data-t="motion"><div class="n">1</div><b>Motion 3D</b><p>{n} motions com celular e notebook 3D, gráfico em vidro, notificações e câmera em movimento. Dentro do seu vídeo ou só com a copy.</p></div>
<div class="card" data-t="reels"><div class="n">2</div><b>Formatos de Reels</b><p>React, comparativo, dor e solução, números em vidro, tela verde e letreiro atrás da cabeça.</p></div>
<div class="card" data-t="cortes"><div class="n">3</div><b>Cortes de vídeo longo</b><p>Cole o link do YouTube ou do Drive. Eu acho os melhores cortes, você escolhe e eu edito em pé.</p></div>
<div class="card" data-t="classico"><div class="n">4</div><b>Estilos clássicos</b><p>Os 17 estilos e os 8 formatos da Copy Magnética, os mesmos do Editor Magnético.</p></div>
</div>
<div class="extras"><b>E em todo vídeo:</b> tira sozinho as tomadas ruins (frase repetida, começo errado, "é…"), mostra um <b>storyboard</b> para você aprovar antes de renderizar e busca <b>imagens de apoio grátis</b> (Pexels e Pixabay) para ilustrar o que você fala.</div></section>
<section id="motion"><h1>Motion <b>3D</b></h1><p class="sub">Escolha pelo número ou só descreva o que quer ("celular 3D mostrando o app"). Cada um funciona em 3 modos: dividido (motion em cima, você embaixo), tela cheia, ou transparente por cima de você.</p><div class="grid">{mot}</div></section>
<section id="reels"><h1>Formatos <b>de Reels</b></h1><p class="sub">Mande o seu vídeo gravado e diga o formato. No react, mande também o link do vídeo que você vai comentar.</p><div class="grid">{ree}</div></section>
<section id="cortes"><h1>Cortes de <b>vídeo longo</b></h1><p class="sub">Podcast, live, aula ou entrevista viram vários Reels.</p>
<ol class="passos"><li>Cole no Claude o link do YouTube ou do Google Drive (ou arraste o arquivo).</li><li>Eu assisto tudo e trago os melhores trechos, cada um com o motivo de funcionar sozinho.</li><li>Você escolhe os que quer.</li><li>Eu deixo em pé (9:16), enquadrado em quem está falando, e posso enfeitar com legenda e motion.</li></ol>
<div class="dica">Vídeo de 1 hora leva uns 20 a 40 minutos para analisar. Os cortes ficam em <code>~/Constancy-Videos/cortes</code>.</div></section>
<section id="classico"><h1>Estilos <b>clássicos</b></h1><p class="sub">Os 17 estilos e os 8 formatos da Copy Magnética abrem na galeria completa.</p><p><a href="../../galeria/index.html" style="color:#CEFA20;font-weight:700">Abrir a galeria dos 17 estilos →</a></p></section>
</main><script>
const io=new IntersectionObserver(es=>es.forEach(x=>{{const v=x.target;if(x.isIntersecting){{v.preload='auto';v.play().catch(()=>{{}})}}else v.pause()}}),{{threshold:.2}});
document.querySelectorAll('video').forEach(v=>io.observe(v));
const ir=t=>{{document.querySelectorAll('section').forEach(s=>s.classList.toggle('on',s.id===t));document.querySelectorAll('nav button').forEach(b=>b.classList.toggle('on',b.dataset.t===t));scrollTo(0,0);location.hash=t}};
document.querySelectorAll('[data-t]').forEach(b=>b.onclick=()=>ir(b.dataset.t));
if(location.hash)ir(location.hash.slice(1));addEventListener('hashchange',()=>ir(location.hash.slice(1)));
</script></body></html>"""
(G / 'index.html').write_text(page)
print('ok', n, 'motions')
