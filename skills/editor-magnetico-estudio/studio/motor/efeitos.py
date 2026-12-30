"""Editor Magnético Pro · efeitos na pessoa.
Aplica efeitos no próprio vídeo da pessoa (não só motion por cima), nos segundos certos.
Roda num Python com cv2, numpy e PIL (o compor.py escolhe: rvm-env ou o ambiente dos cortes automáticos):  <python> efeitos.py blocos.json [saida.mp4]

Blocos com "efeito" (chave ou fxNN do efeitos.json):
  {"inicio": 4.2, "dur": 2.4, "efeito": "zoom-digital"}                     # tranco na 1ª palavra forte (ou "batida": 5.1)
  {"inicio": 6.0, "dur": 2.0, "efeito": "apagao", "texto": "E detalhe…"}
  {"inicio": 7.0, "dur": 3.0, "efeito": "holofote"}                          # palavras da fala entram grandes acima da cabeça
  {"inicio": 9.0, "dur": 3.0, "efeito": "parede-palavras", "palavras": ["72 MIL", "PARCELADO", "CHAVES"]}
  {"inicio": 3.0, "dur": 2.0, "efeito": "clones"}
  {"inicio": 12.0,"dur": 3.0, "efeito": "tela-verde", "midia": "assets/img/casa.jpg"}
  {"inicio": 13.0,"dur": 2.5, "efeito": "vertigo"}
Sem "palavras"/"batida", usa a transcrição por palavra (transcript.json do projeto).
O recorte (alfa) sai do recorte.py e fica salvo ao lado do vídeo.
"""
import json, sys, pathlib, subprocess, re
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont

AQUI = pathlib.Path(__file__).resolve().parent
FONTE = AQUI.parent.parent / 'assets/fonts/Manrope.ttf'
SERIFA = AQUI.parent.parent / 'assets/fonts/InstrumentSerif-Italic.ttf'
TEMAS = {  # cor de destaque por tema do Editor Magnético Pro
    'claro-laranja': (255, 121, 0), 'areia-dourado': (226, 182, 92), 'escuro-laranja': (255, 121, 0), 'neon-azul': (111, 168, 255),
    'cinema-vermelho': (227, 18, 27), 'monocromatico': (240, 240, 240), 'aurora-roxo': (192, 38, 255), 'marca-estudio': (206, 250, 32)}
SEGURO = dict(topo=250, base=1920 - 420, dir=1080 - 160, esq=60)  # zonas seguras do Instagram
ALIAS = {}
try:
    for e in json.load(open(AQUI.parent / 'efeitos.json'))['efeitos']: ALIAS[e['id']] = e['chave']
except Exception: pass

# ---------- utilidades ----------
def cl(x, a=0., b=1.): return max(a, min(b, x))
def e3(x): x = cl(x); return 1 - (1 - x) ** 3
def mola(t, k=18, z=.55):
    """mola amortecida 0→1 (passa um pouco e volta)."""
    if t <= 0: return 0.
    w = k; return 1 - np.exp(-z * w * t) * np.cos(w * np.sqrt(max(1e-6, 1 - z * z)) * t)

_fontes = {}
def fonte(px, peso=800, serifa=False):
    k = (px, peso, serifa)
    if k not in _fontes:
        f = ImageFont.truetype(str(SERIFA if serifa else FONTE), px)
        if not serifa:
            try: f.set_variation_by_axes([peso])
            except Exception: pass
        _fontes[k] = f
    return _fontes[k]

