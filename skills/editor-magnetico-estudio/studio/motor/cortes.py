"""Editor Magnético Estúdio · aba Cortes.
Liga o pedido do painel (aba Cortes) ao cortador de verdade: a skill corte-viral.

Fluxo do painel (simples): a pessoa só manda o vídeo ou o link. Tudo o resto é automático:
  1. baixa/abre o vídeo  2. acha SÓ os melhores cortes (sem meta de quantidade)  3. entrega em 9:16 SEM edição
  4. a pessoa escolhe os cortes e o estilo  5. só então cada corte escolhido é editado (compor.py / editor).

uso: python3 cortes.py <link ou arquivo>      (YouTube, Google Drive, Dropbox, Vimeo, link direto ou caminho local)
     python3 cortes.py pedido.json           (formato antigo, ainda aceito)
pedido.json = {
  "fonte": "https://youtube.com/watch?v=…"  ou  "/caminho/podcast.mp4",
  "tipos": ["Gancho forte", "Pergunta e resposta", "Frase de impacto", "Passo a passo"],
  "duracao": "30 a 60 s",                   # "até 30 s" | "30 a 60 s" | "60 a 90 s"
  "quantidade": 5,                          # ou "Automático"
  "enquadramento": "Rosto de quem fala",    # | "Dois na tela" | "Centro fixo"
  "pasta": "~/Constancy-Videos/cortes"      # opcional
}
O que faz: baixa o link (yt-dlp, até 1080p) ou usa o arquivo, escreve o 00-brief.yaml com as escolhas
e abre a run da corte-viral (vch init). Depois o Claude segue as fases da skill com --run <RUN_DIR>,
respeitando o brief. Cada corte sai em 9:16 limpo; o botão "Enfeitar" leva o corte para o compor.py.
"""
import json, re, subprocess, sys, pathlib, datetime

CV = pathlib.Path.home() / '.claude/skills/corte-viral'
VCH = CV / 'vch'
if sys.platform.startswith('win'):  # no Windows não há bash: chama o vch.py pela venv da skill
    VCH_CMD = [str(CV / '.venv/Scripts/python.exe'), str(CV / 'scripts/vch.py')]
else:
    VCH_CMD = [str(VCH)]
import shutil
YTDLP = shutil.which('yt-dlp') or str(pathlib.Path.home() / '.local/bin/yt-dlp')

# tipo de corte do painel → perfis narrativos da corte-viral (config/profiles)
PERFIS = {
    'gancho forte': ['revelation', 'fast_answer'],
    'pergunta e resposta': ['fast_answer', 'authority'],
    'frase de impacto': ['authority', 'opinion'],
    'passo a passo': ['tutorial'],
    'história': ['story', 'transformation'],
    'opinião forte': ['contrarian', 'conflict', 'opinion'],
}
DURACAO = {'até 30 s': [15, 30], '30 a 60 s': [30, 60], '60 a 90 s': [60, 90], 'auto': [20, 75]}
ENQUADRAMENTO = {
    'automático': {'layout': 'auto', 'autoframe': True, 'nota': '1 pessoa no plano → cover seguindo o rosto; 2 ou mais conversando → split com um rosto em cima e outro embaixo'},
    'rosto de quem fala': {'layout': 'cover', 'autoframe': True, 'nota': 'crop 9:16 seguindo o locutor ativo'},
    'dois na tela': {'layout': 'split', 'autoframe': True, 'nota': 'split quando 2–3 pessoas dividem o plano; cover no resto'},
    'centro fixo': {'layout': 'cover', 'autoframe': False, 'nota': 'crop reto no centro, sem seguir ninguém'},
}

def ler_pedido(arg):
    a = str(arg).strip()
    if re.match(r'https?://', a) and '\n' not in a: return {'fonte': a}
    p = pathlib.Path(a).expanduser()
    if p.exists() and p.suffix.lower() in ('.mp4', '.mov', '.m4v', '.mkv', '.webm'): return {'fonte': str(p)}
    if p.exists() and p.suffix == '.json': return json.load(open(p))
    # texto copiado do painel: "Fonte: …\nTipos: a, b\nDuração: …\nQuantidade: …\nEnquadramento: …"
    d = {}
    for linha in str(arg).splitlines():
        if ':' not in linha: continue
        k, v = linha.split(':', 1); k = k.strip().lower(); v = v.strip()
        if k.startswith('fonte'): d['fonte'] = v
        elif k.startswith('tipos'): d['tipos'] = [x.strip() for x in v.split(',') if x.strip()]
        elif k.startswith('dura'): d['duracao'] = v
        elif k.startswith('quant'): d['quantidade'] = int(v) if v.isdigit() else v
        elif k.startswith('enquad'): d['enquadramento'] = v
        elif k.startswith('pasta'): d['pasta'] = v
    return d

