#!/usr/bin/env python3
"""Página de aprovação: timeline + vídeo ao lado, antes de entregar o final.

Uso:
  python3 timeline.py <pasta-do-projeto>                       # gera prévia rápida (draft) e a página
  python3 timeline.py <pasta-do-projeto> --video <arquivo.mp4> # usa um vídeo já renderizado como prévia
  python3 timeline.py <pasta-do-projeto> --sem-previa          # reaproveita a prévia que já existe

Sai em <projeto>/timeline/index.html (abra no navegador). A pessoa assiste, clica nos blocos,
escreve pedidos de ajuste e aperta "Aprovar" ou "Copiar pedidos" para colar no chat.

Descrição das cenas (opcional, recomendado): <projeto>/resumo.json
  {"s01": {"motion": "Caixinha de pergunta", "detalhe": "a pergunta do seguidor aparece palavra por palavra"}}
  "motion" = nome simples do motion (aparece na faixa Motion e na lista); nomes do cardapio_motions.json quando couber.
Sem resumo.json, usa o comentário "# ---- id · descrição ----" do roteiro.py ou o texto visível da cena.
Faixas extras (opcional) em resumo.json → "_faixas":
  {"textos": [{"inicio": 0.1, "fim": 4.1, "nome": "não precisa dele"}],          # títulos/textos na tela (faixa Textos)
   "enquadramento": [{"inicio": 0, "fim": 4.1, "nome": "aberto"}],              # planos/zoom (faixa Enquadramento)
   "ocultar": ["kin"]}                                                          # cenas-camada que não viram bloco de Motion
A página também mostra o vídeo ORIGINAL (assets/video/fala_orig.mp4 ou fala.mp4) ao lado, a onda da voz e as miniaturas.
"""
import html, json, os, re, shutil, subprocess, sys

HF = ["npx", "--yes", "hyperframes@0.9.81"]
TIPOS = {"p": "Tela dividida", "f": "Texto sobre o vídeo", "m": "Motion (tela inteira)", "r": "Pessoa sem fundo", "b": "B-roll"}


