#!/bin/bash
# Editor Magnético Pro · instalador para Mac. Rode no Terminal:  bash instalar-mac.sh [--skill] [--blender]
#   --skill    coloca a skill do Editor Magnético Pro no Claude (~/.claude/skills/editor-magnetico-estudio)
#   --blender  OPCIONAL: Blender + Blender Skills + Blender MCP (cenas 3D realistas, ~1 GB). Só use se a pessoa disser sim.
# Se um item opcional falhar, aparece um aviso e a instalação continua.
AQUI="$(cd "$(dirname "$0")" && pwd)"
PKG="$(cd "$AQUI/.." && pwd)"
SKILLS="$HOME/.claude/skills"
PROG="$HOME/Constancy-Videos/.programa"
AVISOS=()
aviso() { echo "aviso: $1"; AVISOS+=("$1"); }
QUER_SKILL=0; QUER_BLENDER=0
for a in "$@"; do case "$a" in --skill) QUER_SKILL=1;; --blender) QUER_BLENDER=1;; esac; done

echo "== Editor Magnético Pro 1.5.0: preparando seu Mac =="
if ! command -v brew >/dev/null 2>&1; then
  for b in /opt/homebrew/bin/brew /usr/local/bin/brew; do [ -x "$b" ] && eval "$($b shellenv)"; done
fi
if ! command -v brew >/dev/null 2>&1; then
  echo
  echo "Falta o Homebrew (instalador de programas do Mac). Cole este comando no Terminal, aperte Enter e digite a senha do Mac:"
  echo '  /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'
  echo "Depois rode este instalador de novo."
  exit 1
fi
mkdir -p "$HOME/Constancy-Videos/"{videos-brutos,projetos,exportacao,cortes,pedidos,.programa} "$SKILLS" "$HOME/.claude/agents"

echo "-- programas básicos (Node, FFmpeg, Python 3.12, yt-dlp, git)"
command -v node   >/dev/null 2>&1 || brew install node    || { echo "ERRO: o Node.js não instalou."; exit 1; }
command -v ffmpeg >/dev/null 2>&1 || brew install ffmpeg  || { echo "ERRO: o FFmpeg não instalou."; exit 1; }
# FFmpeg 8 ou mais novo (o 9 também serve), com o codificador H.264 (libx264) para a exportação em alta qualidade
ffv() { ffmpeg -version 2>/dev/null | head -1 | sed -E 's/^ffmpeg version n?([0-9]+).*/\1/'; }
case "$(ffv)" in ''|*[!0-9]*) ;; *) [ "$(ffv)" -ge 8 ] || { echo "   FFmpeg $(ffv) é antigo: atualizando"; brew upgrade ffmpeg || brew install ffmpeg || aviso "não consegui atualizar o FFmpeg (precisa do 8 ou mais novo)"; } ;; esac
ffmpeg -hide_banner -encoders 2>/dev/null | grep -q libx264 || aviso "este FFmpeg não tem o libx264 (H.264); instale o do Homebrew: brew install ffmpeg"
command -v git    >/dev/null 2>&1 || brew install git     || aviso "o git não instalou (ele baixa os efeitos sonoros do Earshot)"
command -v yt-dlp >/dev/null 2>&1 || brew install yt-dlp  || aviso "o yt-dlp não instalou (baixar vídeo por link)"
# Python 3.10 a 3.13: os cortes automáticos ainda não funcionam nos mais novos (o "python3" do Homebrew já é o 3.15)
PYOK='import sys; sys.exit(0 if (3,10) <= sys.version_info[:2] <= (3,13) else 1)'
PY=""
for c in python3.12 python3.13 python3.11 python3.10 python3; do
  p="$(command -v $c 2>/dev/null || true)"; [ -n "$p" ] && "$p" -c "$PYOK" 2>/dev/null && { PY="$p"; break; }
done
[ -n "$PY" ] || { brew install python@3.12 && PY="$(brew --prefix)/bin/python3.12"; }
ambiente() {   # ambiente <pasta>: usa o que já existe; se for de um Python que não serve, guarda o antigo e cria outro
  [ -x "$1/bin/python" ] && "$1/bin/python" -c "$PYOK" 2>/dev/null && return 0
  [ -e "$1" ] && mv "$1" "$1-antigo-$(date +%Y%m%d-%H%M%S)"
  "$PY" -m venv "$1"
}
[ -x "$PY" ] || { echo "ERRO: o Python 3.12 não instalou."; exit 1; }

echo "-- motor de vídeo (HyperFrames) e navegador de renderização"
npx --yes hyperframes@0.9.81 browser ensure || aviso "o navegador do HyperFrames não instalou; rode o instalador de novo"
echo "-- modelo de transcrição em português (Parakeet, ~600 MB, só na primeira vez)"
npx --yes hyperframes@0.9.81 models install parakeet || aviso "o Parakeet não instalou; a transcrição vai usar o Whisper"

