#!/bin/bash
# Confere se tudo que o Editor Magnético Pro precisa está instalado.
# ✓ = ok · ✗ = falta (obrigatório) · ○ = falta (opcional, não impede o uso)
ok=1
S="$HOME/.claude/skills"
chk() { if command -v "$1" >/dev/null 2>&1; then echo "✓ $2"; else echo "✗ $2  →  $3"; ok=0; fi; }
opc() { if eval "$1" >/dev/null 2>&1; then echo "✓ $2"; else echo "○ $2 (opcional)  →  $3"; fi; }
chk node    "Node.js"  "rode o instalador (instalar-mac.sh)"
chk ffmpeg  "FFmpeg"   "rode o instalador (instalar-mac.sh)"
if command -v ffmpeg >/dev/null 2>&1; then
  V=$(ffmpeg -version 2>/dev/null | head -1 | sed -E 's/^ffmpeg version n?([0-9]+).*/\1/')
  case "$V" in ''|*[!0-9]*) echo "○ FFmpeg: versão não reconhecida ($V), confira se é 8 ou mais novo";; *) [ "$V" -ge 8 ] && echo "✓ FFmpeg $V (8 ou mais novo)" || { echo "✗ FFmpeg $V é antigo  →  brew upgrade ffmpeg"; ok=0; };; esac
  ffmpeg -hide_banner -encoders 2>/dev/null | grep -q libx264 && echo "✓ H.264 (libx264) para a exportação" || { echo "✗ FFmpeg sem libx264  →  brew install ffmpeg"; ok=0; }
fi
chk python3 "Python 3" "rode o instalador (instalar-mac.sh)"
if [ $ok = 1 ]; then
  if npx --yes hyperframes@0.9.81 browser path >/dev/null 2>&1; then echo "✓ Motor de vídeo (HyperFrames + Chrome)"; else echo "✗ Motor de vídeo  →  npx --yes hyperframes@0.9.81 browser ensure"; ok=0; fi
fi
if [ -f "$S/editor-magnetico-estudio/SKILL.md" ]; then
  echo "✓ Skill do Editor Magnético Pro"
  [ -f "$S/editor-magnetico-estudio/studio/painel/servir_painel.py" ] && echo "✓ Painel do Editor Magnético Pro" || { echo "✗ Painel do Editor Magnético Pro  →  rode o instalador com --skill"; ok=0; }
  [ -d "$S/editor-magnetico-estudio/studio/node_modules/playwright-core" ] && echo "✓ Motor 3D do Studio" || { echo "✗ Motor 3D do Studio  →  rode o instalador de novo"; ok=0; }
else
  echo "✗ Skill do Editor Magnético Pro  →  rode o instalador com --skill"; ok=0
fi
opc "'$S/corte-viral/.venv/bin/python' -c 'import yaml, jsonschema, cv2, faster_whisper'" "Cortes automáticos" "rode o instalador de novo"
opc "command -v yt-dlp" "Baixar vídeo por link (yt-dlp)" "brew install yt-dlp"
opc "[ -f '$S/gsap-core/SKILL.md' ]" "Skills do GSAP" "rode o instalador de novo"
opc "[ -f '$S/talking-head-b-roll/SKILL.md' ] && [ -f '$S/animation-principles/SKILL.md' ] && [ -f '$S/motion-art-direction/SKILL.md' ] && [ -f '$S/animated-infographic/SKILL.md' ] && [ -f '$S/chart-animation/SKILL.md' ]" "Motion skills (b-roll, princípios, direção, infográfico, gráficos)" "rode o instalador de novo"
opc "[ -f '$S/video-shotcraft/SKILL.md' ]" "Video Shotcraft" "rode o instalador de novo"
opc "[ -f '$HOME/.claude/agents/agente-capa.md' ] && [ -f '$HOME/.claude/agents/agente-publicacao.md' ] && [ -f '$HOME/.claude/agents/revisor-final.md' ]" "Agentes da entrega (capa, legenda, revisão)" "rode o instalador com --skill"
opc "[ -f '$S/reel-export/SKILL.md' ] && [ -f '$S/brand-intake/SKILL.md' ]" "Motion Graphics Skills (charlie947)" "rode o instalador de novo"
opc "[ -x '$HOME/Constancy-Videos/.programa/earshot-venv/bin/earshot' ] && [ -f '$S/earshot/SKILL.md' ]" "Earshot (efeitos sonoros)" "rode o instalador de novo (sem ele, o Editor Magnético Pro usa os sons do pacote)"
opc "[ -f '$S/copy-effect/scripts/analyze.py' ]" "Copy Effect (medir o estilo da referência)" "rode o instalador de novo (sem ele, o Editor Magnético Pro usa a medida própria)"
opc "[ -x '$HOME/Constancy-Videos/.programa/eyes-venv/bin/eyes' ] && [ -f '$S/eyes/SKILL.md' ]" "Claude Eyes (assistir à referência)" "rode o instalador de novo (sem ele, o Editor Magnético Pro usa a medida própria)"
opc "'$HOME/Constancy-Videos/.programa/manim-venv/bin/python' -c 'import manim'" "Manim" "brew install pango pkg-config cairo e rode o instalador de novo"
if [ -f "$S/blender-director/SKILL.md" ]; then
  { [ -d /Applications/Blender.app ] || [ -d "$HOME/Applications/Blender.app" ]; } && echo "✓ Cenas 3D realistas (Blender + Blender Skills)" || echo "○ Blender Skills instaladas, mas falta o Blender  →  instalar-mac.sh --blender"
else echo "○ Cenas 3D realistas (opcional, não instalado)  →  instalar-mac.sh --blender"; fi
mkdir -p "$HOME/Constancy-Videos/videos-brutos" "$HOME/Constancy-Videos/projetos" "$HOME/Constancy-Videos/exportacao" "$HOME/Constancy-Videos/pedidos"
[ $ok = 1 ] && echo "TUDO OK" || { echo "FALTA INSTALAR ALGO (veja acima)"; exit 1; }
