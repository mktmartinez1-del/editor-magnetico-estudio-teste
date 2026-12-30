# Editor Magnético Pro

O editor de vídeo do Método Constancy, dentro do Claude Code. Você envia o vídeo, escolhe o estilo e ele edita no seu computador: cortes, letreiros, motions 3D, som, capa, legenda da publicação e revisão final.

## Como instalar
1. Baixe o PDF **Editor-Magnetico-Pro-1.5-Instalacao.pdf** na [página da versão 1.5.0](https://github.com/mktmartinez1-del/editor-magnetico-estudio-teste/releases/tag/v1.5.0).
2. Abra o app do Claude, na aba **Code**.
3. Arraste o PDF para o chat e escreva **instale tudo deste PDF**.

O Claude baixa o programa daqui e as skills de outros autores do GitHub de cada um. Leva uns 20 a 30 minutos, quase tudo de download.

**À mão:** baixe `editor-magnetico-pro-1.5.0.zip` na mesma página, descompacte em `~/Constancy-Videos/.programa/` e rode `bash editor-magnetico-estudio/instalar/instalar-mac.sh --skill` (Mac) ou `powershell -ExecutionPolicy Bypass -File editor-magnetico-estudio\instalar\instalar-windows.ps1 -Skill` (Windows).

## O que você precisa
- App do Claude com **Claude Code** (plano pago do Claude).
- Mac com Apple Silicon ou Intel, ou Windows 10/11. O instalador do Windows é novo e ainda não foi testado em um computador real.
- Uns 5 GB livres e internet.

## Como usar
1. Numa conversa nova, digite `/editor-magnetico`. A página abre no navegador.
2. Envie o vídeo ou cole um link (YouTube ou Google Drive com "Qualquer pessoa com o link").
3. Escolha o estilo: **Só motion**, **Edição dinâmica**, **Podcast** ou **Tela dividida**.
4. Clique em **Editar** e deixe a conversa do Claude aberta. Se ele tiver uma dúvida, pergunta no chat.

O resultado fica em `Constancy-Videos/exportacao`: vídeo, capa, legenda e revisão. Quer mudar algo? Peça no chat ("troca o motion do segundo 12").

A pasta e a skill continuam com o nome técnico `editor-magnetico-estudio`, o nome antigo do programa. O comando `/editor-magnetico-estudio` também funciona.

## Licenças
Para alunos do Método Constancy. Use nos seus vídeos e nos dos seus clientes; não revenda nem publique como seu. Veja `LICENCAS.md`. O pacote não traz músicas: use as suas, com direito de uso. Novidades em `CHANGELOG.md`.
