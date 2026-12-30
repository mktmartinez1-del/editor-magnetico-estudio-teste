#!/usr/bin/env python3
"""Enquadramento automático do rosto: segue o rosto da pessoa ao longo do vídeo, sem tremer.

Amostra o rosto a cada ~0,5 s (Vision da Apple no Mac, via visao_apple.swift; sem Mac, MediaPipe/OpenCV do
ambiente de imagem, se houver), preenche os buracos, suaviza o caminho e devolve uma trilha
[[t, cx, cy, h], ...] em frações do quadro ORIGINAL (cx, cy = centro do rosto; h = altura do rosto; 0 = topo).

Uso:
  python3 enquadrar.py <video> [saida.json] [--passo 0.5]       grava a trilha (padrão: <video>.rosto.json)
  python3 enquadrar.py <video> --teste <pasta> t1 t2 t3          antes/depois: metade de baixo da tela dividida e tela cheia

Quem usa:
  - r02-tela-dividida.html: CONTEUDO.rosto = arquivo da trilha (ou a lista) → o cartão da pessoa segue o rosto
    (rosto no terço de cima do cartão, com espaço acima da cabeça) na tela dividida e na tela cheia.
  - compor.py (blocos "dividido" e vídeo horizontal em tela cheia): recorte com expressão de tempo do ffmpeg (crop_expr).
"""
import json, os, shutil, subprocess, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
# onde o rosto fica dentro da janela (fração da altura da janela, do topo): terço de cima, com respiro acima da cabeça
ALVO_Y = 0.36
ALVO_H = 0.30          # altura do rosto desejada, em fração da altura da janela (a metade de baixo da tela dividida)
ZOOM_MAX = 1.6


def duracao(v):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", v], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def tamanho(v):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:stream_side_data=rotation",
                        "-of", "json", v], capture_output=True, text=True)
    s = json.loads(r.stdout)["streams"][0]
    w, h = s["width"], s["height"]
    rot = 0
    for sd in s.get("side_data_list", []) or []:
        rot = int(sd.get("rotation", 0) or 0)
    return (h, w) if abs(rot) in (90, 270) else (w, h)


def amostrar(video, ts):
    """[(t, cx, cy, h) ou (t, None…)] em frações do quadro como ele aparece (rotação aplicada)"""
    out = []
    if sys.platform == "darwin" and shutil.which("swift"):
        for i in range(0, len(ts), 60):
            r = subprocess.run(["swift", os.path.join(AQUI, "visao_apple.swift"), video, "rosto"] + [f"{t:.2f}" for t in ts[i:i + 60]],
                               capture_output=True, text=True, timeout=1800)
            try:
                for q in json.loads(r.stdout[r.stdout.index("{"):])["quadros"]:
                    f = q.get("rosto")
                    out.append((q["t"], f["x"] + f["w"] / 2, f["y"] + f["h"] / 2, f["h"]) if f else (q["t"], None, None, None))
            except (ValueError, KeyError):
                return []
        return out
    # Windows/Linux: detector leve do OpenCV (vem no ambiente de imagem do Editor Magnético Pro)
    py = None
    H = os.path.expanduser("~")
    for c in (H + "/MOTION/ferramentas/rvm-env/bin/python", H + "/.claude/skills/corte-viral/.venv/bin/python",
              H + "/.claude/skills/corte-viral/.venv/Scripts/python.exe"):
        if os.path.exists(c):
            py = c; break
    if not py:
        return []
    cod = r"""
import cv2, json, sys
v=sys.argv[1]; ts=[float(x) for x in sys.argv[2:]]
cap=cv2.VideoCapture(v); det=cv2.CascadeClassifier(cv2.data.haarcascades+'haarcascade_frontalface_default.xml'); out=[]
for t in ts:
    cap.set(cv2.CAP_PROP_POS_MSEC,t*1000); ok,fr=cap.read()
    if not ok: out.append([t,None,None,None]); continue
    H,W=fr.shape[:2]; k=480/max(H,W); g=cv2.cvtColor(cv2.resize(fr,None,fx=k,fy=k),cv2.COLOR_BGR2GRAY)
    fs=det.detectMultiScale(g,1.1,5,minSize=(24,24))
    if len(fs)==0: out.append([t,None,None,None]); continue
    x,y,w,h=max(fs,key=lambda f:f[2]*f[3]); gh,gw=g.shape
    out.append([t,(x+w/2)/gw,(y+h/2)/gh,h/gh])
print(json.dumps(out))"""
    r = subprocess.run([py, "-c", cod, video] + [f"{t:.2f}" for t in ts], capture_output=True, text=True, timeout=1800)
    try:
        return [tuple(x) for x in json.loads(r.stdout)]
    except ValueError:
        return []


