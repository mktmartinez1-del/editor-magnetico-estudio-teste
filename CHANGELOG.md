# Novidades

## 1.5.0 (30 de dezembro de 2026)
- **Nome novo: Editor Magnético Pro** (antes, Editor Magnético Estúdio), com o logo atualizado. A pasta, a skill e o comando antigo continuam funcionando.
- **Tela nova, Editor Magnético Pro:** uma página só, sem rolagem. Envie o vídeo ou cole um link (YouTube ou Google Drive), escolha entre Só motion, Edição dinâmica, Podcast e Tela dividida, e clique em Editar. A mesma página mostra o andamento e depois o vídeo com capa, legenda e revisão. Cores, marca e referência saíram da tela: o Claude pergunta no chat quando precisa.
- Embaixo de cada estilo, um celular mostra um exemplo em vídeo (5 s, sem som), com um personagem 3D no lugar da pessoa. Página dos exemplos: `studio/templates/a04-exemplos-estilo.html`.
- Estilo novo **Edição dinâmica** (`estilos.py … dinamica`): o padrão em ritmo rápido, com corte de zoom a cada batida e B-roll no roteiro.
- (Antes da tela nova) `/editor-magnetico` abre o painel sozinho. Uma tela só: arraste o vídeo, escolha um de 3 estilos (Só motion, Podcast com motion, Tela dividida) ou cole o link / arraste um vídeo de referência, e clique em Editar meu vídeo. O painel antigo, completo, fica em `/completo`.
- Copiar o estilo de uma referência (Pinterest, Instagram, TikTok, YouTube ou arquivo): o Editor Magnético Pro mede ritmo de cortes, movimento, legenda e enquadramento, mostra o cartão "Estilo entendido" para aprovar, edita com os motions do Editor Magnético Pro e no fim dá uma nota de quão perto ficou. Da referência só o jeito de editar; cores, imagens, música e textos nunca.
- O modo referência usa também o **Copy Effect** (mede ritmo, planos e volume, e compara com o resultado) e o **Claude Eyes** (o Claude assiste à referência quadro a quadro), baixados do GitHub pelo instalador. Sem eles, vale a medida própria do Editor Magnético Pro.
- **Banco de estilos interno** (`studio/estilos/`): receitas de edição que o Claude consulta para entender uma referência ou escolher o estilo. Começa com 13: 10 de referências e os 3 estilos do Editor Magnético Pro. Só o jeito de editar, sem vídeo, imagem ou link de ninguém. `banco.py lacunas` lista o que ainda falta no motor, por número de receitas que pedem.
- Quatro recursos novos de edição, usados quando o estilo pede: **letreiro composto** (linha fina + palavra forte, cada palavra no segundo da fala, sem cobrir o rosto), **texto que entra e sai em desfoque**, **corte com impulso** (o plano entra ampliado e assenta) e **clarão entre planos** (no máximo 3 por vídeo). No `estilos.py`: `receita`, `textoAni`, `legAni`, `corte`, `clarao`.
- No estilo Podcast e no Só motion, legenda e letreiros agora saem na cor e na fonte da marca (antes, sempre lima); destaque muito escuro é clareado só no texto, para dar leitura.
- **Padrão do Editor Magnético** (`studio/estilos/000-padrao.json` e `.md`): a base que os 3 estilos e o modo referência herdam. Pessoa recortada em camadas, palavra gigante atrás dela, mapa quando a fala cita um lugar (motion novo `m40`), objetos com profundidade, número da etapa no topo, câmera que atravessa de uma cena para a outra, a fala como letreiro e som automático em cada entrada. `motor/padrao.py` planeja as cenas pela fala e confere o ritmo. `"padrao": false` desliga.
- Passo "Suas cores": usar a marca salva, escolher as cores (paletas prontas ou 3 cores) ou deixar o Editor Magnético Pro escolher uma paleta premium.
- Só os motions mais fortes entram sozinhos (3D real, celulares, interfaces, números); os outros continuam guardados e entram quando você pede.
- Cartões com texto não saem mais cortados na borda da tela.
- O instalador não oferece mais a Lemo-Opuscar (licença de uso não comercial).
- Instalador do Mac: usa o Python 3.10 a 3.13 (com o 3.15 do Homebrew, os cortes automáticos não instalavam), e a verificação testa os cortes de verdade.
- Novo `motor/estilos.py` (os 3 estilos num comando), `motor/referencia.py`, `painel/abrir.py`, `painel/esperar_aprovacao.py`; o r01 agora renderiza em pedaços.
- Higgsfield opcional: com ele conectado, o Editor Magnético Pro oferece B-roll gerado sob medida, sempre mostrando o custo em créditos e perguntando antes.

