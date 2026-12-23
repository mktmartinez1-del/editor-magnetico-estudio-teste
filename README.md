# Editor Magnético Estúdio

A versão **paga** do Editor Magnético do Método Constancy, dentro do Claude Code. Tem tudo do Editor Magnético (17 estilos, os 8 formatos da Copy Magnética, legendas, cortes, som) e mais:
- **mais de 30 motions 3D** (celular, notebook, gráfico em vidro, notificação, antes e depois, vitrine em celular 3D…);
- **Formatos de Reels**: react, comparativo, dor e solução, números em vidro, tela verde, letreiro atrás da cabeça;
- **Cortes automáticos**: cole o link (YouTube, Google Drive, Dropbox…) ou mande o vídeo longo. O Claude acha só os melhores cortes, entrega em 9:16 sem edição, você escolhe e ele edita no estilo que quiser.

## O que você precisa
- **Claude Code** instalado (app do Claude para computador ou terminal) e um plano pago do Claude.
- Mac com Apple Silicon ou Intel (testado), ou Windows 10/11 (instalador incluído).
- ~3 GB livres (motor de vídeo, navegador de renderização e modelo de transcrição).

## Instalação (uma vez)
**Jeito fácil:** abra a aba Code do app do Claude, arraste o PDF `Editor-Magnetico-Estudio-1.4-Instalacao.pdf` para o chat e escreva **"instale tudo deste PDF"**. O Claude baixa o Estúdio daqui (Releases → `editor-magnetico-estudio-1.4.0-teste.zip`), roda o instalador e baixa as skills de terceiros direto do GitHub de cada autor. Depois abra uma conversa nova e digite `/editor-magnetico-estudio`.

**À mão:** baixe o zip da última versão em Releases, descompacte em `~/Constancy-Videos/.programa/` e rode `bash instalar/instalar-mac.sh --skill` (Mac) ou `powershell -ExecutionPolicy Bypass -File instalar\instalar-windows.ps1 -Skill` (Windows). Confira com `instalar/verificar.sh` (ou `verificar.ps1`).

As skills de outros autores **não vêm neste repositório**: o instalador baixa cada uma do GitHub original. Licenças em `LICENCAS.md`. Novidades em `CHANGELOG.md`.

## Como usar
Digite **/editor-magnetico-estudio** e mande junto o seu vídeo ou a copy. Depois siga as escolhas:
1. **Estilo**: o Claude abre a galeria com os 17 exemplos. Responda o número (1 a 17) **ou arraste um vídeo de referência** (ou cole o link) e ele destrincha quadro a quadro para editar no mesmo estilo. Mandou vídeo gravado (ex.: corte de podcast)? O estilo entra em motion no meio da sua fala. Mandou só o texto? Sai um vídeo 100% motion.
2. **Formato**: você não precisa escolher. O Claude entende pelo seu vídeo qual dos 8 formatos da Copy Magnética encaixa (Dica de valor, Dor e solução, React, Comparativo, Trend com texto, Lista e ranking, Storytelling narrado ou Conexão real) e avisa. Se quiser outro, é só pedir.
3. **Edição**: sua música (ou sem música), ritmo dinâmico ou minimalista, palavra do CTA.
4. **Vídeo**: arraste o arquivo para o chat (ou coloque em `Constancy-Videos/videos-brutos`). Ainda não gravou? O Claude cria o roteiro e a lista de takes pelo método.
5. **Pronto**: o MP4 aparece em `Constancy-Videos/exportacao`, com a legenda da publicação ao lado.

Quer mudar algo? É só pedir ("troca a frase do começo", "música mais baixa").

## Pastas
```
~/Constancy-Videos/
  videos-brutos/   seus vídeos
  projetos/        um projeto por vídeo (pode apagar depois)
  exportacao/      os vídeos prontos
```

## Licenças
Veja `LICENCAS.md`. O pacote não inclui músicas: use as suas (com direito de uso) ou deixe o vídeo sem trilha.
