# Editor Magnético Pro · instalador para Windows 10/11 (PowerShell).
# Rode:  powershell -ExecutionPolicy Bypass -File instalar-windows.ps1 [-Skill] [-Blender]
#   -Skill   coloca a skill do Editor Magnético Pro no Claude (%USERPROFILE%\.claude\skills\editor-magnetico-estudio)
#   -Blender OPCIONAL: Blender + Blender Skills + Blender MCP (cenas 3D realistas, ~1 GB). Só use se a pessoa disser sim.
# Se um item opcional falhar, aparece um aviso e a instalação continua.
param([switch]$Skill, [switch]$Blender)
$ErrorActionPreference = "Continue"
$PKG = (Resolve-Path "$PSScriptRoot\..").Path
$SKILLS = "$HOME\.claude\skills"
$PROG = "$HOME\Constancy-Videos\.programa"
$Avisos = @()
function Aviso($m) { Write-Host "aviso: $m"; $script:Avisos += $m }
function Tem($c) { $null -ne (Get-Command $c -ErrorAction SilentlyContinue) }
function Recarrega { $env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User") }
function Winget($id) { winget install -e --id $id --accept-package-agreements --accept-source-agreements --silent | Out-Null; Recarrega }

Write-Host "== Editor Magnético Pro 1.5.0: preparando seu Windows =="
if (-not (Tem winget)) { Write-Host "Falta o winget (Instalador de Aplicativo). Atualize o 'Instalador de Aplicativo' na Microsoft Store e rode de novo."; exit 1 }
foreach ($d in "videos-brutos","projetos","exportacao","cortes","pedidos",".programa") { New-Item -ItemType Directory -Force -Path "$HOME\Constancy-Videos\$d" | Out-Null }
New-Item -ItemType Directory -Force -Path $SKILLS, "$HOME\.claude\agents" | Out-Null

Write-Host "-- programas básicos (Node, FFmpeg, Python 3.12, yt-dlp, git)"
if (-not (Tem node))   { Winget OpenJS.NodeJS.LTS }
if (-not (Tem ffmpeg)) { Winget Gyan.FFmpeg }
if (-not (Tem git))    { Winget Git.Git }
if (-not (Tem yt-dlp)) { Winget yt-dlp.yt-dlp }
$temPy = $false; if (Tem py) { & py -3.12 -c "import sys" 2>$null; $temPy = ($LASTEXITCODE -eq 0) }; if (-not $temPy) { Winget Python.Python.3.12 }
if (-not (Tem node) -or -not (Tem ffmpeg)) { Write-Host "ERRO: o Node.js ou o FFmpeg não instalou. Feche e abra o Claude e rode de novo."; exit 1 }
# FFmpeg 8 ou mais novo (o 9 também serve), com o libx264 para a exportação H.264 em alta qualidade
$ffv = 0; if ((ffmpeg -version 2>$null | Select-Object -First 1) -match 'version n?(\d+)') { $ffv = [int]$Matches[1] }
if ($ffv -gt 0 -and $ffv -lt 8) { Write-Host "   FFmpeg $ffv é antigo: atualizando"; winget upgrade --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements | Out-Null }
if (-not ((ffmpeg -hide_banner -encoders 2>$null) -match 'libx264')) { Aviso "este FFmpeg não tem o libx264 (H.264); instale o Gyan.FFmpeg pelo winget" }
if (-not (Tem yt-dlp)) { Aviso "o yt-dlp não instalou (baixar vídeo por link)" }

Write-Host "-- motor de vídeo (HyperFrames) e navegador de renderização"
npx --yes hyperframes@0.9.81 browser ensure; if ($LASTEXITCODE -ne 0) { Aviso "o navegador do HyperFrames não instalou; rode de novo" }
Write-Host "-- modelo de transcrição em português (Parakeet, ~600 MB)"
npx --yes hyperframes@0.9.81 models install parakeet; if ($LASTEXITCODE -ne 0) { Aviso "o Parakeet não instalou; a transcrição vai usar o Whisper" }

Write-Host "-- motor 3D do Studio (motions premium e painel)"
npm install --silent --no-audit --no-fund --prefix "$PKG\skills\editor-magnetico-estudio\studio"; if ($LASTEXITCODE -ne 0) { Aviso "o motor 3D do Studio não instalou; rode de novo" }

Write-Host "-- cortes automáticos (corte-viral)"
$CV = "$SKILLS\corte-viral"
New-Item -ItemType Directory -Force -Path $CV | Out-Null
Get-ChildItem "$PKG\extras\corte-viral" | Where-Object { $_.Name -ne ".venv" } | Copy-Item -Recurse -Force -Destination $CV
if (-not (Test-Path "$CV\.venv\Scripts\python.exe")) { py -3.12 -m venv "$CV\.venv" }
if (Test-Path "$CV\.venv\Scripts\python.exe") {
  & "$CV\.venv\Scripts\python.exe" -m pip install --quiet --upgrade pip | Out-Null
  & "$CV\.venv\Scripts\python.exe" -m pip install --quiet -r "$CV\requirements.txt"; if ($LASTEXITCODE -ne 0) { Aviso "parte dos cortes automáticos não instalou" }
} else { Aviso "o ambiente Python dos cortes automáticos não foi criado" }
Copy-Item -Force "$CV\agentes\*.md" "$HOME\.claude\agents\" -ErrorAction SilentlyContinue

Write-Host "-- skills de motion, baixadas do GitHub (GSAP, motion-skills, video-shotcraft)"
$TMP = Join-Path $env:TEMP ("estudio-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Force -Path $TMP | Out-Null
function Baixa($repo, $nome, $versao = "HEAD") {   # zip do GitHub (codeload) -> $TMP\$nome\<pasta do repo>
  try {
    Invoke-WebRequest -UseBasicParsing -Uri "https://codeload.github.com/$repo/zip/$versao" -OutFile "$TMP\$nome.zip"
    Expand-Archive -Force "$TMP\$nome.zip" "$TMP\$nome"
    return (Get-ChildItem "$TMP\$nome" -Directory | Select-Object -First 1).FullName
  } catch { return $null }
}
function Copia($de, $para) { if (Test-Path $para) { Remove-Item -Recurse -Force $para }; Copy-Item -Recurse -Force $de $para }
$g = Baixa "greensock/gsap-skills" "gsap"
if ($g) { Get-ChildItem "$g\skills" -Directory | ForEach-Object { Copia $_.FullName "$SKILLS\$($_.Name)" } } else { Aviso "as skills do GSAP não baixaram" }
$m = Baixa "iart-ai/motion-skills" "motion"
if ($m) { foreach ($n in "talking-head-b-roll","animation-principles","motion-art-direction","animated-infographic","chart-animation") {
  if (Test-Path "$m\skills\$n") { Copia "$m\skills\$n" "$SKILLS\$n" } else { Aviso "a skill $n não veio no motion-skills" } } } else { Aviso "as motion-skills não baixaram" }
$v = Baixa "Vincentwei1021/video-shotcraft" "shotcraft"
if ($v) { foreach ($x in "demos","gallery","videos") { if (Test-Path "$v\$x") { Remove-Item -Recurse -Force "$v\$x" } }; Copia $v "$SKILLS\video-shotcraft" } else { Aviso "a skill video-shotcraft não baixou" }
Remove-Item -Recurse -Force $TMP -ErrorAction SilentlyContinue

Write-Host "-- Earshot (efeitos sonoros gerados em código), num ambiente separado"
$EV = "$PROG\earshot-venv"
if (-not (Test-Path "$EV\Scripts\python.exe")) { py -3.12 -m venv $EV }
if (Test-Path "$EV\Scripts\python.exe") {
  & "$EV\Scripts\python.exe" -m pip install --quiet --upgrade pip | Out-Null
  # do GitHub: o "earshot" do PyPI é OUTRO projeto
  & "$EV\Scripts\python.exe" -m pip install --quiet --upgrade "earshot @ git+https://github.com/Leonxlnx/earshot"; if ($LASTEXITCODE -ne 0) { Aviso "o Earshot não instalou; o Editor Magnético Pro usa os sons do pacote" }
} else { Aviso "o ambiente do Earshot não foi criado; o Editor Magnético Pro usa os sons do pacote" }
$TMP = Join-Path $env:TEMP ("estudio-" + [guid]::NewGuid().ToString("N")); New-Item -ItemType Directory -Force -Path $TMP | Out-Null
$es = Baixa "Leonxlnx/earshot" "earshot"
if ($es) { foreach ($n in "earshot","real-sound") { if (Test-Path "$es\skills\$n") { Copia "$es\skills\$n" "$SKILLS\$n" } } } else { Aviso "as skills do Earshot não baixaram" }
Write-Host "-- Motion Graphics Skills (charlie947, MIT): marca, exportação para Reels e referência para motion"
$mg = Baixa "charlie947/motion-graphics-skills" "mgs"
if ($mg) { Get-ChildItem -Path $mg -Filter SKILL.md -Recurse -Depth 3 | ForEach-Object { $d = $_.Directory.FullName; if ($d -ne $mg) { Copia $d "$SKILLS\$($_.Directory.Name)" } } } else { Aviso "as Motion Graphics Skills não baixaram (opcionais)" }
Remove-Item -Recurse -Force $TMP -ErrorAction SilentlyContinue

Write-Host "-- Copiar o estilo de uma referência (Copy Effect e Claude Eyes, MIT)"
# versões fixas, já revisadas; para atualizar, revise o código novo e troque o número
$CE_V = "c9a4449d167ee802ec116cfc7066e1843bc02e6b"
$EYES_V = "a5409613b2bfba96147efbebb6c92b400fe305c8"
$TMP = Join-Path $env:TEMP ("estudio-" + [guid]::NewGuid().ToString("N")); New-Item -ItemType Directory -Force -Path $TMP | Out-Null
$ce = Baixa "ishaanobvious/copy-effect" "ce" $CE_V
if ($ce) { Copia $ce "$SKILLS\copy-effect" } else { Aviso "o Copy Effect não baixou; o modo referência usa a medida do Editor Magnético Pro" }
Remove-Item -Recurse -Force $TMP -ErrorAction SilentlyContinue
$YV = "$PROG\eyes-venv"
if (-not (Test-Path "$YV\Scripts\python.exe")) { py -3.12 -m venv $YV }
if (Test-Path "$YV\Scripts\python.exe") {
  & "$YV\Scripts\python.exe" -m pip install --quiet --upgrade pip | Out-Null
  # sem "eyes setup --fix": ele mexeria no FFmpeg do computador
  & "$YV\Scripts\python.exe" -m pip install --quiet --upgrade "claude-eyes @ https://codeload.github.com/moritzkremb/claude-eyes/zip/$EYES_V"
  if ($LASTEXITCODE -eq 0) { & "$YV\Scripts\eyes.exe" install-skill --to $SKILLS | Out-Null } else { Aviso "o Claude Eyes não instalou; o modo referência usa a medida do Editor Magnético Pro" }
} else { Aviso "o ambiente do Claude Eyes não foi criado (opcional)" }

Write-Host "-- Manim (animações matemáticas), num ambiente separado"
$MV = "$PROG\manim-venv"
if (-not (Test-Path "$MV\Scripts\python.exe")) { py -3.12 -m venv $MV }
if (Test-Path "$MV\Scripts\python.exe") {
  & "$MV\Scripts\python.exe" -m pip install --quiet --upgrade pip | Out-Null
  & "$MV\Scripts\python.exe" -m pip install --quiet manim; if ($LASTEXITCODE -ne 0) { Aviso "o Manim não instalou (opcional)" }
} else { Aviso "o ambiente do Manim não foi criado (opcional)" }

if ($Skill) {   # instalação pelo PDF: coloca a skill (já com o motor 3D e o painel) no Claude
  Write-Host "-- skill do Editor Magnético Pro"
  $SK = "$SKILLS\editor-magnetico-estudio"
  $chave = if (Test-Path "$SK\studio\chaves-estudio.json") { Get-Content -Raw "$SK\studio\chaves-estudio.json" } else { "{}" }
  Copia "$PKG\skills\editor-magnetico-estudio" $SK
  New-Item -ItemType Directory -Force "$HOME\.claude\agents" | Out-Null; Copy-Item -Force "$PKG\agents\*.md" "$HOME\.claude\agents\" -ErrorAction SilentlyContinue
  Set-Content -Path "$SK\studio\chaves-estudio.json" -Value $chave -Encoding UTF8
  # comando /editor-magnetico: abre a página do Editor Magnético Pro direto no navegador
  New-Item -ItemType Directory -Force "$HOME\.claude\commands" | Out-Null
  (Get-Content -Raw "$PKG\commands\editor-magnetico.md" -Encoding UTF8).Replace('<skill>', $SK).Replace('python3 ', 'python ') | Set-Content -Path "$HOME\.claude\commands\editor-magnetico.md" -Encoding UTF8
}

if ($Blender) {   # OPCIONAL: Blender + Blender Skills (MIT) + Blender MCP (GPL-3), tudo baixado dos sites deles
  Write-Host "-- Cenas 3D realistas (Blender, opcional)"
  $temBl = (Get-ChildItem "$env:ProgramFiles\Blender Foundation" -Recurse -Filter blender.exe -ErrorAction SilentlyContinue | Select-Object -First 1)
  if (-not $temBl) { Winget BlenderFoundation.Blender }
  if (-not (Tem uvx)) { Winget astral-sh.uv }
  $TMP = Join-Path $env:TEMP ("estudio-" + [guid]::NewGuid().ToString("N")); New-Item -ItemType Directory -Force -Path $TMP | Out-Null
  $bs = Baixa "arjun988/blender-skills" "blender"
  if ($bs) { Get-ChildItem "$bs\.claude\skills" -Directory | ForEach-Object { Copia $_.FullName "$SKILLS\$($_.Name)" } } else { Aviso "as Blender Skills não baixaram" }
  Remove-Item -Recurse -Force $TMP -ErrorAction SilentlyContinue
  New-Item -ItemType Directory -Force -Path "$PROG\blender-mcp" | Out-Null
  try { Invoke-WebRequest -UseBasicParsing -Uri "https://raw.githubusercontent.com/ahujasid/blender-mcp/main/addon.py" -OutFile "$PROG\blender-mcp\addon.py" } catch { Aviso "o complemento do Blender MCP não baixou" }
  if (Tem claude) { claude mcp get blender *> $null; if ($LASTEXITCODE -ne 0) { claude mcp add blender --scope user -- uvx blender-mcp } }
  else { Aviso "registre o MCP do Blender no Claude: claude mcp add blender --scope user -- uvx blender-mcp" }
  Write-Host "   Falta 1 passo seu no Blender: Edit > Preferences > Add-ons > Install from Disk > $PROG\blender-mcp\addon.py,"
  Write-Host "   ligue 'Blender MCP' e, na barra lateral (tecla N) > BlenderMCP, clique em 'Connect to Claude'."
}

& "$PSScriptRoot\verificar.ps1"
Write-Host ""
if ($Avisos.Count -gt 0) { Write-Host "Instalado com avisos:"; $Avisos | ForEach-Object { Write-Host "  - $_" } }
Write-Host "Pronto! Abra uma conversa nova no Claude Code e digite:  /editor-magnetico"
