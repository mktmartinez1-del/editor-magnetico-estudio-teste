# Como criar um motion do Studio

Cada motion é **um arquivo HTML** em `templates/mNN-<nome>.html`. O arquivo usa o motor compartilhado (`motor/`) e funciona:
- em **todos os temas**: `?tema=claro-laranja`, `areia-dourado`, `escuro-laranja`, `neon-azul`, `cinema-vermelho`, `monocromatico`, `aurora-roxo`;
- em **3 formatos**: `?formato=cheia` (1080×1920), `metade` (1080×960, fica em cima da pessoa) e `transparente` (sem fundo, por cima da pessoa).

Modelo pronto para copiar: `templates/m01-celular-3d.html`.

## Estrutura obrigatória
```html
<!doctype html><html><head><meta charset="utf-8"><title>MNN · Nome</title>
<link rel="stylesheet" href="../motor/motor3d.css"><style>/* CSS próprio, só com var(--…) do tema */</style></head><body>
<div id="stage"><div id="cena"> …camadas… <div id="world"><div class="obj" id="o"></div></div> </div></div>
<script src="../motor/temas3d.js"></script><script src="../motor/motor3d.js"></script>
<script>
const PADRAO={tema:'claro-laranja',dur:6, /* campos trocáveis com textos de exemplo em PT-BR */};
Studio.iniciar(PADRAO, C=>{ /* monta o HTML uma vez a partir de C */ }, (t,C)=>{ /* desenha o quadro t (determinístico) */ fundo(t,{dof:…}); }, 6);
</script></body></html>
```

## Regras
1. **Tudo determinístico:** a posição de cada coisa depende só de `t`. Nada de `Math.random`, `Date`, CSS animation ou transition. Use `K()` (quadros-chave com e5), `sp()` (mola), `eo/e5/e3`, `cl/lerp`.
2. **Cores só do tema:** `var(--ac)`, `--ac2`, `--acglow`, `--ink`, `--sub`, `--card`, `--cardline`, `--cardsh`, `--chip`, `--scr`, `--scrInk`, `--bez`, `--onac`. Nunca hex fixo, exceto para fotos e para o cenário escuro de um produto.
3. **Zona segura no formato cheia:** texto importante entre y 230 e 1500, x entre 70 e 1010. Nada acima de 200 nem abaixo de 1540.
4. **Formato metade:** o motor encolhe `#cena` (escala 0,66) e o título (y 235) fica em y 200 da metade; abaixo de y ~1380 do desenho cheio a cena é cortada pela linha da divisão (aparelhos cortados ali ficam naturais). Textos importantes entre y 235 e 1350. Se o motion ficar pequeno ou mal posicionado na metade, ajuste no `PADRAO` `escalaMetade` (padrão 0.66) e `metadeY` (padrão −271), e reduza o movimento vertical da câmera quando `C.formato==='metade'` (ver `m11`).
5. **Textos grandes** (`.kt`) ficam acima do desfoque de profundidade. Use `words()` para entrada palavra a palavra e `<span class="se ac">` para a palavra de destaque em serifa itálica.
6. **Duração:** 5 a 7 s. Primeiro elemento em até 0,3 s. Algo novo a cada 0,8–1,5 s. Nos últimos 0,4 s, deixe a cena estável ou saindo, para a volta à pessoa ficar limpa.
7. **Câmera viva:** sempre um movimento de câmera (dolly, órbita, recuo) com quadros-chave de ritmo rápido e molas firmes: nada lento ou flutuante.
8. **Conteúdo trocável:** todo texto, número, imagem e ícone vem de `C`. Ícones 3D: `icone('nome')` ou `url(../../assets/icons/dynamic-color/<nome>.png)`. Fotos de exemplo: `../assets/img/`.
9. **Nunca copie** arte, marcas, logos ou textos de referências de terceiros. Recrie só a linguagem de movimento.

## Conferir antes de entregar
```bash
node motor/quadros.js templates/mNN.html /tmp/mNN.jpg "" 0.3 1 2 3 4 5 6
node motor/quadros.js templates/mNN.html /tmp/mNN-b.jpg "tema=escuro-laranja&formato=metade" 1 3 5
```
Abra as imagens e corrija o que precisar: sobreposição, texto cortado, fora da zona segura, elemento vazio, contraste ruim no tema claro ou escuro, ou erro de JS (o script mostra "ERROS").

## Motion com 3D real (Three.js)
Para objetos 3D de verdade (metal que reflete, vidro, sombra, câmera que gira em volta), use a cena 3D do motor. Modelos: `m31-celular-real-3d.html` (celular com tela animada), `m32-grafico-vidro-3d.html` (barras de vidro com rótulos em HTML) e `m33-posts-orbita-3d.html` (anel de cartões com fotos).
```html
<script src="../motor/temas3d.js"></script><script src="../motor/motor3d.js"></script>
<script src="../motor/vendor/three-estudio.js"></script><script src="../motor/cena3d.js"></script>
```
- No `montar(C)`: `const G=window.G=Cena3D({fov:28, sombra:false})` cria o canvas dentro de `#world` (texto `.kt` continua por cima). `G.THREE` é o Three.js (0.187, MIT, empacotado offline em `motor/vendor/`, com `RoundedBoxGeometry` e `RoomEnvironment`).
- Peças prontas: `bloco(w,h,raio,prof,bisel)` (corpo de celular/cartão grosso), `placa(w,h,raio)` (tela/foto com UV 0..1), `barra(lado,raio)` (altura 1; escale em y), `sombraChao(G,w,h)`, `rr(ctx,…)` para desenhar no canvas 2D.
- Cores do tema: `G.cor('ac')`, `G.cor('ink')`, `G.css('card')`. Nunca hex fixo, exceto o metal/vidro do aparelho.
- Telas e fotos: `G.tela(w,h)` devolve um canvas 2D que vira textura (desenhe no quadro e chame `S.atualizar()`); `G.textura(url)` para foto direta. O render espera tudo carregar (`window.esperar`).
- No `quadro(t,C)`: posicione tudo só por `t`, câmera com `G.orbita([x,y,z],dist,azimute,elevação)`, rótulos em HTML com `G.projetar(new G.THREE.Vector3(...))`, e termine com `G.render()`.
- Material com cor da marca muito clara (lima): `toneMapped:false` para não desbotar.
- Os renderizadores (`render3d.js`, `quadros.js`, `storyboard.js`) já abrem o Chrome com WebGL e acesso aos arquivos locais. Render de ~6 s leva cerca de 1 a 2 min.


