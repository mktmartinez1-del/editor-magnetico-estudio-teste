"""Renderiza as prévias do banco de motion e monta a galeria.
uso: python3 banco.py <pasta_saida> [m01 m02 ...]   (sem ids = todos os templates; 'galeria' = só a página)
Para cada motion gera: <id>_cheia.mp4 (tema da vez) e <id>_dividido.mp4 (outro tema), e depois galeria.html.
"""
import sys, subprocess, pathlib, json, re
from concurrent.futures import ThreadPoolExecutor
S = pathlib.Path(__file__).resolve().parent.parent
OUT = pathlib.Path(sys.argv[1]).resolve(); OUT.mkdir(parents=True, exist_ok=True)
ids = sys.argv[2:]
TEMAS = ['claro-laranja', 'escuro-laranja', 'neon-azul', 'areia-dourado', 'cinema-vermelho', 'aurora-roxo', 'monocromatico']
tpls = sorted(p for p in (S / 'templates').glob('m*.html') if not ids or p.name.split('-')[0] in ids)
if ids == ['galeria']: tpls = []  # só refaz a galeria

def job(a):
    i, p = a; mid = p.name.split('-')[0]; t1 = TEMAS[i % len(TEMAS)]; t2 = TEMAS[(i + 1) % len(TEMAS)]
    res = []
    for fmt, tema in (('cheia', t1), ('dividido', t2)):
        o = OUT / f'{p.stem}_{fmt}.mp4'
        r = subprocess.run(['node', str(S / 'motor/render3d.js'), str(p), str(o), '30', f'tema={tema}&formato={fmt}'], capture_output=True, text=True)
        res.append((fmt, tema, r.returncode, (r.stderr or '')[-300:]))
        if r.returncode == 0:
            subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', '2.5', '-i', str(o), '-frames:v', '1', '-vf', 'scale=360:-1', str(o.with_suffix('.jpg'))])
    return p.stem, res

with ThreadPoolExecutor(3) as ex:
    for stem, res in ex.map(job, enumerate(tpls)):
        print(stem, [(f, t, c) for f, t, c, e in res], *[e for *_, c, e in res if c])

# galeria
itens = []
for p in sorted((S / 'templates').glob('m*.html')):
    nome = re.search(r'<title>(.*?)</title>', p.read_text()).group(1)
    itens.append((p.stem, nome))
cards = ''.join(f'''<div class="c"><h3>{n}</h3><div class="v"><video src="{s}_cheia.mp4" muted loop autoplay playsinline></video><div class="dv"><video src="{s}_dividido.mp4" muted loop autoplay playsinline></video><div class="ps"><i></i><span>a pessoa aparece aqui</span></div></div></div><code>{s}</code></div>''' for s, n in itens)
(OUT / 'galeria.html').write_text(f'''<!doctype html><html><head><meta charset="utf-8"><title>Banco de Motion · Editor Magnético Studio</title>
<style>body{{margin:0;background:#F6F3EE;font-family:-apple-system,Manrope,sans-serif;color:#14110F}}h1{{margin:40px 48px 6px;font-size:40px;letter-spacing:-.03em}}p{{margin:0 48px 30px;color:#6B625B}}
.g{{display:grid;grid-template-columns:repeat(auto-fill,minmax(420px,1fr));gap:26px;padding:0 48px 60px}}.c{{background:#fff;border-radius:26px;padding:18px;box-shadow:0 20px 50px rgba(60,40,20,.10)}}
.c h3{{margin:4px 6px 12px;font-size:20px}}.v{{display:flex;gap:10px}}.v>video{{width:50%;border-radius:14px;background:#000;aspect-ratio:9/16;object-fit:cover}}
.dv{{width:50%;aspect-ratio:9/16;border-radius:14px;overflow:hidden;display:flex;flex-direction:column;background:#1b1714}}.dv video{{width:100%;height:50%;object-fit:cover;display:block}}
.ps{{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:10px;background:linear-gradient(#2a2420,#14110f);color:#a39488;font-size:12px;font-weight:600}}
.ps i{{width:46px;height:46px;border-radius:50%;background:#4a403a;box-shadow:0 58px 0 22px #4a403a;margin-bottom:34px}}code{{display:block;margin:10px 6px 0;color:#FF7900;font-size:13px}}</style></head>
<body><h1>Banco de Motion · Editor Magnético Studio</h1><p>{len(itens)} motions. À esquerda, tela cheia; à direita, dividido (o motion fica em cima e a pessoa embaixo). Cada um funciona em 7 temas e também transparente.</p><div class="g">{cards}</div></body></html>''')
print('galeria', OUT / 'galeria.html')
