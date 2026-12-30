# Licenças do Editor Magnético Pro

- **Método, textos, fichas dos formatos e código** © Rafael Martinez · Método Constancy. Para alunos do Método Constancy: use nos seus vídeos e nos dos seus clientes. Não revenda nem publique como seu.
- **Motor de vídeo:** HyperFrames (HeyGen), Apache-2.0, instalado pelo `npx` na máquina de cada pessoa (não vai no pacote).
- **Fontes** (`assets/fonts`): Manrope, Instrument Serif e Inter, SIL Open Font License 1.1 (arquivos OFL-*.txt). As fontes Inter, Montserrat, Oswald, League Gothic e Playfair Display vêm do HyperFrames.
- **Ícones 3D** (`assets/icons`): 3dicons de Vijay Verma, CC0 (domínio público).
- **Efeitos sonoros** (`assets/sfx`): Kenney e Freesound, todos CC0; créditos em `assets/sfx/LICENCAS.md`.
- **Amostras da galeria**: produzidas pelo Método Constancy.
- **Músicas:** não incluídas. Cada pessoa usa músicas que tem direito de usar.
- **Personagem 3D dos exemplos** (`studio/assets/img/personagem` e `studio/galeria-estudio/estilos/pro-*.mp4`): criado para o Método Constancy com o Higgsfield, na conta do autor.
- **Cortes automáticos** (`extras/corte-viral`): código © Rafael Martinez · Método Constancy. O detector de rosto YuNet (`models/face_detection_yunet_2023mar.onnx`) vem do OpenCV Zoo, licença MIT.
- **Marca do Editor Magnético Pro** (`studio/assets/marca`): © Editor Magnético Pro.

## Instalados pelo instalador (baixados do site de cada projeto, não vão no pacote)
- **GSAP skills** (github.com/greensock/gsap-skills): licença MIT. As skills ficam em `~/.claude/skills/gsap-*`.
- **Motion skills** (github.com/iart-ai/motion-skills): licença MIT. Instalamos talking-head-b-roll, animation-principles, motion-art-direction, animated-infographic e chart-animation.
- **Video Shotcraft** (github.com/Vincentwei1021/video-shotcraft): licença Apache-2.0.
- **Earshot** (github.com/Leonxlnx/earshot): licença MIT. Gera os efeitos sonoros em código, na CPU, e fica num ambiente separado em `~/Constancy-Videos/.programa/earshot-venv`. As skills `earshot` e `real-sound` vão para `~/.claude/skills`. Os sons que ele gera são de quem gerou. Os efeitos do pacote (`assets/sfx`) continuam como reserva.
- **Motion Graphics Skills** (github.com/charlie947/motion-graphics-skills, © 2026 Charlie Hills): licença MIT. O instalador baixa do GitHub e coloca as skills em `~/.claude/skills`; nada delas vai dentro do pacote. O Editor Magnético Pro se inspira nelas na ficha de marca, nas checagens de exportação do Reels (zona segura, H.264 yuv420p, BT.709 em faixa limitada) e no caminho "referência → motion próprio".
- **Copy Effect** (github.com/ishaanobvious/copy-effect, © 2026 ishaanobvious): licença MIT. Mede o estilo do vídeo de referência e compara com o resultado. Fica em `~/.claude/skills/copy-effect`. As fontes que vêm nele (Montserrat, Inter, Anton) são SIL OFL 1.1.
- **Claude Eyes** (github.com/moritzkremb/claude-eyes, © 2026 Moritz Kremb): licença MIT. Deixa o Claude "assistir" à referência, tudo no computador da pessoa. Fica num ambiente separado em `~/Constancy-Videos/.programa/eyes-venv`, e a skill em `~/.claude/skills/eyes`. Usa Pillow, NumPy e yt-dlp (no Windows, também RapidOCR e ONNX Runtime), cada um com a sua licença.
- **Manim Community** (manim.community): licença MIT. Fica num ambiente separado em `~/Constancy-Videos/.programa/manim-venv`.
- **GSAP** (`studio/motor/vendor/gsap.min.js`): a licença padrão da GreenSock (gratuita, inclusive para uso comercial) está em `gsap-LICENSE.txt`.
- **Playwright Core** (Microsoft): Apache-2.0, instalado pelo `npm` no motor 3D.

## Não incluído: Lemo-Opuscar (estilos de cinema)
- **Lemo-Opuscar** (github.com/lemomo-ai/lemo-opuscar): licença **CC BY-NC 4.0**, **uso não comercial**. Não vem no pacote e o instalador não baixa. Quem quiser usar em projeto pessoal instala direto do endereço dos autores. Para uso comercial, a licença é com eles.

## Opcional: cenas 3D realistas (Blender)
- **Blender Skills** (github.com/arjun988/blender-skills): licença MIT. São 95 skills para o Claude, instaladas só se a pessoa pedir.
- **Blender** (blender.org): GPL. É baixado do site oficial (Homebrew ou winget), não vem no pacote.
- **Blender MCP** (github.com/ahujasid/blender-mcp): GPL-3. O complemento `addon.py` e o servidor `uvx blender-mcp` são baixados na hora da instalação; não vão no pacote.

## Chaves
- O pacote **não traz chave do Pixabay** (`studio/chaves-estudio.json` está vazio). Para buscar imagens de apoio, cada pessoa usa a sua chave grátis (pixabay.com/api/docs).
