#!/usr/bin/env python3
"""Render em pedaços de 4 s, com reaproveitamento: corrigir só um trecho sem renderizar o vídeo todo.

O vídeo da tela dividida (r02 e páginas com ?de=&ate=) é renderizado em pedaços fixos de 4 s, guardados em
<projeto>/studio/out/pedacos/. Cada pedaço tem uma "assinatura" com tudo o que aparece nele (cenas que passam
naquele tempo, palavras da legenda, telas cheias, cores, enquadramento e o template). Numa correção
("troca o motion do segundo 12", "tira o motion das 0:40", "muda a legenda em 1:05"), você muda o montar.py /
edicao.json, gera a página de novo e roda isto: só os pedaços cuja assinatura mudou são renderizados de novo.
Depois junta tudo sem re-codificar (cópia direta) e põe o som do mix.wav inteiro por cima (o som é uma faixa só,
contínua: não tem emenda nem estalo no corte).

Uso:
  python3 render_partes.py <projeto> <pagina.html> [--saida final.mp4] [--forcar 12-15,40] [--paralelo 4]
     --forcar  renderiza de novo os pedaços desses segundos mesmo sem mudança (ex.: troca de vídeo do motion)
Imprime quais pedaços foram refeitos e quanto tempo economizou.
"""
import hashlib, json, os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

AQUI = os.path.dirname(os.path.abspath(__file__))
PED = 4.0  # segundos por pedaço


def conteudo_da_pagina(html):
    s = open(html, encoding="utf-8").read()
    m = re.search(r"window\.CONTEUDO=(\{.*?\});</script>", s, re.S)
    return json.loads(m.group(1)) if m else {}, s


def assinatura(C, tpl_hash, t0, t1, i):
    """tudo o que pode aparecer entre t0 e t1 (com folga de 1 s para entradas e saídas)"""
    a, b = t0 - 1.0, t1 + 1.0
    cenas = sorted(C.get("cenas", []), key=lambda c: c.get("ini", 0))
    vis = []
    for k, c in enumerate(cenas):
        fim = cenas[k + 1]["ini"] if k + 1 < len(cenas) else C.get("dur", 1e9)
        if c.get("ini", 0) <= b and fim >= a:
            vis.append(c)
    pal = [p for p in C.get("palavras", []) if p[0] <= b and p[1] >= a]
    ch = [x for x in C.get("cheia", []) if x[0] <= b and x[1] >= a]
    ros = [x for x in (C.get("rosto") or []) if isinstance(x, list) and a - 1 <= x[0] <= b + 1]
    glob = {k: v for k, v in C.items() if k not in ("cenas", "palavras", "cheia", "rosto", "dur")}
    blob = json.dumps([tpl_hash, round(t0, 3), round(t1, 3), vis, pal, ch, ros, glob, C.get("dur")], sort_keys=True, ensure_ascii=False)
    return hashlib.sha1(blob.encode()).hexdigest()[:14]


def faixas(txt):
    out = []
    for p in (txt or "").split(","):
        p = p.strip()
        if not p:
            continue
        x = [float(v) for v in p.split("-")]
        out.append((x[0], x[-1] if len(x) > 1 else x[0]))
    return out


def main():
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    proj, pag = os.path.abspath(os.path.expanduser(a[0])), os.path.abspath(a[1])
    op = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    saida = os.path.abspath(op("--saida", os.path.join(proj, "studio", "out", "final.mp4")))
    forcar = faixas(op("--forcar"))
    par = int(op("--paralelo", "4"))
    C, html = conteudo_da_pagina(pag)
    D = float(C.get("dur") or 0)
    if not D:
        sys.exit("a página não tem CONTEUDO.dur")
    # o template sem o CONTEUDO: se o template muda, tudo muda
    tpl_hash = hashlib.sha1(re.sub(r"window\.CONTEUDO=\{.*?\};</script>", "", html, flags=re.S).encode() + b"".join(
        open(f, "rb").read() for f in (os.path.join(os.path.dirname(pag), m) for m in re.findall(r'<script src="([^":]+)"', html)) if os.path.isfile(f))).hexdigest()[:12]  # e os scripts do motor
    pasta = os.environ.get("PEDACOS") or os.path.join(proj, "studio", "out", "pedacos"); os.makedirs(pasta, exist_ok=True)  # PEDACOS: outra pasta (ex.: um estilo por pasta)
    reg_f = os.path.join(pasta, "pedacos.json")
    reg = json.load(open(reg_f)) if os.path.isfile(reg_f) else {}
    n = int((D - 1e-6) // PED) + 1
    lista, fazer = [], []
    for i in range(n):
        t0, t1 = round(i * PED, 3), round(min(D, (i + 1) * PED), 3)
        sig = assinatura(C, tpl_hash, t0, t1, i)
        f = os.path.join(pasta, f"p{i:03d}.mp4")
        forc = any(x <= t1 and y >= t0 for x, y in forcar)
        if forc or reg.get(str(i)) != sig or not os.path.isfile(f):
            fazer.append((i, t0, t1, sig, f))
        lista.append(f)
    print(f"{n} pedaços de {PED:.0f} s · refazer {len(fazer)}: " + (", ".join(f"{t0:.0f}–{t1:.0f}s" for _, t0, t1, _, _ in fazer) or "nenhum"))
    ini = time.time()

    def render(job):
        i, t0, t1, sig, f = job
        tmp = f + ".tmp.mp4"
        env = dict(os.environ, SUB=os.environ.get("SUB", "2"))
        r = subprocess.run(["nice", "-n", "10", "node", os.path.join(AQUI, "render3d.js"), pag, tmp, "30", f"de={t0}&ate={t1}"],
                           capture_output=True, text=True, env=env)
        if r.returncode != 0 or not os.path.isfile(tmp):
            raise SystemExit(f"pedaço {i} ({t0}–{t1}s) falhou: {r.stderr[-400:]}")
        os.replace(tmp, f)
        return i, sig

    with ThreadPoolExecutor(par) as ex:
        for i, sig in ex.map(render, fazer):
            reg[str(i)] = sig
            json.dump(reg, open(reg_f, "w"), indent=0)
    # junta sem re-codificar + som inteiro
    lst = os.path.join(pasta, "lista.txt")
    open(lst, "w").write("".join(f"file '{f}'\n" for f in lista))
    mix = os.path.join(proj, "assets", "audio", "mix.wav")
    som = ["-i", mix, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "256k", "-shortest"] if os.path.isfile(mix) else []
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, *som, "-c:v", "copy", "-movflags", "+faststart", saida], check=True)
    gasto = time.time() - ini
    print(f"ok: {saida} · {len(fazer)} de {n} pedaços refeitos em {gasto/60:.1f} min" + (f" (o resto foi reaproveitado)" if len(fazer) < n else ""))


if __name__ == "__main__":
    main()
