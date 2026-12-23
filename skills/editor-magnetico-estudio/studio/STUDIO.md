# Editor Magnético Studio (versão premium)

O Studio é o Editor Magnético com motions 3D de nível premium: câmera que se move, celulares e notebooks 3D, profundidade, luz e tipografia cinética. Use quando a pessoa tiver o Studio, ou pedir "Studio", "premium" ou "nível Studio".

## Peças
- `templates/mNN-*.html`: os 28 motions do banco (lista completa e gatilhos em `indice.json`).
- `motor/`:
  - `motor3d.js` e `motor3d.css`: o motor.
  - `temas3d.js`: os 7 temas.
  - `render3d.js`: renderiza um motion.
  - `quadros.js`: tira quadros para conferir.
  - `polir.js`: revisão automática (texto fora da tela, cortado, zona segura, quebras ruins) antes da prévia.
  - `compor.py`: preenche, renderiza e encaixa os motions no vídeo da pessoa.
  - `preencher.py`: preenche um template com o conteúdo (para conferir um motion avulso).
  - `rosto_apple.swift`: acha o rosto para enquadrar o modo dividido (Mac).
  - `banco.py`: renderiza todas as prévias e a galeria.
- `COMO-CRIAR-MOTION.md`: regras para criar um motion novo.

## Três modos de usar um motion
| Modo | O que aparece | Quando |
|---|---|---|
| `dividido` | motion em cima, a pessoa embaixo (rosto enquadrado) | ela explica algo que precisa ser mostrado: app, passos, número |
| `cheia` | só o motion; depois volta para a pessoa | virada, revelação, resultado, abertura, fechamento |
| `transparente` | motion por cima da pessoa, sem fundo | reforço curto: palavra, número, selo |

## Instalação
O instalador do Constancy Editor já instala o motor 3D (`npm install` dentro de `studio/`). Se `render3d.js` reclamar de `playwright-core`, rode `npm install` nesta pasta.

## Receita de edição
1. **Com vídeo da pessoa:**
   - Transcreva com o `preparar.py` de sempre e leia a fala inteira.
   - Para cada momento-chave, escolha um motion em `indice.json` pelos `gatilhos` e pelo que ela está falando.
   - Ritmo premium: um motion a cada 4–8 s de fala.
   - Alterne os modos (dividido → cheia → dividido…). Nunca repita o mesmo motion seguido.
   - A pessoa volta à tela por no mínimo 2 s entre os motions.
2. **Só a copy:**
   - 100% motion: encadeie motions `cheia` seguindo a copy, com a narração do Andre (ou a voz que a pessoa escolher).
   - Para uma peça única e longa (VSL), crie uma página própria no motor, como nos VSLs de referência em `~/Constancy-Videos/projetos/2026-12-05_vsl-*/`.
