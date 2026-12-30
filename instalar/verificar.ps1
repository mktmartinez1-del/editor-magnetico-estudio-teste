# Confere se tudo que o Editor Magnético Pro precisa está instalado.
# OK = ok · FALTA = obrigatório · OPCIONAL = falta, mas não impede o uso
$ok = $true
$S = "$HOME\.claude\skills"
foreach ($p in @(@("node","Node.js"),@("ffmpeg","FFmpeg"))) {
  if (Get-Command $p[0] -ErrorAction SilentlyContinue) { Write-Host "OK $($p[1])" } else { Write-Host "FALTA $($p[1]) -> rode instalar-windows.ps1"; $ok = $false }
}
if (Get-Command ffmpeg -ErrorAction SilentlyContinue) {
  $fv = 0; if ((ffmpeg -version 2>$null | Select-Object -First 1) -match 'version n?(\d+)') { $fv = [int]$Matches[1] }
  if ($fv -ge 8) { Write-Host "OK FFmpeg $fv (8 ou mais novo)" } elseif ($fv -gt 0) { Write-Host "FALTA FFmpeg $fv é antigo -> winget upgrade Gyan.FFmpeg"; $ok = $false } else { Write-Host "OPCIONAL confira se o FFmpeg é 8 ou mais novo" }
  if ((ffmpeg -hide_banner -encoders 2>$null) -match 'libx264') { Write-Host "OK H.264 (libx264) para a exportação" } else { Write-Host "FALTA FFmpeg sem libx264 -> winget install Gyan.FFmpeg"; $ok = $false }
}
$temPy = $false; if (Get-Command py -ErrorAction SilentlyContinue) { & py -3.12 -c "import sys" 2>$null; $temPy = ($LASTEXITCODE -eq 0) }; if ($temPy) { Write-Host "OK Python 3.12" } else { Write-Host "FALTA Python 3.12 -> rode instalar-windows.ps1"; $ok = $false }
npx --yes hyperframes@0.9.81 browser path *> $null; if ($LASTEXITCODE -eq 0) { Write-Host "OK Motor de vídeo (HyperFrames + Chrome)" } else { Write-Host "FALTA Motor de vídeo -> npx --yes hyperframes@0.9.81 browser ensure"; $ok = $false }
if (Test-Path "$S\editor-magnetico-estudio\SKILL.md") {
  Write-Host "OK Skill do Editor Magnético Pro"
  if (Test-Path "$S\editor-magnetico-estudio\studio\painel\servir_painel.py") { Write-Host "OK Painel do Editor Magnético Pro" } else { Write-Host "FALTA Painel -> rode o instalador com -Skill"; $ok = $false }
  if (Test-Path "$S\editor-magnetico-estudio\studio\node_modules\playwright-core") { Write-Host "OK Motor 3D do Studio" } else { Write-Host "FALTA Motor 3D do Studio -> rode o instalador de novo"; $ok = $false }
} else { Write-Host "FALTA Skill do Editor Magnético Pro -> rode o instalador com -Skill"; $ok = $false }
function Opc($cond, $nome) { if ($cond) { Write-Host "OK $nome" } else { Write-Host "OPCIONAL (não instalado) $nome -> rode o instalador de novo" } }
Opc (Test-Path "$S\corte-viral\.venv\Scripts\python.exe") "Cortes automáticos"
Opc ($null -ne (Get-Command yt-dlp -ErrorAction SilentlyContinue)) "Baixar vídeo por link (yt-dlp)"
Opc (Test-Path "$S\gsap-core\SKILL.md") "Skills do GSAP"
Opc ((Test-Path "$S\talking-head-b-roll\SKILL.md") -and (Test-Path "$S\animation-principles\SKILL.md") -and (Test-Path "$S\motion-art-direction\SKILL.md") -and (Test-Path "$S\animated-infographic\SKILL.md") -and (Test-Path "$S\chart-animation\SKILL.md")) "Motion skills"
Opc (Test-Path "$S\video-shotcraft\SKILL.md") "Video Shotcraft"
Opc ((Test-Path "$HOME\.claude\agents\agente-capa.md") -and (Test-Path "$HOME\.claude\agents\agente-publicacao.md") -and (Test-Path "$HOME\.claude\agents\revisor-final.md")) "Agentes da entrega (capa, legenda, revisão)"
Opc ((Test-Path "$S\reel-export\SKILL.md") -and (Test-Path "$S\brand-intake\SKILL.md")) "Motion Graphics Skills (charlie947)"
Opc ((Test-Path "$HOME\Constancy-Videos\.programa\earshot-venv\Scripts\earshot.exe") -and (Test-Path "$S\earshot\SKILL.md")) "Earshot (efeitos sonoros; sem ele, o Editor Magnético Pro usa os sons do pacote)"
Opc (Test-Path "$S\copy-effect\scripts\analyze.py") "Copy Effect (medir o estilo da referência; sem ele, o Editor Magnético Pro usa a medida própria)"
Opc ((Test-Path "$HOME\Constancy-Videos\.programa\eyes-venv\Scripts\eyes.exe") -and (Test-Path "$S\eyes\SKILL.md")) "Claude Eyes (assistir à referência; sem ele, o Editor Magnético Pro usa a medida própria)"
$mv = "$HOME\Constancy-Videos\.programa\manim-venv\Scripts\python.exe"
$temManim = $false; if (Test-Path $mv) { & $mv -c "import manim" 2>$null | Out-Null; $temManim = ($LASTEXITCODE -eq 0) }
Opc $temManim "Manim"
if (Test-Path "$S\blender-director\SKILL.md") { Write-Host "OK Blender Skills (cenas 3D realistas)" } else { Write-Host "OPCIONAL (não instalado) Cenas 3D realistas -> instalar-windows.ps1 -Blender" }
foreach ($d in "videos-brutos","projetos","exportacao","pedidos") { New-Item -ItemType Directory -Force -Path "$HOME\Constancy-Videos\$d" | Out-Null }
if ($ok) { Write-Host "TUDO OK" } else { Write-Host "FALTA INSTALAR ALGO (veja acima)"; exit 1 }