def normalizar(url):
    m = re.search(r'drive\.google\.com/(?:file/d/|open\?id=|uc\?(?:export=download&)?id=)([\w-]+)', url)
    if m: return f'https://drive.google.com/file/d/{m.group(1)}/view'
    if 'dropbox.com' in url: return re.sub(r'([?&])dl=0', r'\1dl=1', url) if 'dl=0' in url else url + ('&' if '?' in url else '?') + 'dl=1'
    return url

def baixar(url, pasta):
    pasta.mkdir(parents=True, exist_ok=True)
    url = normalizar(url)
    if 'dropbox.com' in url or re.search(r'\.(mp4|mov|m4v|mkv|webm)(\?|$)', url, re.I):
        destino = pasta / 'video.mp4'
        r = subprocess.run(['curl', '-L', '--fail', '-s', '-o', str(destino), url], capture_output=True, text=True)
        if r.returncode == 0 and destino.stat().st_size > 100_000: return destino
    out = subprocess.run([str(YTDLP), '-f', 'bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080]/b', '--merge-output-format', 'mp4',
                          '-o', str(pasta / '%(title).80s.%(ext)s'), '--print', 'after_move:filepath', '--no-playlist', url],
                         capture_output=True, text=True)
    if out.returncode != 0: sys.exit('não consegui baixar o link (no Google Drive, o arquivo precisa estar como "qualquer pessoa com o link"):\n' + out.stderr[-800:])
    return pathlib.Path(out.stdout.strip().splitlines()[-1])

def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    d = ler_pedido(sys.argv[1])
    fonte = d.get('fonte', '').strip()
    if not fonte: sys.exit('o pedido não tem fonte (link do YouTube ou caminho do vídeo)')
    tipos = [t.lower() for t in d.get('tipos') or list(PERFIS)]
    dur = DURACAO.get(str(d.get('duracao', 'auto')).lower(), DURACAO['auto'])
    qtd = d.get('quantidade', 'Automático'); teto = 0 if str(qtd).lower().startswith('auto') else int(qtd)
    enq = ENQUADRAMENTO.get(str(d.get('enquadramento', 'automático')).lower(), ENQUADRAMENTO['automático'])
    nome = datetime.date.today().isoformat() + '_cortes'
    base = pathlib.Path(d.get('pasta') or '~/Constancy-Videos/cortes').expanduser() / nome
    link = bool(re.match(r'https?://', fonte))
    if not link and not pathlib.Path(fonte).expanduser().exists(): sys.exit(f'vídeo não encontrado: {fonte}')
    base.mkdir(parents=True, exist_ok=True)
    video = baixar(fonte, base / 'fonte') if link else pathlib.Path(fonte).expanduser().resolve()
    perfis = sorted({p for t in tipos for p in PERFIS.get(t, [])})
    brief = base / 'brief.yaml'
    brief.write_text('\n'.join([
        '# Pedido da aba Cortes do Editor Magnético Estúdio. A corte-viral respeita isto nas fases 1 e 3.',
        'origem: painel-estudio',
        f'fonte: "{fonte}"',
        'tipos: [' + ', '.join(f'"{t}"' for t in tipos) + ']',
        'perfis_preferidos: [' + ', '.join(perfis) + ']',
        f'duracao_segundos: [{dur[0]}, {dur[1]}]',
        f'quantidade: {"automatico" if teto == 0 else teto}  # teto, nunca meta',
        f'enquadramento: "{d.get("enquadramento", "Automático")}"',
        f'layout: {enq["layout"]}',
        f'autoframe: {"true" if enq["autoframe"] else "false"}',
        f'nota_enquadramento: "{enq["nota"]}"',
        'plataforma: instagram-reels',
        'criterio: so_os_melhores  # entregue só os cortes que se sustentam sozinhos e têm gancho forte; poucos e bons, sem meta de quantidade',
        'entrega: cortes_limpos_9x16  # SEM legenda, motion ou efeito. A pessoa escolhe primeiro; a edição vem depois, no estilo escolhido',
        'ficha_por_corte: [titulo, nota_0_10, motivo, duracao, pessoas_no_plano]', '']))
    cmd = VCH_CMD + ['init', str(video), '--mode', 'full', '--platform', 'instagram-reels', '--brief', str(brief), '--workspace', str(base / 'runs')]
    if teto: cmd += ['--max-clips', str(teto)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0: sys.exit('vch init falhou:\n' + (r.stderr or r.stdout)[-800:])
    run = re.search(r'RUN_DIR=(.+)', r.stdout).group(1).strip()
    print(json.dumps({'run': run, 'video': str(video), 'pasta': str(base), 'perfis': perfis, 'duracao': dur, 'teto': teto, 'layout': enq['layout']}, ensure_ascii=False))
    print(f'PRÓXIMO: skill corte-viral com --run {run} (fase 1 → 4), respeitando 00-brief.yaml')

if __name__ == '__main__': main()
