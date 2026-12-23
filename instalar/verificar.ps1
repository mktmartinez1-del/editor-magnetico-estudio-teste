# Confere se tudo que o Editor Magnético Estúdio precisa está instalado.
# OK = ok · FALTA = obrigatório · OPCIONAL = falta, mas não impede o uso
$ok = $true
$S = "$HOME\.claude\skills"
foreach ($p in @(@("node","Node.js"),@("ffmpeg","FFmpeg"))) {
  if (Get-Command $p[0] -ErrorAction SilentlyContinue) { Write-Host "OK $($p[1])" } else { Write-Host "FALTA $($p[1]) -> rode instalar-windows.ps1"; $ok = $false }
}
$temPy = $false; if (Get-Command py -ErrorAction SilentlyContinue) { & py -3.12 -c "import sys" 2>$null; $temPy = ($LASTEXITCODE -eq 0) }; if ($temPy) { Write-Host "OK Python 3.12" } else { Write-Host "FALTA Python 3.12 -> rode instalar-windows.ps1"; $ok = $false }
npx --yes hyperframes@0.9.81 browser path *> $null; if ($LASTEXITCODE -eq 0) { Write-Host "OK Motor de vídeo (HyperFrames + Chrome)" } else { Write-Host "FALTA Motor de vídeo -> npx --yes hyperframes@0.9.81 browser ensure"; $ok = $false }
if (Test-Path "$S\editor-magnetico-estudio\SKILL.md") {
  Write-Host "OK Skill do Estúdio"
  if (Test-Path "$S\editor-magnetico-estudio\studio\painel\servir_painel.py") { Write-Host "OK Painel do Estúdio" } else { Write-Host "FALTA Painel -> rode o instalador com -Skill"; $ok = $false }
  if (Test-Path "$S\editor-magnetico-estudio\studio\node_modules\playwright-core") { Write-Host "OK Motor 3D do Studio" } else { Write-Host "FALTA Motor 3D do Studio -> rode o instalador de novo"; $ok = $false }
} else { Write-Host "FALTA Skill do Estúdio -> rode o instalador com -Skill"; $ok = $false }
function Opc($cond, $nome) { if ($cond) { Write-Host "OK $nome" } else { Write-Host "OPCIONAL (não instalado) $nome -> rode o instalador de novo" } }
Opc (Test-Path "$S\corte-viral\.venv\Scripts\python.exe") "Cortes automáticos"
Opc ($null -ne (Get-Command yt-dlp -ErrorAction SilentlyContinue)) "Baixar vídeo por link (yt-dlp)"
Opc (Test-Path "$S\gsap-core\SKILL.md") "Skills do GSAP"
Opc ((Test-Path "$S\talking-head-b-roll\SKILL.md") -and (Test-Path "$S\animation-principles\SKILL.md") -and (Test-Path "$S\motion-art-direction\SKILL.md") -and (Test-Path "$S\animated-infographic\SKILL.md") -and (Test-Path "$S\chart-animation\SKILL.md")) "Motion skills"
Opc (Test-Path "$S\video-shotcraft\SKILL.md") "Video Shotcraft"
Opc ((Test-Path "$HOME\.claude\agents\agente-capa.md") -and (Test-Path "$HOME\.claude\agents\agente-publicacao.md") -and (Test-Path "$HOME\.claude\agents\revisor-final.md")) "Agentes da entrega (capa, legenda, revisão)"
Opc ((Test-Path "$S\reel-export\SKILL.md") -and (Test-Path "$S\brand-intake\SKILL.md")) "Motion Graphics Skills (charlie947)"
Opc ((Test-Path "$HOME\Constancy-Videos\.programa\earshot-venv\Scripts\earshot.exe") -and (Test-Path "$S\earshot\SKILL.md")) "Earshot (efeitos sonoros; sem ele, o Estúdio usa os sons do pacote)"
$mv = "$HOME\Constancy-Videos\.programa\manim-venv\Scripts\python.exe"
$temManim = $false; if (Test-Path $mv) { & $mv -c "import manim" 2>$null | Out-Null; $temManim = ($LASTEXITCODE -eq 0) }
Opc $temManim "Manim"
if (Test-Path "$HOME\lemo-opuscar\core\render") { Write-Host "OK Cinema premium (Lemo-Opuscar, uso não comercial)" } else { Write-Host "OPCIONAL (não instalado) Cinema premium -> instalar-windows.ps1 -Cinema" }
if (Test-Path "$S\blender-director\SKILL.md") { Write-Host "OK Blender Skills (cenas 3D realistas)" } else { Write-Host "OPCIONAL (não instalado) Cenas 3D realistas -> instalar-windows.ps1 -Blender" }
foreach ($d in "videos-brutos","projetos","exportacao","pedidos") { New-Item -ItemType Directory -Force -Path "$HOME\Constancy-Videos\$d" | Out-Null }
if ($ok) { Write-Host "TUDO OK" } else { Write-Host "FALTA INSTALAR ALGO (veja acima)"; exit 1 }