## Animações de texto (`motor/textanim.js`)
Inclua `<script src="../motor/textanim.js"></script>`; monte com `TXA.montar(el,L)` uma vez e desenhe com `TXA.quadro(el,L,t)` a cada quadro (L = {ini,fim,texto,ani,...}). `TXA.lista` dá as 20 chaves e `TXA.nomes` os nomes para a pessoa. Nova animação: acrescente `A.<chave>={m:L=>html, q:(el,L,u,o)=>{...}}` (u = segundos desde `ini`, o = 0→1 na saída), sempre determinística (nada de Math.random ou tempo real) e confira com `quadros.js` no meio da entrada, parada e saída.

## Cenas novas com GSAP (padrão para cenas sob medida)
Para uma cena criada na hora para a fala (ex.: stories do dia a dia, gráfico que explode, post com engajamento), escreva a animação com **GSAP** (`motor/vendor/gsap.min.js`, já vem no Estúdio; licença gratuita inclusive comercial, ver `vendor/gsap-LICENSE.txt`). É mais rápido de escrever e ajustar do que as contas à mão (`sp`, `e5`, `cl`).
- Uma timeline pausada e determinística: `gsap.defaults({ease:'expo.out',duration:.4}); const tl=gsap.timeline({paused:true});` e no render `window.seek=t=>tl.seek(t,false)` (nada de `requestAnimationFrame` nem tempo real).
- Posições da timeline = segundos da fala (tirados da transcrição): estrutura em `t-0.2`, fato em `t`, resultado depois.
- Siga a linguagem única de `../referencias/movimento.md` (seção 0): `expo.out` entra, `power3.in` sai, `power3.inOut` câmera, múltiplos de 0,4 s, um "uau" por vídeo.
- Modelos prontos no Estúdio (GSAP + motor, todos os temas e formatos): `m35` a `m39`. Neles a timeline é montada no `montar(C)` e o `quadro(t)` só chama `TL.seek(t,false)`, conta os números com `count()` e desenha o `fundo(t)`. O destaque em serifa (`.se`) vira a mesma fonte quando o CONTEUDO tem `fonte:'uma'`.
- Exemplo completo: `~/Constancy-Videos/projetos/teste-ab-B/studio/pagina.html` (troque o caminho do GSAP por `../motor/vendor/gsap.min.js` relativo à página).
- Skills de apoio, se instaladas: `gsap-core`, `gsap-timeline`, `talking-head-b-roll`, `motion-art-direction`.


## Ideias das Motion Graphics Skills (charlie947, MIT)

O instalador baixa o pacote do GitHub para `~/.claude/skills` (não vai dentro do Estúdio). O que o Estúdio usa dele:

- **Ficha da marca (brand-intake):** cada perfil salvo gera `~/Constancy-Videos/marcas/<id>/marca.md` (quem é, público, oferta com link, sensação, cores com o papel de cada uma, fonte, movimento, o que nunca fazer). O que a pessoa não informou fica "PERGUNTE": nunca adivinhe. Leia a ficha antes de criar um motion novo para a marca.
- **Exportação do Reels (reel-export):** a revisão final confere H.264, yuv420p, BT.709 em faixa limitada, áudio AAC e faststart, mantendo alta qualidade (acima de 8 Mb/s). Vídeo de celular costuma vir em HEVC e faixa cheia: o Estúdio sempre exporta um H.264 novo.
- **Número que importa (milestone-reveal), alternativa ao m36:** milhares de pontos que se juntam no número real e se espalham de novo. Regras que valem para m36 e m38: o número é o real da pessoa, com a fonte (print ou link); nunca arredondar, nunca "+", nunca meta no lugar de resultado; tudo calculado a partir do tempo (sem `Math.random()` solto), com semente fixa.
- **Gráfico animado (animated-chart), alternativa ao m38:** quatro estados (início, uma mudança só, segura com o valor principal marcado, volta); título, rótulos e eixo não se mexem, só o gráfico muda; dado de exemplo leva o selo "Dados ilustrativos" em todos os quadros.
- **Referência → motion próprio (reference-to-motion):** para transformar um reel de que você gosta num motion seu. Separe o que é MOVIMENTO (ritmo, troca de cena, como as palavras chegam, a ideia central) do que é VISUAL (cores, fontes). Do vídeo de referência, leve só o movimento; nunca logo, texto, cores ou personagens dele. Escreva em 5 linhas (ritmo, troca, tipo, cor e luz, a ideia) e só então crie o template `mNN` com as cores e a fonte da marca salva.