## 1.4.1-teste (27 de dezembro de 2026)

- A marca de exemplo do pacote (`exemplo`) funciona sem precisar copiar a pasta.
- **Compatível com o FFmpeg 9** (e com o 8). A opção `-vsync`, que o FFmpeg 9 removeu, virou `-fps_mode`.
- O instalador e a verificação agora exigem FFmpeg 8 ou mais novo, com H.264 (libx264), para a exportação principal continuar em alta qualidade para o Instagram. Se o FFmpeg for mais velho, o instalador atualiza.
- O exemplo genérico de tela dividida agora acha a pasta da skill mesmo quando é copiado para um projeto (ou use `ESTUDIO_SKILL`).

## 1.4.0-teste (dezembro de 2026)

**Entrega pronta para postar**
- Três agentes novos rodam depois do vídeo pronto: **agente-capa**, **agente-publicacao** e **revisor-final**. Eles criam a pasta `<vídeo>_entrega` em `Constancy-Videos/exportacao` com `video.mp4` (alta qualidade), `capa.png` (Reels 9:16), `capa-feed.png` (4:5), `legenda.md` e `revisao.md`.
  - A **capa** tem uma headline de 3 a 7 palavras com uma palavra em destaque. A foto é o melhor quadro do rosto, escolhido pelo Estúdio.
  - A **legenda** sai pronta para copiar, com palavras-chave de busca (SEO), 3 a 5 hashtags, texto alternativo, versão para TikTok/Shorts e melhor horário.
  - A **revisão final** confere volume (-14 LUFS), quadros pretos ou congelados, o gancho no 1º segundo, o fim (não corta a última palavra), textos cortados ou fora da zona segura, a legenda no tempo da fala, cada motion na frase certa e o formato de entrega do Reels.
- O painel mostra os 4 itens: vídeo, capa, legenda e revisão.

**Motions**
- Motions novos m35 a m39: comentário que vira DM, cartão de criador 3D, terminal do Claude, painel de números e etiqueta de nome.
- **Uma fonte só** também nos motions 3D, incluindo os textos desenhados nas cenas 3D.
- O título 3D aparece **no tempo da palavra falada**, nunca antes.
- Títulos dos motions saem da faixa do topo e ficam dentro da zona segura.

**Edição**
- **Enquadramento automático do rosto:** a câmera segue o rosto, deixa espaço para a cabeça e mantém a pessoa no terço de cima da tela dividida.
- Sempre ficam **0,4 s depois da última palavra**, com um fade curto no som, para o final não cortar.
- **Corrigir só um trecho:** o vídeo é renderizado em pedaços de 4 s. Ao trocar ou tirar um motion, ou corrigir uma legenda, só os pedaços que mudaram são refeitos. O som continua inteiro, sem emenda. No painel, o bloco "Quer mudar alguma parte?" lista os motions com os botões Trocar e Remover.

**Marca salva**
- No passo **"Minha marca"** do painel você informa uma vez o nome, o @, o seu nome, o que você faz, as cores, a fonte e o logo. Opcionalmente, também o público, a oferta, a sensação e o que nunca fazer.
- O Estúdio usa a marca no vídeo, na capa, na legenda e nos motions de @, cartão e etiqueta.
- Cabem várias marcas, para agências.
- Cada marca gera uma ficha `marca.md`, que os agentes leem antes de criar.

**Pacote de terceiros novo (baixado pelo instalador)**
- **Motion Graphics Skills** (charlie947, MIT). Inspiraram a ficha de marca, as checagens de exportação do Reels (H.264, yuv420p, BT.709 em faixa limitada, AAC, faststart) e as regras para números e gráficos animados.

**Qualidade**
- A exportação principal continua em alta qualidade para o Instagram. A versão `_leve` é só um extra.