echo "-- motor 3D do Studio (motions premium e painel)"
npm install --silent --no-audit --no-fund --prefix "$PKG/skills/editor-magnetico-estudio/studio" || aviso "o motor 3D do Studio não instalou; rode o instalador de novo"

echo "-- cortes automáticos (corte-viral)"
CV="$SKILLS/corte-viral"
mkdir -p "$CV"
rsync -a --exclude .venv "$PKG/extras/corte-viral/" "$CV/"
chmod +x "$CV/vch" "$CV/verificar.py" 2>/dev/null || true
if ambiente "$CV/.venv"; then
  "$CV/.venv/bin/python" -m pip install --quiet --upgrade pip >/dev/null 2>&1
  "$CV/.venv/bin/python" -m pip install --quiet -r "$CV/requirements.txt" || aviso "parte dos cortes automáticos não instalou"
else aviso "o ambiente Python dos cortes automáticos não foi criado"; fi
cp "$CV"/agentes/*.md "$HOME/.claude/agents/" 2>/dev/null || true

echo "-- skills de motion, baixadas do GitHub (GSAP, motion-skills, video-shotcraft)"
TMP="$(mktemp -d)"
baixa() {   # baixa <dono/repo> <pasta>: o .tar.gz do GitHub (codeload)
  mkdir -p "$TMP/$2" && curl -fsSL "https://codeload.github.com/$1/tar.gz/HEAD" | tar xz -C "$TMP/$2" --strip-components 1
}
if baixa greensock/gsap-skills gsap; then
  for d in "$TMP"/gsap/skills/*/; do rsync -a --delete "$d" "$SKILLS/$(basename "$d")/"; done
else aviso "as skills do GSAP não baixaram"; fi
if baixa iart-ai/motion-skills motion; then
  for n in talking-head-b-roll animation-principles motion-art-direction animated-infographic chart-animation; do
    if [ -d "$TMP/motion/skills/$n" ]; then rsync -a --delete "$TMP/motion/skills/$n/" "$SKILLS/$n/"; else aviso "a skill $n não veio no motion-skills"; fi
  done
else aviso "as motion-skills não baixaram"; fi
if baixa Vincentwei1021/video-shotcraft shotcraft; then
  rsync -a --delete --exclude demos --exclude gallery --exclude videos "$TMP/shotcraft/" "$SKILLS/video-shotcraft/"
else aviso "a skill video-shotcraft não baixou"; fi
rm -rf "$TMP"

echo "-- Earshot (efeitos sonoros gerados em código), num ambiente separado"
EV="$PROG/earshot-venv"
if ambiente "$EV"; then
  "$EV/bin/python" -m pip install --quiet --upgrade pip >/dev/null 2>&1
  # do GitHub: o "earshot" do PyPI é OUTRO projeto
  "$EV/bin/python" -m pip install --quiet --upgrade "earshot @ git+https://github.com/Leonxlnx/earshot" || aviso "o Earshot não instalou; o Editor Magnético Pro usa os sons do pacote"
else aviso "o ambiente do Earshot não foi criado; o Editor Magnético Pro usa os sons do pacote"; fi
TMP="$(mktemp -d)"
if mkdir -p "$TMP/e" && curl -fsSL "https://codeload.github.com/Leonxlnx/earshot/tar.gz/HEAD" | tar xz -C "$TMP/e" --strip-components 1; then
  for n in earshot real-sound; do [ -d "$TMP/e/skills/$n" ] && rsync -a --delete "$TMP/e/skills/$n/" "$SKILLS/$n/"; done
else aviso "as skills do Earshot não baixaram"; fi
echo "-- Motion Graphics Skills (charlie947, MIT): marca, exportação para Reels e referência para motion"
if mkdir -p "$TMP/m" && curl -fsSL "https://codeload.github.com/charlie947/motion-graphics-skills/tar.gz/HEAD" | tar xz -C "$TMP/m" --strip-components 1; then
  find "$TMP/m" -name SKILL.md -maxdepth 4 | while read -r f; do d="$(dirname "$f")"; n="$(basename "$d")"; [ "$d" = "$TMP/m" ] && continue; rsync -a --delete "$d/" "$SKILLS/$n/"; done
else aviso "as Motion Graphics Skills não baixaram (opcionais)"; fi
rm -rf "$TMP"

echo "-- Copiar o estilo de uma referência (Copy Effect e Claude Eyes, MIT)"
# versões fixas, já revisadas; para atualizar, revise o código novo e troque o número
CE_V=c9a4449d167ee802ec116cfc7066e1843bc02e6b
EYES_V=a5409613b2bfba96147efbebb6c92b400fe305c8
TMP="$(mktemp -d)"
if mkdir -p "$TMP/ce" && curl -fsSL "https://codeload.github.com/ishaanobvious/copy-effect/tar.gz/$CE_V" | tar xz -C "$TMP/ce" --strip-components 1 && [ -f "$TMP/ce/SKILL.md" ]; then
  rsync -a --delete "$TMP/ce/" "$SKILLS/copy-effect/"
