# Novidades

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
