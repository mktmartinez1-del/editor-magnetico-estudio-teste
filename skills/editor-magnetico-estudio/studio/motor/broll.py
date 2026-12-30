"""Editor Magnético Pro · imagens de apoio grátis (B-roll) do Pexels e do Pixabay.
Ambos liberam uso comercial. O Pexels parou de emitir chaves novas (dez/2026); o Editor Magnético Pro usa o Pixabay com a chave do produto.

uso:
  (sem chave: use uma chave grátis sua do Pixabay, em pixabay.com/api/docs, com o comando "chave" abaixo)
  python3 broll.py chave pixabay <CHAVE>           # opcional: chave própria em ~/Constancy-Videos/chaves.json
  python3 broll.py chave-estudio pixabay <CHAVE>   # só para o dono do produto: grava a chave que vai no pacote
  python3 broll.py status                          # mostra quais chaves existem
  python3 broll.py buscar "<termos em inglês>" --projeto <pasta> [--n 4] [--dur 2.5] [--nome cafe]
      → baixa as N melhores opções (prefere vertical e HD), corta para 1080x1920 com a duração pedida em
        <projeto>/assets/broll/<nome>_1.mp4 ... e gera <projeto>/assets/broll/index.html para a pessoa escolher.

Depois use no blocos.json do compor.py como um motion comum:
  {"inicio": 7.4, "motion": "../assets/broll/cafe_2.mp4", "modo": "cheia"}      (ou "dividido": B-roll em cima, pessoa embaixo)
Busque em inglês (os acervos acham muito mais): "coffee shop barista", "miami aerial", "woman typing laptop".
"""
import json, os, re, sys, pathlib, subprocess, urllib.request, urllib.parse, html
CH = pathlib.Path.home() / 'Constancy-Videos/chaves.json'          # chave própria do aluno (opcional)
PRODUTO = pathlib.Path(__file__).resolve().parent.parent / 'chaves-estudio.json'   # chave do Editor Magnético Pro, já vem no pacote
CACHE = pathlib.Path.home() / 'Constancy-Videos/.cache-broll'        # o Pixabay pede para guardar cada busca por 24 h
UA = {'User-Agent': 'EditorMagneticoEstudio/1.0'}
e = html.escape

def chaves():
    k = json.loads(PRODUTO.read_text()) if PRODUTO.exists() else {}
    if CH.exists(): k.update(json.loads(CH.read_text()))
    k.setdefault('pexels', os.environ.get('PEXELS_API_KEY', '')); k.setdefault('pixabay', os.environ.get('PIXABAY_API_KEY', ''))
    return {a: b for a, b in k.items() if b}

def get(url, headers=None):
    import hashlib, time
    CACHE.mkdir(parents=True, exist_ok=True)
    c = CACHE / (hashlib.sha1(url.encode()).hexdigest() + '.json')
    if c.exists() and time.time() - c.stat().st_mtime < 86400: return json.loads(c.read_text())
    with urllib.request.urlopen(urllib.request.Request(url, headers={**UA, **(headers or {})}), timeout=30) as r:
        d = json.loads(r.read())
    c.write_text(json.dumps(d)); return d

def pexels(q, n, key):
    d = get('https://api.pexels.com/videos/search?' + urllib.parse.urlencode({'query': q, 'per_page': max(n * 3, 10), 'size': 'medium'}), {'Authorization': key})
    out = []
    for v in d.get('videos', []):
        fs = [f for f in v.get('video_files', []) if f.get('width') and f.get('height') and f.get('file_type') == 'video/mp4']
        if not fs: continue
        alvo = sorted(fs, key=lambda f: (abs(min(f['width'], f['height']) - 1080), -f['width'] * f['height']))[0]
        out.append({'fonte': 'Pexels', 'url': alvo['link'], 'w': alvo['width'], 'h': alvo['height'], 'dur': v.get('duration', 0),
                    'pagina': v.get('url'), 'autor': (v.get('user') or {}).get('name', '')})
    return out

def pixabay(q, n, key):
    d = get('https://pixabay.com/api/videos/?' + urllib.parse.urlencode({'key': key, 'q': q[:100], 'per_page': max(n * 3, 10), 'safesearch': 'true'}))
    out = []
    for h in d.get('hits', []):
        vs = [x for x in (h.get('videos') or {}).values() if x.get('url') and x.get('width')]
        if not vs: continue
        alvo = sorted(vs, key=lambda f: (abs(min(f['width'], f['height']) - 1080), -f['width'] * f['height']))[0]
        out.append({'fonte': 'Pixabay', 'url': alvo['url'], 'w': alvo['width'], 'h': alvo['height'], 'dur': h.get('duration', 0),
                    'pagina': h.get('pageURL'), 'autor': h.get('user', '')})
    return out

def nota(c, dur):
    vertical = c['h'] > c['w']; hd = min(c['w'], c['h']) >= 720
    return (2 if vertical else 0) + (1 if hd else 0) + (1 if c['dur'] >= dur + 1 else 0)