else aviso "o Copy Effect não baixou; o modo referência usa a medida do Editor Magnético Pro"; fi
rm -rf "$TMP"
YV="$PROG/eyes-venv"
if ambiente "$YV"; then
  "$YV/bin/python" -m pip install --quiet --upgrade pip >/dev/null 2>&1
  # sem "eyes setup --fix": ele mexeria no FFmpeg do computador
  if "$YV/bin/python" -m pip install --quiet --upgrade "claude-eyes @ https://codeload.github.com/moritzkremb/claude-eyes/tar.gz/$EYES_V"; then
    "$YV/bin/eyes" install-skill --to "$SKILLS" >/dev/null || aviso "a skill do Claude Eyes não foi copiada"
  else aviso "o Claude Eyes não instalou; o modo referência usa a medida do Editor Magnético Pro"; fi
else aviso "o ambiente do Claude Eyes não foi criado (opcional)"; fi

echo "-- Manim (animações matemáticas), num ambiente separado"
brew list pango >/dev/null 2>&1 || brew install pango pkg-config cairo || aviso "pango/cairo não instalaram (o Manim precisa deles)"
MV="$PROG/manim-venv"
if ambiente "$MV"; then
  "$MV/bin/python" -m pip install --quiet --upgrade pip >/dev/null 2>&1
  "$MV/bin/python" -m pip install --quiet manim || aviso "o Manim não instalou (opcional)"
else aviso "o ambiente do Manim não foi criado (opcional)"; fi

if [ $QUER_SKILL = 1 ]; then   # instalação pelo PDF: coloca a skill (já com o motor 3D e o painel) no Claude
  echo "-- skill do Editor Magnético Pro"
  rsync -a --delete --exclude chaves-estudio.json "$PKG/skills/editor-magnetico-estudio/" "$SKILLS/editor-magnetico-estudio/"
  mkdir -p "$HOME/.claude/agents" && cp "$PKG"/agents/*.md "$HOME/.claude/agents/" || aviso "os agentes da entrega (capa, publicação, revisor) não foram copiados"
  [ -f "$SKILLS/editor-magnetico-estudio/studio/chaves-estudio.json" ] || echo '{}' > "$SKILLS/editor-magnetico-estudio/studio/chaves-estudio.json"
  # comando /editor-magnetico: abre a página do Editor Magnético Pro direto no navegador
  mkdir -p "$HOME/.claude/commands" && sed "s|<skill>|$SKILLS/editor-magnetico-estudio|g" "$PKG/commands/editor-magnetico.md" > "$HOME/.claude/commands/editor-magnetico.md" || aviso "o comando /editor-magnetico não foi criado"
fi

if [ $QUER_BLENDER = 1 ]; then  # OPCIONAL: Blender + Blender Skills (MIT) + Blender MCP (GPL-3), tudo baixado dos sites deles
  echo "-- Cenas 3D realistas (Blender, opcional)"
  BL=""; for b in /Applications/Blender.app "$HOME/Applications/Blender.app"; do [ -d "$b" ] && BL="$b"; done
  [ -n "$BL" ] || { brew install --cask blender && BL=/Applications/Blender.app; } || aviso "o Blender não instalou (baixe em blender.org e rode com --blender de novo)"
  command -v uvx >/dev/null 2>&1 || brew install uv || aviso "o uv não instalou (o Blender MCP precisa dele)"
  TMP="$(mktemp -d)"
  if mkdir -p "$TMP/b" && curl -fsSL "https://codeload.github.com/arjun988/blender-skills/tar.gz/HEAD" | tar xz -C "$TMP/b" --strip-components 1; then
    for d in "$TMP"/b/.claude/skills/*/; do rsync -a --delete "$d" "$SKILLS/$(basename "$d")/"; done
  else aviso "as Blender Skills não baixaram"; fi
  rm -rf "$TMP"
  mkdir -p "$PROG/blender-mcp"
  curl -fsSL "https://raw.githubusercontent.com/ahujasid/blender-mcp/main/addon.py" -o "$PROG/blender-mcp/addon.py" || aviso "o complemento do Blender MCP não baixou"
  if command -v claude >/dev/null 2>&1; then
    claude mcp get blender >/dev/null 2>&1 || claude mcp add blender --scope user -- uvx blender-mcp || aviso "não consegui registrar o MCP do Blender no Claude"
  else aviso "registre o MCP do Blender no Claude: claude mcp add blender --scope user -- uvx blender-mcp"; fi
  echo "   Falta 1 passo seu no Blender: Edit > Preferences > Add-ons > Install from Disk > $PROG/blender-mcp/addon.py,"
  echo "   ligue 'Blender MCP' e, na barra lateral (tecla N) > BlenderMCP, clique em 'Connect to Claude'."
fi

bash "$AQUI/verificar.sh"
echo
if [ ${#AVISOS[@]} -gt 0 ]; then echo "Instalado com avisos:"; for a in "${AVISOS[@]}"; do echo "  - $a"; done; fi
echo "Pronto! Abra uma conversa nova no Claude Code e digite:  /editor-magnetico"