def suavizar(am, passo):
    """preenche os buracos (sem rosto) com o vizinho, tira picos (mediana de 5) e suaviza (média móvel ~1,5 s) com zona morta"""
    if not am:
        return []
    ok = [a for a in am if a[1] is not None]
    if not ok:
        return []
    # preenche
    cheio, ult = [], ok[0]
    for a in am:
        if a[1] is None:
            a = (a[0],) + tuple(ult[1:])
        else:
            ult = a
        cheio.append(a)
    def med(vals, i, r=2):
        j = sorted(vals[max(0, i - r):i + r + 1]); return j[len(j) // 2]
    cols = [[a[k] for a in cheio] for k in (1, 2, 3)]
    cols = [[med(c, i) for i in range(len(c))] for c in cols]
    r = max(1, int(round(0.75 / passo)))
    lisos = [[sum(c[max(0, i - r):i + r + 1]) / len(c[max(0, i - r):i + r + 1]) for i in range(len(c))] for c in cols]
    # zona morta: só mexe quando o rosto anda mais que 2% (evita a câmera "respirando")
    for c in lisos[:2]:
        for i in range(1, len(c)):
            if abs(c[i] - c[i - 1]) < 0.02 * passo / 0.5 * 0.5:
                c[i] = c[i - 1] * 0.6 + c[i] * 0.4
    return [[round(cheio[i][0], 2), round(lisos[0][i], 4), round(lisos[1][i], 4), round(lisos[2][i], 4)] for i in range(len(cheio))]


def trilha(video, passo=0.5, t0=0.0, t1=None):
    D = duracao(video)
    t1 = D if t1 is None else min(t1, D)
    n = max(2, int((t1 - t0) / passo) + 1)
    ts = [min(t1 - 0.05, t0 + i * passo) for i in range(n)]
    return suavizar(amostrar(video, ts), passo)


def em(tr, t):
    """posição do rosto no instante t (interpolação linear)"""
    if not tr:
        return None
    if t <= tr[0][0]:
        return tr[0][1:]
    for a, b in zip(tr, tr[1:]):
        if a[0] <= t <= b[0]:
            k = (t - a[0]) / max(1e-6, b[0] - a[0])
            return [a[i] + (b[i] - a[i]) * k for i in (1, 2, 3)]
    return tr[-1][1:]


def janela(vw, vh, jw, jh, rosto, zoom=None, alvo_y=ALVO_Y, alvo_h=ALVO_H):
    """recorte (x, y, w, h) em pixels do vídeo original que mostra a janela jw×jh com o rosto no terço de cima"""
    cx, cy, fh = rosto
    base = min(vw / jw, vh / jh)              # maior recorte com a proporção da janela
    z = zoom or min(ZOOM_MAX, max(1.0, alvo_h / max(0.05, fh * vh / (jh * base))))
    w, h = jw * base / z, jh * base / z
    x = min(vw - w, max(0, cx * vw - w / 2))
    # rosto grande (pessoa perto da câmera): desce o alvo para sobrar espaço para o cabelo acima da testa
    fhw = fh * vh / h
    ay = max(alvo_y, 0.5 * fhw + 0.35 * fhw + 0.06)
    y = min(vh - h, max(0, cy * vh - ay * h))
    return x, y, w, h, z


def zoom_fixo(tr, vw, vh, jw, jh, alvo_h=ALVO_H):
    """um zoom só para o trecho (mediana): sem zoom "respirando" quando a pessoa chega perto ou longe"""
    if not tr:
        return 1.0
    base = min(vw / jw, vh / jh)
    zs = sorted(min(ZOOM_MAX, max(1.0, alvo_h / max(0.05, a[3] * vh / (jh * base)))) for a in tr)
    return zs[len(zs) // 2]


def expr_partes(pts):
    """expressão do ffmpeg (variável t) que passa pelos pontos [(t, valor)], com interpolação linear"""
    pts = pts[::2] if len(pts) > 60 else pts
    e = f"{pts[-1][1]:.1f}"
    for (ta, a), (tb, b) in reversed(list(zip(pts, pts[1:]))):
        e = f"if(lt(t\\,{tb:.2f})\\,{a:.1f}+({b - a:.1f})*(t-{ta:.2f})/{max(.01, tb - ta):.2f}\\,{e})"
    return f"if(lt(t\\,{pts[0][0]:.2f})\\,{pts[0][1]:.1f}\\,{e})"


def base_vertical(tr, vw, vh):
    """vídeo horizontal → 1080×1920 seguindo o rosto: (filtro, trilha convertida para o quadro 1080×1920)"""
    W = vw * 1920 / vh
    xs = [(a[0], min(W - 1080, max(0, a[1] * W - 540))) for a in tr]
    nova = [[a[0], (a[1] * W - x) / 1080, a[2], a[3]] for a, (_, x) in zip(tr, xs)]
    return f"scale=-2:1920,crop=1080:1920:x='{expr_partes(xs)}':y=0", nova


def para_quadro(tr, vw, vh):
    """trilha do vídeo original → frações do quadro 1080×1920 (recorte "cover" centralizado)"""
    s = max(1080 / vw, 1920 / vh); ox = (vw * s - 1080) / 2; oy = (vh * s - 1920) / 2
    return [[a[0], (a[1] * vw * s - ox) / 1080, (a[2] * vh * s - oy) / 1920, a[3] * vh * s / 1920] for a in tr]


def crop_expr(tr, vw, vh, jw, jh, t0=0.0, alvo_y=ALVO_Y, alvo_h=ALVO_H, desloc=0.0):
    """filtro crop do ffmpeg que segue a trilha (x e y mudam com o tempo, zoom fixo). desloc = t do vídeo quando o filtro vê t=0"""
    z = zoom_fixo(tr, vw, vh, jw, jh, alvo_h)
    pts = []
    for a in tr:
        x, y, w, h, _ = janela(vw, vh, jw, jh, a[1:], z, alvo_y, alvo_h)
        pts.append((a[0] - desloc, x, y))
    w, h = janela(vw, vh, jw, jh, tr[0][1:], z, alvo_y, alvo_h)[2:4]
    return f"crop={w:.0f}:{h:.0f}:x='{expr_partes([(p[0], p[1]) for p in pts])}':y='{expr_partes([(p[0], p[2]) for p in pts])}'", z



def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    v = os.path.abspath(a[0])
    passo = float(a[a.index("--passo") + 1]) if "--passo" in a else 0.5
    if "--teste" in a:
        pasta = a[a.index("--teste") + 1]; ts = [float(x) for x in a[a.index("--teste") + 2:]]
        os.makedirs(pasta, exist_ok=True)
        tr = trilha(v, passo); vw, vh = tamanho(v)
        for jn, (jw, jh) in (("dividida", (1080, 960)), ("cheia", (1080, 1920))):
            z = zoom_fixo(tr, vw, vh, jw, jh)
            for t in ts:
                x, y, w, h, _ = janela(vw, vh, jw, jh, em(tr, t), z, ALVO_Y if jn == "dividida" else 0.30)
                # antes: recorte fixo do centro (o jeito antigo)
                bw, bh = (vh * jw / jh, vh) if vw / vh > jw / jh else (vw, vw * jh / jw)
                antes = f"crop={bw:.0f}:{bh:.0f}:{(vw-bw)/2:.0f}:{(vh-bh)/2:.0f},scale={jw//2}:{jh//2}"
                depois = f"crop={w:.0f}:{h:.0f}:{x:.0f}:{y:.0f},scale={jw//2}:{jh//2}"
                guia = f",drawbox=x=0:y={int(jh/2*ALVO_Y)}:w=iw:h=2:color=yellow@0.6" if False else ""
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t}", "-i", v, "-frames:v", "1", "-filter_complex",
                                f"[0]split[a][b];[a]{antes},pad=iw+12:ih:0:0:white[A];[b]{depois}{guia}[B];[A][B]hstack",
                                os.path.join(pasta, f"{jn}_{t:05.1f}.jpg")])
        print("ok", pasta, f"(zoom dividida {zoom_fixo(tr, vw, vh, 1080, 960):.2f}x)")
        return
    out = a[1] if len(a) > 1 and not a[1].startswith("--") else os.path.splitext(v)[0] + ".rosto.json"
    tr = trilha(v, passo)
    vw, vh = tamanho(v)
    json.dump({"video": os.path.basename(v), "w": vw, "h": vh, "passo": passo, "trilha": tr}, open(out, "w"), indent=0)
    print(f"ok: {len(tr)} pontos -> {out}" if tr else "não achei rosto: fica o enquadramento fixo")


if __name__ == "__main__":
    main()