def ler(p, f, padrao=None):
    try:
        with open(os.path.join(p, f), encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return padrao


def texto_visivel(arq):
    try:
        s = open(arq, encoding="utf-8").read()
    except Exception:
        return ""
    s = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", s, flags=re.S | re.I)
    s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    return re.sub(r"\s+", " ", s).strip()[:140]


def cenas(p):
    idx = open(os.path.join(p, "index.html"), encoding="utf-8").read()
    rot = open(os.path.join(p, "roteiro.py"), encoding="utf-8").read() if os.path.exists(os.path.join(p, "roteiro.py")) else ""
    resumo = ler(p, "resumo.json", {}) or {}
    fx = resumo.get("_faixas") or {}
    ocultar = set(fx.get("ocultar", ["kin"] if fx.get("textos") else []))
    tipos = {m.group(1): m.group(2) for m in re.finditer(r'add\(\s*"([\w-]+)"\s*,\s*[\d.]+\s*,\s*[\d.]+\s*,\s*"(\w)"', rot)}
    tipos.update({m.group(1): m.group(2) for m in re.finditer(r'CENAS\[\s*"([\w-]+)"\s*\]\s*=\s*\(\s*[\d.]+\s*,\s*[\d.]+\s*,\s*"(\w)"', rot)})
    coment = {m.group(1): m.group(2).strip() for m in re.finditer(r"#\s*-{3,}\s*([\w-]+)\s*·\s*(.+?)\s*-{3,}", rot)}
    out = []
    for m in re.finditer(r'<div id="([\w-]+)"[^>]*data-composition-src="([^"]+)"[^>]*data-start="([\d.]+)"[^>]*data-duration="([\d.]+)"', idx):
        cid, src, a, d = m.group(1), m.group(2), float(m.group(3)), float(m.group(4))
        if cid in ("leg", "legendas") or "legenda" in src or cid in ocultar:
            continue
        r = resumo.get(cid, {})
        t = tipos.get(cid) or (cid[0] if cid[0] in TIPOS else "f")
        if cid.startswith("r"): t = "r"
        out.append(dict(id=cid, inicio=round(a, 2), fim=round(a + d, 2), tipo=TIPOS.get(t, "Cena"), letra=t,
                        titulo=r.get("titulo") or coment.get(cid) or cid.upper(),
                        detalhe=r.get("detalhe") or texto_visivel(os.path.join(p, src)),
                        efeito=r.get("efeito", ""), motion=r.get("motion", "")))
    return out


def frases(p, dur):
    w = (ler(p, "assets/transcript.json", {}) or {}).get("words", [])
    out, cur = [], []
    for x in w:
        if cur and (x["start"] - cur[-1]["end"] > 0.35 or len(cur) >= 4):
            out.append(cur); cur = []
        cur.append(x)
    if cur: out.append(cur)
    return [dict(inicio=round(c[0]["start"], 2), fim=round(min(c[-1]["end"], dur), 2), texto=" ".join(x["text"] for x in c)) for c in out]


def cortes(p):
    f = ler(p, "assets/fala.json", {}) or {}
    v = f.get("velocidade", 1) or 1
    segs, t, marcas, usado = f.get("segmentos", []), 0.0, [], 0.0
    for i, s in enumerate(segs):
        dd = (s["ate"] - s["de"]) / v
        usado += s["ate"] - s["de"]
        t += dd
        if i < len(segs) - 1: marcas.append(round(t, 2))
    med = ler(p, "assets/midias.json", {}) or {}
    orig = sum(m.get("duracao", 0) for m in med.values() if isinstance(m, dict))
    edl = ler(p, "edl.json", {}) or {}
    return dict(marcas=marcas, velocidade=v, original=round(orig, 1), removido=round(max(0, orig - usado), 1),
                pausas=edl.get("cortar_pausas"))


def sons(p):
    cues = ler(p, "audio/cues.json", []) or []
    out = []
    for c in cues if isinstance(cues, list) else []:
        t = c.get("t", c.get("tempo", c.get("start")))
        if t is None: continue
        nome = os.path.splitext(os.path.basename(str(c.get("arquivo", c.get("som", c.get("src", "efeito"))))))[0]
        out.append(dict(t=round(float(t), 2), nome=nome.replace("_", " ").replace("-", " ")))
    return out


def legenda_atual(p, estilo, lista):
    """Qual estilo de legenda o vídeo usa: legenda própria do projeto (compositions/leg.html) = cinética; senão a do tema."""
    lid = "cinetica" if os.path.exists(os.path.join(p, "compositions", "leg.html")) else None
    if not lid:
        try:
            temas = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "estilos", "temas.json"), encoding="utf-8"))
            t = temas.get(str(estilo)) if isinstance(temas, dict) else next((x for x in temas if str(x.get("id", x.get("codigo"))) == str(estilo)), None)
            lid = (t or {}).get("legenda")
        except Exception:
            pass
    return next((dict(x) for x in lista if x["id"] == lid), {"id": lid or "", "nome": lid or "Legenda do estilo", "desc": "", "previa": ""})


def dur_total(p):
    m = re.search(r'id="root"[^>]*data-duration="([\d.]+)"', open(os.path.join(p, "index.html"), encoding="utf-8").read())
    return float(m.group(1)) if m else 0.0


def previa(p, pasta, video, pular):
    dst = os.path.join(pasta, "previa.mp4")
    if video:
        if os.path.lexists(dst): os.remove(dst)
        try: os.symlink(os.path.abspath(video), dst)
        except OSError: shutil.copy(video, dst)
    elif not (pular and os.path.exists(dst)):
        if os.path.islink(dst): os.remove(dst)   # nunca escrever por cima do vídeo para onde o atalho aponta
        print("Gerando prévia rápida (qualidade rascunho)…", flush=True)
        r = subprocess.run(HF + ["render", "-o", dst, "--sdr", "--quality", "draft"], cwd=p)
        if r.returncode != 0 or not os.path.exists(dst): raise SystemExit("A prévia falhou. Rode 'renderizar.py checar'.")
    return dst


def miniaturas(pasta, video, lista):
    mini = os.path.join(pasta, "mini"); os.makedirs(mini, exist_ok=True)
    for c in lista:
        t = c["inicio"] + (c["fim"] - c["inicio"]) * 0.55
        out = os.path.join(mini, f"{c['id']}.jpg")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1",
                        "-vf", "scale=216:-2", "-q:v", "4", out], capture_output=True)
        c["mini"] = f"mini/{c['id']}.jpg" if os.path.exists(out) else ""


def original(p, pasta):
    """vídeo da pessoa sem os motions (ANTES), na mesma linha do tempo da prévia."""
    for nome in ("fala_orig.mp4", "fala.mp4"):
        src = os.path.join(p, "assets", "video", nome)
        if os.path.exists(src):
            dst = os.path.join(pasta, "original.mp4")
            if os.path.lexists(dst): os.remove(dst)
            try: os.symlink(os.path.abspath(src), dst)
            except OSError: shutil.copy(src, dst)
            return "original.mp4", nome
    return "", ""