def buscar(q, projeto, n=4, dur=2.5, nome=None):
    k = chaves()
    if not k: sys.exit('Falta a chave grátis do Pexels ou do Pixabay. Veja "chave" no começo deste arquivo.')
    cands, erros = [], []
    for fonte, fn in (('pexels', pexels), ('pixabay', pixabay)):
        if fonte in k:
            try: cands += fn(q, n, k[fonte])
            except Exception as ex: erros.append(f'{fonte}: {ex}')
    if not cands: sys.exit('Nada encontrado. ' + ' | '.join(erros) + ' Tente outros termos em inglês.')
    # intercala as fontes e prefere vertical/HD/longo o bastante
    cands.sort(key=lambda c: -nota(c, dur))
    pasta = pathlib.Path(projeto) / 'assets/broll'; pasta.mkdir(parents=True, exist_ok=True)
    nome = nome or re.sub(r'[^a-z0-9]+', '-', q.lower()).strip('-')[:24]
    feitos = []
    for c in cands:
        if len(feitos) >= n: break
        i = len(feitos) + 1; bruto = pasta / f'.{nome}_{i}.src.mp4'; out = pasta / f'{nome}_{i}.mp4'
        try:
            with urllib.request.urlopen(urllib.request.Request(c['url'], headers=UA), timeout=120) as r: bruto.write_bytes(r.read())
            ini = max(0.0, min(1.0, (c['dur'] - dur) / 3)) if c['dur'] else 0
            subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', f'{ini:.2f}', '-i', str(bruto), '-t', str(dur),
                            '-vf', 'scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1',
                            '-an', '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(out)], check=True)
            feitos.append({**c, 'arquivo': out.name})
        except Exception as ex:
            print('  pulei uma opção:', ex)
        finally:
            bruto.unlink(missing_ok=True)
    reg = pasta / 'creditos.json'; old = json.loads(reg.read_text()) if reg.exists() else []
    reg.write_text(json.dumps(old + [{'busca': q, **{x: f[x] for x in ('arquivo', 'fonte', 'pagina', 'autor')}} for f in feitos], ensure_ascii=False, indent=1))
    pagina(pasta)
    for f in feitos: print(f"  {f['arquivo']}  ({f['fonte']}, {'vertical' if f['h'] > f['w'] else 'horizontal cortado'})")
    print('ok', pasta / 'index.html')

def pagina(pasta):
    cr = json.loads((pasta / 'creditos.json').read_text())
    cards = ''.join(f'''<figure><video src="{e(c['arquivo'])}" muted loop autoplay playsinline></video><figcaption><b>{e(c['arquivo'].rsplit('.', 1)[0])}</b>
<span>“{e(c['busca'])}” · {e(c['fonte'])}</span></figcaption></figure>''' for c in cr if (pasta / c['arquivo']).exists())
    (pasta / 'index.html').write_text(f'''<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Imagens de apoio</title><style>
body{{margin:0;background:#090B0A;color:#E7E9EC;font:15px/1.5 Inter,system-ui,sans-serif;padding:24px}}h1{{margin:0 0 4px;font-size:26px}}h1 b{{color:#CEFA20}}
p{{color:#A4AAB2;margin:0 0 20px}}.g{{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:16px}}
figure{{margin:0;background:#121614;border:1px solid #23292A;border-radius:14px;overflow:hidden}}video{{width:100%;aspect-ratio:9/16;display:block;object-fit:cover}}
figcaption{{padding:8px 12px}}figcaption b{{display:block;color:#CEFA20}}figcaption span{{color:#8b9199;font-size:12.5px}}</style></head><body>
<h1>Imagens <b>de apoio</b></h1><p>Diga no Claude o nome das que você quer usar (ex.: cafe_2). Todas são livres para uso comercial. Vídeos do <a href="https://pixabay.com/" style="color:#CEFA20">Pixabay</a> e do Pexels.</p>
<div class="g">{cards}</div></body></html>''')

def main():
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    if a[0] == 'chave' and len(a) == 3:
        k = json.loads(CH.read_text()) if CH.exists() else {}
        k[a[1].lower()] = a[2].strip(); CH.parent.mkdir(parents=True, exist_ok=True); CH.write_text(json.dumps(k, indent=1)); os.chmod(CH, 0o600)
        print('chave guardada:', a[1].lower()); return
    if a[0] == 'chave-estudio' and len(a) == 3:
        k = json.loads(PRODUTO.read_text()) if PRODUTO.exists() else {}
        k[a[1].lower()] = a[2].strip(); PRODUTO.write_text(json.dumps(k, indent=1)); print('chave do Editor Magnético Pro guardada:', a[1].lower()); return
    if a[0] == 'status':
        k = chaves(); print('chaves:', ', '.join(k) if k else 'nenhuma'); return
    if a[0] == 'buscar' and len(a) >= 2:
        op = {a[i][2:]: a[i + 1] for i in range(2, len(a) - 1) if a[i].startswith('--')}
        if 'projeto' not in op: sys.exit('Falta --projeto <pasta>')
        buscar(a[1], op['projeto'], int(op.get('n', 4)), float(op.get('dur', 2.5)), op.get('nome')); return
    sys.exit(__doc__)

if __name__ == '__main__':
    main()
