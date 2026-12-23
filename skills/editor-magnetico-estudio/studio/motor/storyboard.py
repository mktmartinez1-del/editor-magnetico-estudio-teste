"""Editor Magnético Estúdio · storyboard antes de renderizar.
Mostra cada bloco do blocos.json como quadros parados já encaixados na pessoa (dividido, tela cheia ou transparente),
com o que ela fala naquele trecho, para aprovar ANTES de gastar tempo renderizando os motions.

uso: python3 storyboard.py blocos.json        → <pasta do json>/storyboard/index.html (abra para a pessoa)
Na página, cada bloco tem Aprovar · Refazer (com o que mudar) · Outra ideia. O botão "Copiar para o Claude"
monta a mensagem com as decisões; a pessoa cola no chat. Ajuste o blocos.json, rode de novo e só depois do
"aprovado" rode o compor.py.
"""
import json, sys, pathlib, subprocess, html, re
from preencher import preencher
from compor import arquivos
AQUI = pathlib.Path(__file__).resolve().parent
e = html.escape

def ff(*a):
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', *map(str, a)], check=True)

def quadro_pessoa(video, t, out):
    ff('-ss', f'{t:.2f}', '-i', video, '-frames:v', '1', '-vf', 'scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920', out)

def compor_quadro(modo, b, motion, pessoa, out):
    if modo == 'dividido':
        ff('-i', motion, '-i', pessoa, '-filter_complex',
           '[0]scale=1080:960:force_original_aspect_ratio=increase,crop=1080:960[m];[1]crop=1080:960:0:432[p];[m][p]vstack,scale=360:640', out)
    elif modo == 'transparente':
        s = float(b.get('escala', 1)); cy = float(b.get('centro_y', 380 if b.get('posicao') == 'topo' else 960))
        ff('-i', pessoa, '-i', motion, '-filter_complex',
           f'[1]scale=iw*{s}:-1[m];[0][m]overlay=(W-w)/2:{cy}-h/2,scale=360:640', out)
    elif motion:
        ff('-i', motion, '-vf', 'scale=360:640:force_original_aspect_ratio=increase,crop=360:640', out)
    else:
        ff('-i', pessoa, '-vf', 'scale=360:640', out)

def palavras(cfg, base, video):
    for c in [cfg.get('transcricao'), '../assets/transcript.json', '../transcript.json', 'transcript.json']:
        if c and (base / c).exists():
            w = json.load(open(base / c)); return w.get('words', w) if isinstance(w, dict) else w
    p = pathlib.Path(video).parent.parent / 'transcript.json'
    if p.exists():
        w = json.load(open(p)); return w.get('words', w) if isinstance(w, dict) else w
    return []

def main(cfg_path):
    cfg_path = pathlib.Path(cfg_path).resolve(); cfg = json.load(open(cfg_path)); base = cfg_path.parent
    sb = base / 'storyboard'; sb.mkdir(exist_ok=True)
    video = str((base / cfg['video']).resolve()); tema = cfg.get('tema', 'escuro-laranja')
    jobs, idx = [], {}
    for i, b in enumerate(cfg['blocos']):
        if 'template' in b:
            modo = b.get('modo', 'cheia'); fmt = {'dividido': 'dividido', 'transparente': 'transparente'}.get(modo, 'cheia')
            h = sb / f'{i:02d}_{b["template"]}.html'; preencher(b['template'], arquivos(b.get('conteudo', {}), base), h)
            idx[i] = len(jobs); jobs.append({'html': str(h), 'query': f"tema={b.get('tema', tema)}&formato={fmt}", 'fracs': [0.4, 0.85], 'saida': str(sb / f'{i:02d}_m')})
    res = []
    if jobs:
        (sb / 'jobs.json').write_text(json.dumps(jobs))
        r = subprocess.run(['node', str(AQUI / 'storyboard.js'), str(sb / 'jobs.json')], capture_output=True, text=True, cwd=AQUI.parent)
        if r.returncode: sys.exit(r.stderr[-2000:])
        res = json.loads(r.stdout.strip().splitlines()[-1])
    W = palavras(cfg, base, video); cards = []
    for i, b in enumerate(cfg['blocos']):
        modo = b.get('modo', 'cheia'); t0 = float(b['inicio'])
        if i in idx:
            info = res[idx[i]]; d = info['dur']; motions = info['arquivos']
        elif b.get('motion'):
            m = str((base / b['motion']).resolve())
            d = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', m]).decode())
            motions = []
            for k, f in enumerate([0.4, 0.85]):
                o = sb / f'{i:02d}_m_{"ab"[k]}.png'; ff('-ss', f'{d * f:.2f}', '-i', m, '-frames:v', '1', o); motions.append(str(o))
        else:
            d = float(b.get('dur', 2.5)); motions = [None, None]
        fotos = []
        for k, (f, m) in enumerate(zip([0.4, 0.85], motions)):
            pes = sb / f'.p{i:02d}{k}.png'; quadro_pessoa(video, t0 + d * f, pes)
            o = sb / f'{i:02d}_{"ab"[k]}.jpg'; compor_quadro(modo if m else 'pessoa', b, m, str(pes), o); pes.unlink(); fotos.append(o.name)
        fala = ' '.join(w['text'] for w in W if t0 - .05 <= w['start'] < t0 + d)
        nome = b.get('template') or b.get('efeito') or pathlib.Path(b.get('motion', '')).stem
        c = b.get('conteudo', {})
        resumo = ' · '.join(str(v).replace('*', '') for k, v in c.items() if isinstance(v, str) and k not in ('icone',) and not str(v).lower().endswith(('.jpg', '.png', '.jpeg', '.webp')))[:160]
        cards.append(f'''<article data-i="{i + 1}"><header><b>Bloco {i + 1}</b><span>{t0:.1f}s–{t0 + d:.1f}s · {e(nome)} · {e(modo if 'efeito' not in b else 'efeito na pessoa')}</span></header>
<div class="fotos">{''.join(f'<img src="{f}">' for f in fotos)}</div>
<p class="fala">“{e(fala) or '(sem fala)'}”</p>{f'<p class="txt">{e(resumo)}</p>' if resumo else ''}
<div class="acoes"><button data-a="ok">Aprovar</button><button data-a="refazer">Refazer</button><button data-a="outra">Outra ideia</button></div>
<textarea placeholder="O que mudar neste bloco? (texto, cor, motion, tempo…)"></textarea></article>''')
    proj = base.parent.name if base.name == 'studio' else base.name
    pagina = f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Storyboard · {e(proj)}</title><style>