def fita(pasta, video, dur):
    """tira de miniaturas do vídeo original para a faixa V1 (uma a cada ~1 s, no máximo 48)."""
    n = max(4, min(48, int(round(dur))))
    out = os.path.join(pasta, "mini", "fita.jpg")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", video, "-vf", f"fps={n / max(dur, 0.1):.4f},scale=-2:96,tile={n}x1",
                    "-frames:v", "1", "-q:v", "5", out], capture_output=True)
    return ("mini/fita.jpg", n) if os.path.exists(out) else ("", 0)


def picos(video, dur, n=900):
    """onda da voz: n valores de 0 a 1."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vn", "-ac", "1", "-ar", "4000", "-f", "s16le", "-"], capture_output=True)
    a = r.stdout
    if not a: return []
    import array
    x = array.array("h"); x.frombytes(a[: len(a) // 2 * 2])
    passo = max(1, len(x) // n)
    v = [max(abs(s) for s in x[i:i + passo]) for i in range(0, len(x), passo)][:n]
    m = max(v) or 1
    return [round(min(1, (y / m) ** 0.8), 3) for y in v]


def main():
    if len(sys.argv) < 2: print(__doc__); sys.exit(1)
    p = os.path.abspath(sys.argv[1]); args = sys.argv[2:]
    video = args[args.index("--video") + 1] if "--video" in args else None
    pasta = os.path.join(p, "timeline"); os.makedirs(pasta, exist_ok=True)
    dur = dur_total(p)
    v = previa(p, pasta, video, "--sem-previa" in args)
    lista = cenas(p)
    miniaturas(pasta, v, lista)
    orig, orig_nome = original(p, pasta)
    base = os.path.join(pasta, orig) if orig else v
    fita_img, fita_n = fita(pasta, base, dur)
    faixas = (ler(p, "resumo.json", {}) or {}).get("_faixas") or {}
    plano = ler(p, "plano.json", {}) or {}
    midias = ler(p, "assets/midias.json", {}) or {}
    filtro = next((m.get("filtro") for m in midias.values() if isinstance(m, dict) and m.get("filtro")), None)
    dados = dict(versao=int(os.path.getmtime(v)), titulo=plano.get("titulo", os.path.basename(p)), projeto=os.path.basename(p), duracao=dur,
                 estilo=plano.get("estilo"), formato=plano.get("formato"), musica=plano.get("musica", "nenhuma"),
                 ritmo=plano.get("ritmo"), cta=plano.get("cta"), filtro=filtro,
                 cenas=lista, legendas=frases(p, dur), cortes=cortes(p), sons=sons(p),
                 punch=[float(x) for x in re.findall(r"[\d.]+", (re.search(r"PUNCH\s*=\s*\[([^\]]*)\]", open(os.path.join(p, "roteiro.py"), encoding="utf-8").read()) or [None, ""])[1])] if os.path.exists(os.path.join(p, "roteiro.py")) else [])
    dados.update(original=orig, original_nome=orig_nome or "fala.mp4", fita=fita_img, fita_n=fita_n, picos=picos(base, dur),
                 textos=faixas.get("textos", []), enquadramento=faixas.get("enquadramento", []))
    aqui = os.path.dirname(os.path.abspath(__file__))
    dados["cardapio"] = json.load(open(os.path.join(aqui, "cardapio_motions.json"), encoding="utf-8"))
    dados["cardapio_legendas"] = json.load(open(os.path.join(aqui, "cardapio_legendas.json"), encoding="utf-8"))
    previas = os.path.join(os.path.dirname(aqui), "cardapio")   # vídeos curtos de cada motion/legenda
    if os.path.isdir(previas):
        shutil.copytree(previas, os.path.join(pasta, "cardapio"), dirs_exist_ok=True)
    for x in dados["cardapio"] + dados["cardapio_legendas"]:
        x["previa"] = "cardapio/" + x["previa"] if x.get("previa") and os.path.exists(os.path.join(pasta, "cardapio", x["previa"])) else ""
    dados["legenda"] = legenda_atual(p, plano.get("estilo"), dados["cardapio_legendas"])
    modelo = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "timeline_modelo.html"), encoding="utf-8").read()
    pagina = modelo.replace("/*DADOS*/null", json.dumps(dados, ensure_ascii=False))
    out = os.path.join(pasta, "index.html")
    open(out, "w", encoding="utf-8").write(pagina)
    print(f"ok: {out}\n   {len(lista)} cenas · {len(dados['legendas'])} frases de legenda · {len(dados['sons'])} efeitos sonoros")


if __name__ == "__main__":
    main()