3. **Preencher e compor (um comando só):**
   - Escreva `blocos.json` na pasta do projeto. Para cada momento, coloque um bloco com `inicio` (segundo da fala), `template` (ex.: `m15`), `modo` (`dividido`, `cheia` ou `transparente`) e `conteudo` (os campos do motion, que estão em `indice.json`, mais `dur`):
     ```json
     {"video": "pessoa.mp4", "saida": "final.mp4", "tema": "claro-laranja",
      "blocos": [
        {"inicio": 3.0, "template": "m08", "modo": "cheia",
         "conteudo": {"linha1": "Sem o comando certo", "linha2": "não adianta ter IA", "destaque": "IA", "dur": 3.6}},
        {"inicio": 11.8, "template": "m15", "modo": "dividido",
         "conteudo": {"frase": "Edita esse vídeo pra mim", "resultado_titulo": "...", "img": "quadro.jpg", "dur": 5}}
      ]}
     ```
   - **Storyboard primeiro:** `python3 motor/storyboard.py blocos.json` gera `storyboard/index.html` com 2 quadros parados de cada bloco já encaixados na pessoa e a fala do trecho (segundos, sem renderizar). Abra para a pessoa, espere a mensagem dela (aprovado / REFAZER: … / OUTRA IDEIA), ajuste e repita até tudo aprovado.
   - Rode `python3 motor/compor.py blocos.json`. Ele preenche cada template, renderiza em `motions/` (3 de cada vez, e só renderiza de novo o que mudou) e encaixa no vídeo com fade curto, mantendo o áudio da pessoa.
   - **Rosto no dividido:** automático. No Mac, o compositor acha o rosto em cada bloco (Vision da Apple) e enquadra a pessoa na metade de baixo. Em plano aberto (rosto pequeno) ele aproxima sozinho, até 2x. Se errar, ou se não for Mac, use `"rosto_y": 0.5` no bloco (0 = topo, 1 = base) e, se quiser, `"zoom": 1.4`. Evite dividido em trecho em que a pessoa anda de longe para perto: ali use `cheia`.
   - **Entrada e saída:** o dividido entra e sai com corte seco (o motion já anima a própria entrada e saída); `cheia` e `transparente` usam fade curto.
   - **Transparente sem cobrir o rosto:** use `"posicao": "topo"` no bloco. O motion encolhe (`"escala"`, padrão 0.62) e sobe para cima da cabeça (`"centro_y"`, padrão 520), com um véu em degradê da cor do tema para o texto ler bem (`"veu": false` desliga). Confira nos quadros se o texto não encosta na cabeça.
   - **Textos:** curtos, da própria fala, de 2 a 6 palavras por linha. Os números são os que a pessoa disse; nunca invente.
   - **Imagens:** um quadro do próprio vídeo funciona muito bem (ex.: o resultado do `m15`). Tire com `ffmpeg -ss <segundo> -i pessoa.mp4 -frames:v 1 quadro.jpg` e coloque o nome do arquivo (caminho relativo à pasta do `blocos.json`).
   - **Duração:** `dur` faz o motion acabar antes da próxima fala importante. Entre os motions, a pessoa volta por no mínimo 2 s.
   - Para conferir um motion preenchido sem compor: `python3 motor/preencher.py m15 conteudo.json teste.html` e depois `node motor/quadros.js teste.html folha.jpg "tema=…&formato=metade" 1 2 3 4`.
4. **Tema:** um tema por vídeo. Os claros (`claro-laranja`, `areia-dourado`) combinam com vídeo gravado de dia. Os escuros dão o look cinematográfico.
5. **Um motion avulso:** `node motor/render3d.js <motion>.html <saida>.mp4 30 "tema=<tema>&formato=<cheia|dividido|transparente>"`. O formato `transparente` gera um `.mov`.
6. **Polir e conferir:** antes de renderizar, rode `node motor/polir.js <pagina.html> "tema=…&formato=…" --fotos polir` em cada motion preenchido ou cena sob medida (texto saindo da tela, cortado, escuro sobre o fundo, zona segura, palavra sozinha, encavalado; regras em `../referencias/movimento.md`). Corrija todo ERRO. Depois olhe 10 a 14 quadros do vídeo final (dentro e fora dos motions): rosto inteiro no dividido, ritmo e imagem certa na palavra certa.
7. **Legendas e mixagem:** continuam pelo pipeline normal do Editor Magnético. Nos trechos `cheia`, a legenda pode sair, porque o motion já tem texto.

## Padrão de qualidade
Leia `DIRECAO-DE-ARTE.md` (os 12 mecanismos: easing, motion blur, pullback, parallax, match cut, track matte, wipe, glitch, mask reveal, split text, grain, glow e som) e aplique em todo motion.

- Sempre câmera em movimento, molas firmes, nada lento.
- Profundidade de campo nos closes, luz colorida do tema.
- Texto grande e curto, palavra de destaque em serifa itálica colorida.
- Zonas seguras do Reels sempre respeitadas.
- Sem música, a não ser que a pessoa mande uma ou peça trilha gerada. Efeitos sonoros discretos nas trocas.

## Efeitos na pessoa (efeitos.json)
46 efeitos aplicados no vídeo da própria pessoa (fx01–fx46), cada um com chave curta (ex.: `vertigo`, `tela-verde`, `parede-palavras`). Para trocar na edição, mude só o `efeito` do bloco. Status por efeito: pronto, adaptar (base mN existe) ou construir. Recorte da pessoa: `~/MOTION/ferramentas/RobustVideoMatting`. Lista legível: `banco-de-dados-motion/efeitos-pessoa.md`.
