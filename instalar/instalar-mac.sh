#!/bin/bash
# Editor Magnético Estúdio · instalador para Mac. Rode no Terminal:  bash instalar-mac.sh [--skill] [--cinema] [--blender]
#   --skill    coloca a skill do Estúdio no Claude (~/.claude/skills/editor-magnetico-estudio)
#   --cinema   OPCIONAL: instala a Lemo-Opuscar (estilos "Cinema premium"). Só use se a pessoa disser sim.
#   --blender  OPCIONAL: Blender + Blender Skills + Blender MCP (cenas 3D realistas, ~1 GB). Só use se a pessoa disser sim.
# Se um item opcional falhar, aparece um aviso e a instalação continua.
AQUI="$(cd "$(dirname "$0")" && pwd)"
PKG="$(cd "$AQUI/.." && pwd)"
SKILLS="$HOME/.claude/skills"
PROG="$HOME/Constancy-Videos/.programa"
AVISOS=()
aviso() { echo "aviso: $1"; AVISOS+=("$1"); }
QUER_SKILL=0; QUER_CINEMA=0; QUER_BLENDER=0
for a in "$@"; do case "$a" in --skill) QUER_SKILL=1;; --cinema) QUER_CINEMA=1;; --blender) QUER_BLENDER=1;; esac; done

echo "== Editor Magnético Estúdio 1.4.0-teste: preparando seu Mac =="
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
command -v git    >/dev/null 2>&1 || brew install git     || aviso "o git não instalou (só faz falta no Cinema premium)"
command -v yt-dlp >/dev/null 2>&1 || brew install yt-dlp  || aviso "o yt-dlp não instalou (baixar vídeo por link)"
PY=""
for c in python3.12 python3.13 python3.11 python3.10 python3; do
  p="$(command -v $c 2>/dev/null || true)"; [ -n "$p" ] && "$p" -c 'import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)' 2>/dev/null && { PY="$p"; break; }
done
[ -n "$PY" ] || { brew install python@3.12 && PY="$(brew --prefix)/bin/python3.12"; }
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
if [ -x "$CV/.venv/bin/python" ] || "$PY" -m venv "$CV/.venv"; then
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
if [ -x "$EV/bin/python" ] || "$PY" -m venv "$EV"; then
  "$EV/bin/python" -m pip install --quiet --upgrade pip >/dev/null 2>&1
  # do GitHub: o "earshot" do PyPI é OUTRO projeto
  "$EV/bin/python" -m pip install --quiet --upgrade "earshot @ git+https://github.com/Leonxlnx/earshot" || aviso "o Earshot não instalou; o Estúdio usa os sons do pacote"
else aviso "o ambiente do Earshot não foi criado; o Estúdio usa os sons do pacote"; fi
TMP="$(mktemp -d)"
if mkdir -p "$TMP/e" && curl -fsSL "https://codeload.github.com/Leonxlnx/earshot/tar.gz/HEAD" | tar xz -C "$TMP/e" --strip-components 1; then
  for n in earshot real-sound; do [ -d "$TMP/e/skills/$n" ] && rsync -a --delete "$TMP/e/skills/$n/" "$SKILLS/$n/"; done
else aviso "as skills do Earshot não baixaram"; fi
echo "-- Motion Graphics Skills (charlie947, MIT): marca, exportação para Reels e referência para motion"
if mkdir -p "$TMP/m" && curl -fsSL "https://codeload.github.com/charlie947/motion-graphics-skills/tar.gz/HEAD" | tar xz -C "$TMP/m" --strip-components 1; then
  find "$TMP/m" -name SKILL.md -maxdepth 4 | while read -r f; do d="$(dirname "$f")"; n="$(basename "$d")"; [ "$d" = "$TMP/m" ] && continue; rsync -a --delete "$d/" "$SKILLS/$n/"; done
else aviso "as Motion Graphics Skills não baixaram (opcionais)"; fi
rm -rf "$TMP"

echo "-- Manim (animações matemáticas), num ambiente separado"
brew list pango >/dev/null 2>&1 || brew install pango pkg-config cairo || aviso "pango/cairo não instalaram (o Manim precisa deles)"
MV="$PROG/manim-venv"
if [ -x "$MV/bin/python" ] || "$PY" -m venv "$MV"; then
  "$MV/bin/python" -m pip install --quiet --upgrade pip >/dev/null 2>&1
  "$MV/bin/python" -m pip install --quiet manim || aviso "o Manim não instalou (opcional)"
else aviso "o ambiente do Manim não foi criado (opcional)"; fi

if [ $QUER_SKILL = 1 ]; then   # instalação pelo PDF: coloca a skill (já com o motor 3D e o painel) no Claude
  echo "-- skill do Editor Magnético Estúdio"
  rsync -a --delete --exclude chaves-estudio.json "$PKG/skills/editor-magnetico-estudio/" "$SKILLS/editor-magnetico-estudio/"
  mkdir -p "$HOME/.claude/agents" && cp "$PKG"/agents/*.md "$HOME/.claude/agents/" || aviso "os agentes da entrega (capa, publicação, revisor) não foram copiados"
  [ -f "$SKILLS/editor-magnetico-estudio/studio/chaves-estudio.json" ] || echo '{}' > "$SKILLS/editor-magnetico-estudio/studio/chaves-estudio.json"
fi

if [ $QUER_CINEMA = 1 ]; then  # OPCIONAL: Lemo-Opuscar (CC BY-NC, uso não comercial), instalada do GitHub deles
  echo "-- Cinema premium (Lemo-Opuscar, opcional, uso não comercial)"
  L="$SKILLS/lemo-opuscar"; RAW="https://raw.githubusercontent.com/lemomo-ai/lemo-opuscar/main/plugin/skills/lemo-opuscar"
  mkdir -p "$L/scripts"
  if curl -fsSL "$RAW/SKILL.md" -o "$L/SKILL.md" && curl -fsSL "$RAW/scripts/setup.sh" -o "$L/scripts/setup.sh"; then
    # o setup.sh deles clona a biblioteca em ~/lemo-opuscar; "deps" instala os pacotes básicos
    { sh "$L/scripts/setup.sh" && sh "$L/scripts/setup.sh" deps; } || aviso "a Lemo-Opuscar não terminou de instalar; rode com --cinema de novo"
  else aviso "não consegui baixar a Lemo-Opuscar"; fi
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
echo "Pronto! Abra uma conversa nova no Claude Code e digite:  /editor-magnetico-estudio"