*{{box-sizing:border-box}}body{{margin:0;background:#090B0A;color:#E7E9EC;font:15px/1.5 Inter,system-ui,sans-serif}}
.topo{{position:sticky;top:0;z-index:3;background:rgba(9,11,10,.94);border-bottom:1px solid #1d2321;padding:14px 26px;display:flex;gap:14px;align-items:center;flex-wrap:wrap}}
.topo h1{{font-size:20px;margin:0 auto 0 0}}.topo h1 b{{color:#CEFA20}}
button{{background:#121614;color:#E7E9EC;border:1px solid #2a3130;border-radius:99px;padding:8px 15px;font:600 13.5px Inter,system-ui;cursor:pointer}}
button.on{{background:#CEFA20;color:#090B0A;border-color:#CEFA20}}.cta{{background:#CEFA20;color:#090B0A;border-color:#CEFA20}}
main{{display:grid;grid-template-columns:repeat(auto-fill,minmax(360px,1fr));gap:18px;padding:22px 26px;max-width:1500px;margin:0 auto}}
article{{background:#121614;border:1px solid #23292A;border-radius:16px;padding:14px}}article.ok{{border-color:#CEFA20}}
article header{{display:flex;flex-direction:column;margin-bottom:10px}}article header span{{color:#8b9199;font-size:13px}}
.fotos{{display:grid;grid-template-columns:1fr 1fr;gap:8px}}.fotos img{{width:100%;border-radius:10px;display:block}}
.fala{{color:#C9CDD2;font-style:italic;margin:10px 0 4px}}.txt{{color:#8b9199;font-size:13px;margin:0 0 8px}}
.acoes{{display:flex;gap:6px;flex-wrap:wrap}}textarea{{display:none;width:100%;margin-top:8px;background:#090B0A;color:#E7E9EC;border:1px solid #2a3130;border-radius:10px;padding:8px;font:14px Inter,system-ui;min-height:62px}}
article.refazer textarea{{display:block}}#aviso{{color:#CEFA20;font-weight:600}}
</style></head><body><div class="topo"><h1>Storyboard <b>· {e(proj)}</b></h1><span id="aviso"></span>
<button id="todos">Aprovar todos</button><button class="cta" id="copiar">Copiar para o Claude</button></div>
<main>{''.join(cards)}</main><script>
const A=[...document.querySelectorAll('article')];
A.forEach(a=>a.querySelectorAll('[data-a]').forEach(bt=>bt.onclick=()=>{{a.dataset.v=bt.dataset.a;a.className=bt.dataset.a;
 a.querySelectorAll('[data-a]').forEach(x=>x.classList.toggle('on',x===bt));if(bt.dataset.a==='refazer')a.querySelector('textarea').focus();}}));
document.getElementById('todos').onclick=()=>A.forEach(a=>a.querySelector('[data-a=ok]').click());
document.getElementById('copiar').onclick=async()=>{{
 const l=A.map(a=>{{const i=a.dataset.i,v=a.dataset.v,t=a.querySelector('textarea').value.trim();
  return v==='ok'?`Bloco ${{i}}: aprovado`:v==='refazer'?`Bloco ${{i}}: REFAZER: ${{t||'(sem detalhe)'}}`:v==='outra'?`Bloco ${{i}}: OUTRA IDEIA (troque o motion)`:`Bloco ${{i}}: sem resposta`;}});
 const tudo=A.every(a=>a.dataset.v==='ok');
 const msg=`Storyboard {e(proj)} (${{'{cfg_path}'.replace(/\\\\/g,'/')}}):\\n`+l.join('\\n')+(tudo?'\\nTudo aprovado: pode renderizar.':'');
 try{{await navigator.clipboard.writeText(msg)}}catch(e){{const x=document.createElement('textarea');x.value=msg;document.body.append(x);x.select();document.execCommand('copy');x.remove();}}
 document.getElementById('aviso').textContent='Copiado! Cole no Claude.';}};
</script></body></html>'''
    (sb / 'index.html').write_text(pagina); print('ok', sb / 'index.html')

if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(sys.argv[1])