def texto_img(txt, px, cor=(255, 255, 255), peso=800, sombra=True, serifa=False, larg_max=None):
    """Texto em RGBA (numpy float 0..1). Encolhe para caber em larg_max."""
    f = fonte(px, peso, serifa)
    if larg_max:
        while f.getbbox(txt)[2] > larg_max and px > 20: px = int(px * .92); f = fonte(px, peso, serifa)
    x0, y0, x1, y1 = f.getbbox(txt); pad = int(px * .25)
    im = Image.new('RGBA', (x1 - x0 + pad * 2, y1 - y0 + pad * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if sombra:
        s = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(s).text((pad - x0, pad - y0 + px * .04), txt, font=f, fill=(0, 0, 0, 150))
        im = Image.alpha_composite(im, s.filter(__import__('PIL.ImageFilter', fromlist=['x']).GaussianBlur(px * .06)))
        d = ImageDraw.Draw(im)
    d.text((pad - x0, pad - y0), txt, font=f, fill=tuple(cor) + (255,))
    return np.asarray(im).astype(np.float32) / 255.

def colar(base, rgba, cx, cy, op=1., escala=1.):
    """Cola RGBA centrado em (cx, cy) sobre base RGB float."""
    if escala != 1.:
        h, w = rgba.shape[:2]; rgba = cv2.resize(rgba, (max(1, int(w * escala)), max(1, int(h * escala))), interpolation=cv2.INTER_LINEAR)
    h, w = rgba.shape[:2]; x0, y0 = int(cx - w / 2), int(cy - h / 2)
    H, W = base.shape[:2]; ax0, ay0, ax1, ay1 = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if ax1 <= ax0 or ay1 <= ay0: return base
    s = rgba[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0]; a = s[..., 3:4] * op
    base[ay0:ay1, ax0:ax1] = base[ay0:ay1, ax0:ax1] * (1 - a) + s[..., :3] * a
    return base

def escalar(img, s, cx, cy):
    """Zoom de fator s em volta de (cx, cy), mantendo o tamanho do quadro."""
    M = np.float32([[s, 0, cx - s * cx], [0, s, cy - s * cy]])
    return cv2.warpAffine(img, M, (img.shape[1], img.shape[0]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

def cabeca(A):
    """Centro da cabeça pelo recorte: topo da pessoa + meio horizontal da parte de cima."""
    ys, xs = np.where(A > .5)
    if len(ys) < 500: return 540, 700, 300
    top = ys.min(); alt = ys.max() - top
    faixa = (ys < top + max(60, alt * .12)); cx = xs[faixa].mean()
    return float(cx), float(top + max(90, alt * .09)), float(alt)

# ---------- efeitos: f(F, A, u, B, ctx) → F  (F = quadro RGB 0..1, A = alfa 0..1, u = segundos no bloco) ----------
def fx_zoom_digital(F, A, u, B, c):
    bt = B['_batida'] - B['inicio']
    alt = B['_cab'][2]; alvo = min(2.2, max(1.32, 900 / max(1, alt)))   # plano aberto aproxima mais
    s = 1 + (alvo - 1) * .3 * e3(u / max(.3, bt)) if u < bt else 1 + (alvo - 1) * (.3 + .7 * mola(u - bt, 30, .5))
    cx, cy = B['_cab'][:2]
    return escalar(F, s, cx, cy)

def fx_apagao(F, A, u, B, c):
    d = B['dur']; k = 1 - (cl(u / .06) * (1 - cl((u - (d - .08)) / .08)))
    if u < .18: k = 1 - (0 if int(u * 30) % 3 == 1 else 1)  # pisca ao apagar
    G = F * (0.04 + .96 * k)
    if B.get('texto') and k < .5:
        t = c.setdefault('txt', texto_img(B['texto'], 96, (255, 255, 255), 800, False, larg_max=900))
        G = colar(G, t, 540, 960, cl((u - .2) / .15))
    return G

def _palavras_no_bloco(B, c):
    ws = [w for w in c['palavras'] if B['inicio'] - .05 <= w['start'] < B['inicio'] + B['dur']]
    return ws

def fx_holofote(F, A, u, B, c):
    k = e3(u / .25) * (1 - e3((u - (B['dur'] - .25)) / .25))
    H, W = A.shape
    if 'vig' not in c:
        yy, xx = np.mgrid[0:H, 0:W]; cx, cy, alt = B['_cab']
        r = np.sqrt(((xx - cx) / 520) ** 2 + ((yy - (cy + alt * .35)) / 900) ** 2)
        c['vig'] = np.clip(1.25 - r, 0, 1)[..., None].astype(np.float32)
    a = A[..., None]
    fundo = F * (1 - .8 * k) * (1 - .4 * k * (1 - c['vig']))
    G = fundo * (1 - a) + np.clip(F * (1 + .08 * k), 0, 1) * a
    # palavras da fala, grandes, acima da cabeça, uma por vez
    ws = B.get('_ws') or []
    t = B['inicio'] + u; atual = [w for w in ws if w['start'] <= t + .02]
    if atual:
        w = atual[-1]; tw = t - w['start']
        key = 'w' + w['text']
        img = c.setdefault(key, texto_img(w['text'].upper().strip('.,?!'), 170, (255, 255, 255), 800, True, larg_max=SEGURO['dir'] - SEGURO['esq']))
        y = max(SEGURO['topo'] + 120, B['_cab'][1] - B['_cab'][2] * .12 - 200)
        G = colar(G, img, 540, y, k * cl(tw / .05), escala=.8 + .2 * mola(tw, 26, .45))
    return G

def fx_parede_palavras(F, A, u, B, c):
    pal = B.get('palavras') or [w['text'].upper().strip('.,?!') for w in (B.get('_ws') or []) if len(w['text']) > 3] or ['TEXTO']
    tempos = B.get('_tempos') or [B['inicio'] + i * B['dur'] / len(pal) for i in range(len(pal))]
    t = B['inicio'] + u; i = max(0, sum(1 for x in tempos if x <= t + .02) - 1); i = min(i, len(pal) - 1)
    k = e3(u / .2) * (1 - e3((u - (B['dur'] - .2)) / .2))
    acc = c['acc']
    img = c.setdefault('p' + str(i), texto_img(pal[i], 460, acc, 800, False, larg_max=1180))
    # palavra gigante atravessando atrás (marquee), com tranco na troca
    w = img.shape[1]; tw = t - tempos[i]
    x = 540 + 90 - (u * 90) + (1 - mola(tw, 24, .5)) * 160
    y = B['_cab'][1] + B['_cab'][2] * .06
    fundo = F * (1 - .35 * k)
    G = colar(fundo.copy(), img, x, y, .95 * k)
    a = A[..., None]
    return G * (1 - a) + F * a

def fx_clones(F, A, u, B, c):
    a = A[..., None]; P = F * a
    G = F.copy(); H, W = A.shape
    for j, (dx, at) in enumerate([(-330, .0), (330, .25)]):
        k = mola(u - at, 22, .5) * (1 - e3((u - (B['dur'] - .2)) / .2))
        if k <= 0: continue
        s = .86 * k + .001; cx, cy = B['_cab'][0], H
        M = np.float32([[s, 0, (cx + dx) - s * cx], [0, s, cy - s * cy]])
        Pc = cv2.warpAffine(P, M, (W, H)); Ac = cv2.warpAffine(A, M, (W, H))[..., None]
        G = G * (1 - Ac * .97) + Pc * .97 * (1 - a * 0)
    return G * (1 - a) + F * a

def fx_tela_verde(F, A, u, B, c):
    H, W = A.shape
    if 'midia' not in c:
        m = cv2.imread(str(B['_midia'])) if B.get('_midia') else None
        if m is None: m = (F * 255).astype(np.uint8)[..., ::-1]
        m = cv2.cvtColor(m, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.
        s = max(W / m.shape[1], H / m.shape[0]) * 1.12; m = cv2.resize(m, (int(m.shape[1] * s), int(m.shape[0] * s)), interpolation=cv2.INTER_AREA)
        c['midia'] = m
    m = c['midia']; p = u / B['dur']
    ox = int((m.shape[1] - W) * (.3 + .4 * p)); oy = int((m.shape[0] - H) * .5)
    fundo = m[oy:oy + H, ox:ox + W]
    k = e3(u / .35) * (1 - e3((u - (B['dur'] - .3)) / .3))
    # pessoa encolhe para a parte de baixo
    ys = np.where(A.max(1) > .5)[0]; base_y = ys.max() if len(ys) else H
    s = 1 - .45 * k; cx = B['_cab'][0]; ty = (SEGURO['base'] + 120) - base_y * s if k > 0 else 0
    M = np.float32([[s, 0, 540 - s * cx * k - 540 * (1 - k) + (cx - 540) * (1 - k) * 0 + (cx * (1 - s)) * (1 - k)], [0, s, ty * k + (H - H * s) * 0]])
    M[0, 2] = (540 * k + cx * (1 - k)) - s * cx
    chao = H if base_y >= H - 8 else SEGURO['base'] + 160
    M[1, 2] = k * (chao - base_y * s) + (1 - k) * (H - s * H) * (1 if base_y >= H - 8 else 0)
    Pf = cv2.warpAffine(F, M, (W, H)); Af = cv2.warpAffine(A, M, (W, H))[..., None]
    fundo2 = F * (1 - k) + fundo * k
    return fundo2 * (1 - Af) + Pf * Af

def fx_vertigo(F, A, u, B, c):
    H, W = A.shape; a = A[..., None]
    # fundo sem a pessoa (preenche o buraco) em resolução menor
    small = cv2.resize((F * 255).astype(np.uint8), (W // 4, H // 4)); ms = cv2.resize((A > .15).astype(np.uint8) * 255, (W // 4, H // 4))
    ms = cv2.dilate(ms, np.ones((5, 5), np.uint8))
    bg = cv2.inpaint(small, ms, 5, cv2.INPAINT_TELEA); bg = cv2.GaussianBlur(bg, (5, 5), 0)
    bg = cv2.resize(bg, (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255.
    hole = cv2.GaussianBlur(cv2.resize(ms, (W, H)).astype(np.float32) / 255., (15, 15), 0)[..., None]
    plate = F * (1 - hole) + bg * hole
    k = e3(u / (B['dur'] * .85)); s = 1.28 - .28 * k  # fundo recua (1,28 → 1,0)
    plate = cv2.GaussianBlur(plate, (0, 0), 2 + 5 * k)
    cx, cy = B['_cab'][:2]
    fundo = escalar(plate, s, cx, cy + B['_cab'][2] * .3)
    fade = cl(u / .12) * (1 - cl((u - (B['dur'] - .12)) / .12))
    fundo = F * (1 - fade) + fundo * fade
    return fundo * (1 - a) + F * a

EFEITOS = {'zoom-digital': fx_zoom_digital, 'apagao': fx_apagao, 'holofote': fx_holofote, 'parede-palavras': fx_parede_palavras,
           'clones': fx_clones, 'tela-verde': fx_tela_verde, 'vertigo': fx_vertigo}
PRECISA_RECORTE = {'holofote', 'parede-palavras', 'clones', 'tela-verde', 'vertigo'}

def main():
    cfg_p = pathlib.Path(sys.argv[1]).resolve(); base = cfg_p.parent; cfg = json.load(open(cfg_p))
    video = (base / cfg['video']).resolve()
    saida = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else video.with_suffix('.fx.mp4')
    bl = [dict(b) for b in cfg['blocos'] if b.get('efeito')]
    for b in bl:
        b['efeito'] = ALIAS.get(b['efeito'], b['efeito']); b.setdefault('dur', 2.5)
        if b['efeito'] not in EFEITOS: sys.exit(f"efeito ainda não construído: {b['efeito']}")
    acc = TEMAS.get(cfg.get('tema', ''), (255, 255, 255))
    # transcrição por palavra
    tr = None
    for p in [cfg.get('transcricao'), '../transcript.json', 'transcript.json', '../assets/transcript.json']:
        if p and (base / p).exists(): tr = json.load(open(base / p)); break
    if tr is None and (video.parent.parent / 'transcript.json').exists(): tr = json.load(open(video.parent.parent / 'transcript.json'))
    palavras = (tr or {}).get('words', [])
    # recorte
    alfa = video.with_suffix('.alfa.mp4')
    if any(b['efeito'] in PRECISA_RECORTE or True for b in bl) and not alfa.exists():
        subprocess.run(['python3' if sys.platform != 'win32' else 'python', str(AQUI / 'recorte.py'), str(video), str(alfa)], check=True)
    cap = cv2.VideoCapture(str(video)); capA = cv2.VideoCapture(str(alfa))
    fps = cap.get(cv2.CAP_PROP_FPS); W, H = int(cap.get(3)), int(cap.get(4))
    for b in bl:
        ws = [w for w in palavras if b['inicio'] - .05 <= w['start'] < b['inicio'] + b['dur']]
        fortes = [w for w in ws if len(re.sub(r'\W', '', w['text'])) > 3] or ws
        b['_ws'] = ws
        b['_batida'] = b.get('batida') or (fortes[0]['start'] if fortes else b['inicio'] + b['dur'] * .4)
        if b.get('palavras') and not b.get('tempos'):
            alvo = [re.sub(r'\W', '', p.lower()) for p in b['palavras']]
            tm = []
            for i, p in enumerate(alvo):
                hit = [w['start'] for w in ws if p and p[:5] in re.sub(r'\W', '', w['text'].lower())]
                tm.append(hit[0] if hit else b['inicio'] + i * b['dur'] / len(alvo))
            b['_tempos'] = sorted(tm); b['_tempos'][0] = min(b['_tempos'][0], b['inicio'])
        elif b.get('tempos'): b['_tempos'] = b['tempos']
        else:
            fs = [w for w in ws if len(w['text']) > 3]
            if fs: b['_tempos'] = [b['inicio']] + [w['start'] for w in fs[1:]]
        if b.get('midia'): b['_midia'] = (base / b['midia']).resolve()
        b['_ctx'] = {'acc': acc}
    ff = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-',
                           '-i', str(video), '-map', '0:v', '-map', '1:a?', '-c:v', 'libx264', '-crf', '15', '-preset', 'medium', '-pix_fmt', 'yuv420p',
                           '-c:a', 'copy', '-shortest', str(saida)], stdin=subprocess.PIPE)
    n = 0
    while True:
        ok, f = cap.read(); okA, fa = capA.read()
        if not ok: break
        t = n / fps; n += 1
        ativos = [b for b in bl if b['inicio'] <= t < b['inicio'] + b['dur']]
        if not ativos: ff.stdin.write(cv2.cvtColor(f, cv2.COLOR_BGR2RGB).tobytes()); continue
        F = cv2.cvtColor(f, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.
        A = (fa[..., 0].astype(np.float32) / 255.) if okA else np.zeros((H, W), np.float32)
        for b in ativos:
            if '_cab' not in b: b['_cab'] = cabeca(A)
            F = EFEITOS[b['efeito']](F, A, t - b['inicio'], b, b['_ctx'])
        ff.stdin.write((np.clip(F, 0, 1) * 255).astype(np.uint8).tobytes())
    ff.stdin.close(); ff.wait(); print('ok', saida)

if __name__ == '__main__': main()
