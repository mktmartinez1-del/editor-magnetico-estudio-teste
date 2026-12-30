#!/usr/bin/env python3
"""Entrega do vídeo pronto: pasta <video>_entrega com o vídeo, a capa, a legenda da publicação e a revisão final.

Uso:
  python3 entrega.py tudo <video.mp4> [--projeto PASTA] [--pedido ID]   prepara a pasta, separa quadros para a capa e roda a revisão automática
  python3 entrega.py capa <pasta_entrega> --headline "TEXTO" [--destaque "palavra"] [--t 8.2] [--alternativas "h2|h3"] [--ac "#CEFA20"]
  python3 entrega.py revisar <pasta_entrega>                            só a revisão automática (revisao.md + revisao-quadros.jpg)
  python3 entrega.py painel <pasta_entrega> <id-do-pedido>              mostra os 4 itens no painel (vídeo, capa, legenda, revisão)

Depois do "tudo", o Claude chama os 3 agentes (agente-capa, agente-publicacao, revisor-final), que escrevem
capa.png + capa-feed.png + capa-alternativas.txt, legenda.md e completam revisao.md. Ver SKILL.md, passo "Entrega".
"""
import glob, json, os, re, shutil, subprocess, sys, unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
SK = os.path.dirname(os.path.dirname(AQUI))                       # .../skills/editor-magnetico-estudio
EXPORT = os.environ.get("CONSTANCY_SAIDA") or os.path.expanduser("~/Constancy-Videos/exportacao")
FONTE = os.path.join(SK, "assets", "fonts", "Inter.ttf")
MAC = sys.platform == "darwin"
# zona segura do Reels (frações da tela 9:16): nada importante fora disto
ZX0, ZX1, ZY0, ZY1 = 70 / 1080, 1010 / 1080, 200 / 1920, 1540 / 1920
MARCA = {"bg": "#090B0A", "ac": "#CEFA20", "ink": "#F4F5F2", "onac": "#090B0A"}


def sh(cmd, **k):
    return subprocess.run(cmd, capture_output=True, text=True, **k)


def sem_acento(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


def duracao(v):
    r = sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", v])
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def visao(video, modo, tempos):
    """Vision da Apple (só Mac). Devolve a lista de quadros ou None."""
    if not MAC or not shutil.which("swift"):
        return None
    out = []
    for i in range(0, len(tempos), 40):  # em lotes, para não estourar a linha de comando
        r = sh(["swift", os.path.join(AQUI, "visao_apple.swift"), video, modo] + [f"{t:.2f}" for t in tempos[i:i + 40]], timeout=900)
        try:
            out += json.loads(r.stdout[r.stdout.index("{"):])["quadros"]
        except (ValueError, KeyError):
            return None
    return out


def ler_palavras(projeto):
    for rel in ("assets/transcript.json", "assets/transcricoes/principal.json"):
        p = os.path.join(projeto or "", rel)
        if projeto and os.path.isfile(p):
            d = json.load(open(p, encoding="utf-8"))
            ws = d["words"] if isinstance(d, dict) else d
            return [{"t": float(w["start"]), "f": float(w["end"]), "p": str(w["text"]).strip()} for w in ws if str(w.get("text", "")).strip()]
    return None


def transcrever(video, pasta):
    """sem projeto: transcreve o próprio vídeo com o motor do Editor Magnético Pro (HyperFrames)"""
    wav = os.path.join(pasta, ".voz.wav")
    sh(["ffmpeg", "-v", "error", "-y", "-i", video, "-vn", "-ac", "1", "-ar", "16000", wav])
    for eng in (["--engine", "parakeet"], ["--engine", "whisper", "--model", "large-v3", "--language", "pt"]):
        r = sh(["npx", "--yes", "hyperframes@0.9.81", "transcribe", wav, "--json", "-d", pasta] + eng)
        for l in reversed(r.stdout.splitlines()):
            if l.strip().startswith("{"):
                try:
                    res = json.loads(l)
                    if res.get("ok"):
                        d = json.load(open(res["transcriptPath"], encoding="utf-8"))
                        ws = d["words"] if isinstance(d, dict) else d
                        return [{"t": float(w["start"]), "f": float(w["end"]), "p": str(w["text"]).strip()} for w in ws if str(w.get("text", "")).strip()]
                except (ValueError, KeyError, OSError):
                    pass
    return []


# ---------------------------------------------------------------- preparar
def preparar(video, projeto=None, pedido=None):
    video = os.path.abspath(os.path.expanduser(video))
    if not os.path.isfile(video):
        sys.exit(f"vídeo não encontrado: {video}")
    base = re.sub(r"_leve$", "", os.path.splitext(os.path.basename(video))[0])
    pasta = os.path.join(EXPORT, base + "_entrega")
    os.makedirs(pasta, exist_ok=True)
    # o vídeo da entrega: o principal (não o _leve) quando existir
    principal = os.path.join(os.path.dirname(video), base + ".mp4")
    fonte = principal if os.path.isfile(principal) else video
    dst = os.path.join(pasta, "video.mp4")
    if not os.path.isfile(dst) or os.path.getsize(dst) != os.path.getsize(fonte):
        try:
            if os.path.exists(dst):
                os.remove(dst)
            os.link(fonte, dst)              # mesmo arquivo, sem ocupar espaço
        except OSError:
            shutil.copy2(fonte, dst)
    if not projeto and pedido:
        pf = os.path.expanduser(f"~/Constancy-Videos/pedidos/{pedido}.json")
        if os.path.isfile(pf):
            projeto = json.load(open(pf, encoding="utf-8")).get("projeto")
    projeto = os.path.abspath(os.path.expanduser(projeto)) if projeto else None
    ws = ler_palavras(projeto)
    if ws is None:
        print("  sem projeto com transcrição: transcrevendo o vídeo…")
        ws = transcrever(dst, pasta)
    leg = os.path.join(os.path.dirname(video), base + "_legenda.txt")
    ctx = {"video": os.path.basename(fonte), "duracao": round(duracao(dst), 2), "projeto": projeto, "pedido": pedido,
           "fala": " ".join(w["p"] for w in ws), "palavras": ws,
           "legenda_rascunho": open(leg, encoding="utf-8").read() if os.path.isfile(leg) else ""}
    if pedido:
        pf = os.path.expanduser(f"~/Constancy-Videos/pedidos/{pedido}.json")
        if os.path.isfile(pf):
            pd = json.load(open(pf, encoding="utf-8"))
            if projeto and pd.get("projeto") != projeto:   # o painel precisa do projeto para "corrigir só um trecho"
                pd["projeto"] = projeto; json.dump(pd, open(pf, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            ctx["cta"] = pd.get("cta", ""); ctx["obs"] = pd.get("observacao", pd.get("obs", "")); ctx["marca"] = pd.get("marca", "")
    # marca salva (perfil): cores, fonte, @ e nome para a capa e a legenda
    try:
        sys.path.insert(0, AQUI); import marca as MP
        m = MP.carregar(ctx.get("marca") or None)
        if m:
            ctx["marca"] = m["id"]; ctx["perfil"] = {k: m.get(k) for k in ("nome_marca", "arroba", "nome", "cargo", "cores", "hashtags", "voz", "cta")}
    except Exception:
        pass
    json.dump(ctx, open(os.path.join(pasta, "contexto.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return pasta


def ctx_de(pasta):
    return json.load(open(os.path.join(pasta, "contexto.json"), encoding="utf-8"))


# ---------------------------------------------------------------- capa
def fonte_capa(pasta, c=None):
    """a capa sai do vídeo bruto da pessoa (sem legenda nem motion por cima) quando o projeto existe; senão, do vídeo pronto"""
    c = c or ctx_de(pasta)
    for f in sorted(glob.glob(os.path.join(c.get("projeto") or "/nao", "assets", "video", "principal.*"))):
        if f.lower().endswith((".mp4", ".mov", ".m4v", ".webm")):
            return f
    return os.path.join(pasta, "video.mp4")


def candidatos(pasta, n=14):
    """quadros candidatos para a capa: rosto nítido, olhos abertos, expressivo (Vision no Mac; no Windows, o agente escolhe olhando a folha)"""
    c = ctx_de(pasta); v = fonte_capa(pasta, c); D = duracao(v) or c["duracao"]
    ts = [round(D * (0.06 + 0.88 * i / (n - 1)), 2) for i in range(n)]
    # evita instantes de piscada: 3 amostras próximas por ponto
    amostras = sorted({round(t + d, 2) for t in ts for d in (-0.2, 0, 0.2) if 0 < t + d < D})
    vis = visao(v, "rosto", amostras) or []
    lista = []
    for q in vis:
        r = q.get("rosto")
        if not r:
            continue
        olhos = r["olhos"]
        nota = r["q"] * 0.6 + (0.4 if olhos >= 0.26 else 0.15 if olhos >= 0.2 else 0) + min(r["h"], 0.4) * 0.5
        lista.append({"t": q["t"], "nota": round(nota, 3), "qualidade": round(r["q"], 3), "olhos": round(olhos, 3),
                      "rosto": {k: round(r[k], 3) for k in ("x", "y", "w", "h")}})
    lista.sort(key=lambda x: -x["nota"])
    if not lista:  # sem Vision: pontos fixos, o agente escolhe olhando a folha
        lista = [{"t": t, "nota": None} for t in ts]
    melhores = lista[:8]
    pc = os.path.join(pasta, ".capa"); os.makedirs(pc, exist_ok=True)
    fs = []
    for i, m in enumerate(melhores):
        f = os.path.join(pc, f"cand_{i}.jpg")
        sh(["ffmpeg", "-v", "error", "-y", "-ss", str(m["t"]), "-i", v, "-frames:v", "1", "-vf", "scale=270:-2", f])
        fs.append(f)
    if fs:
        # sem texto no quadro (nem todo ffmpeg tem drawtext): a ordem da folha é a de candidatos.json, da esquerda para a direita
        rotulo = ";".join(f"[{i}]pad=iw+6:ih:0:0:black[v{i}]" for i in range(len(melhores)))
        sh(["ffmpeg", "-v", "error", "-y", *sum((["-i", f] for f in fs), []), "-filter_complex",
            (rotulo + ";" + "".join(f"[v{i}]" for i in range(len(fs))) + f"hstack=inputs={len(fs)}") if len(fs) > 1 else rotulo.replace("[v0]", ""),
            os.path.join(pasta, ".capa", "candidatos.jpg")])
    json.dump(melhores, open(os.path.join(pc, "candidatos.json"), "w"), indent=1)
    return melhores


def cor_marca(c, ac=None):
    m = dict(MARCA)
    k = (c.get("perfil") or {}).get("cores") or {}
    if k:   # perfil de marca salvo vence o resto
        m.update({x: k[x] for x in ("bg", "ac", "ink", "onac") if k.get(x)})
        if ac:
            m["ac"] = ac
        return m
    if ac:
        m["ac"] = ac
    # se o projeto tem cores da marca no CONTEUDO (r02), usa
    for f in glob.glob(os.path.join(c.get("projeto") or "/nao", "studio", "*.py")):
        s = open(f, encoding="utf-8", errors="ignore").read()
        mm = re.search(r"['\"]cores['\"]\s*:\s*\{([^}]*)\}", s)
        if mm:
            for k in ("ac", "bg", "ink", "onac"):
                x = re.search(rf"['\"]{k}['\"]\s*:\s*['\"](#[0-9A-Fa-f]{{6}})['\"]", mm.group(1))
                if x and not (ac and k == "ac"):
                    m[k] = x.group(1)
            break
    return m


PAGINA = """<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{font-family:I;src:url('%(fonte)s');font-weight:100 900}
*{box-sizing:border-box}html,body{margin:0;background:#000}
#c{position:relative;width:1080px;height:%(H)dpx;overflow:hidden;background:%(bg)s;font-family:I,sans-serif}
#f{position:absolute;inset:0;background:url('%(foto)s') %(px).1f%% %(py).1f%%/cover no-repeat}
#g{position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,.35) 0%%,rgba(0,0,0,0) 22%%,rgba(0,0,0,0) %(gi)d%%,rgba(0,0,0,.78) %(gf)d%%,rgba(0,0,0,.88) 100%%)}
#h{position:absolute;left:80px;right:80px;bottom:%(base)dpx;color:%(ink)s;font-weight:900;font-size:%(fs)dpx;line-height:1.1;letter-spacing:-.045em;text-wrap:balance;text-shadow:0 6px 40px rgba(0,0,0,.45)}
#h b{color:%(onac)s;background:%(ac)s;padding:0 .14em;margin:0 -.04em;border-radius:.12em;box-decoration-break:clone;-webkit-box-decoration-break:clone;font-weight:900}
#t{position:absolute;left:80px;bottom:%(tb)dpx;width:120px;height:10px;border-radius:6px;background:%(ac)s}
</style></head><body><div id="c"><div id="f"></div><div id="g"></div><div id="t"></div><div id="h">%(txt)s</div></div></body></html>"""


def render_capa(pasta, headline, destaque, t, ac=None):
    c = ctx_de(pasta); v = fonte_capa(pasta, c); pc = os.path.join(pasta, ".capa")
    os.makedirs(pc, exist_ok=True)
    foto = os.path.join(pc, "quadro.png")
    sh(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", v, "-frames:v", "1", foto])
    vis = (visao(v, "rosto", [t]) or [{}])[0].get("rosto")
    cx = (vis["x"] + vis["w"] / 2) * 100 if vis else 50
    m = cor_marca(c, ac)
    fonte = FONTE
    try:
        import marca as MP
        pm = MP.carregar(c.get("marca") or None) if c.get("marca") else None
        if pm and MP.arquivo(pm, "fonte"):
            fonte = MP.arquivo(pm, "fonte")
    except Exception:
        pass
    txt = headline.strip()
    if destaque and destaque.lower() in txt.lower():
        i = txt.lower().index(destaque.lower())
        txt = txt[:i] + "<b>" + txt[i:i + len(destaque)] + "</b>" + txt[i + len(destaque):]
    nome_pw = None
    for cand in (os.path.join(SK, "studio", "node_modules", "playwright-core"),):
        if os.path.isdir(cand):
            nome_pw = cand
    if not nome_pw:
        sys.exit("falta o playwright-core do Editor Magnético Pro (rode o instalador)")
    saidas = []
    # 9:16: texto embaixo, dentro do recorte 4:5 do perfil (y até ~1635) e acima da barra do Reels
    for nome, H, base, fs, gi, gf in (("capa.png", 1920, 400, 124, 34, 74), ("capa-feed.png", 1350, 110, 104, 38, 82)):
        html = os.path.join(pc, nome + ".html")
        open(html, "w", encoding="utf-8").write(PAGINA % dict(fonte="file://" + fonte, H=H, foto="file://" + foto, px=cx, py=30,
                                                              bg=m["bg"], ink="#FFFFFF", ac=m["ac"], onac=m["onac"], base=base, tb=base - 40 + (0 if H > 1500 else 10) - 30,
                                                              fs=fs, gi=gi, gf=gf, txt=txt))
        saidas.append((html, os.path.join(pasta, nome), H))
    js = os.path.join(pc, "foto.js")
    codigo = ("""const pw=require(%r);(async()=>{const b=await pw.chromium.launch({args:['--allow-file-access-from-files']});
for(const [h,o,H] of %s){const p=await b.newPage({viewport:{width:1080,height:H}});await p.goto('file://'+h);await p.evaluate(()=>document.fonts.ready);
 // headline cabe em 2 linhas: diminui a letra se precisar
 await p.evaluate(()=>{const e=document.getElementById('h');let f=parseFloat(getComputedStyle(e).fontSize);const lh=()=>e.getBoundingClientRect().height/(f*1.1);while(lh()>2.2&&f>64){f-=4;e.style.fontSize=f+'px';}});
 await p.screenshot({path:o});await p.close();}await b.close();})();""" % (nome_pw, json.dumps(saidas)))
    exe = None
    try:
        exe = sh(["npx", "--yes", "hyperframes@0.9.81", "browser", "path"]).stdout.strip().splitlines()[-1]
    except IndexError:
        pass
    env = dict(os.environ)
    if exe and os.path.exists(exe):
        codigo = codigo.replace("chromium.launch({", f"chromium.launch({{executablePath:{json.dumps(exe)},")
    with open(js, "w") as fh:
        fh.write(codigo)
    r = sh(["node", js], env=env, timeout=300)
    if r.returncode != 0:
        sys.exit("a capa não renderizou: " + r.stderr[-600:])
    return [o for _, o, _ in saidas]


# ---------------------------------------------------------------- revisão automática
def lufs(f, filtro=None):
    r = sh(["ffmpeg", "-hide_banner", "-i", f] + (["-af", filtro + ",ebur128=peak=true"] if filtro else ["-af", "ebur128=peak=true"]) + ["-f", "null", "-"])
    i = re.findall(r"I:\s+(-?[0-9.]+) LUFS", r.stderr); pk = re.findall(r"Peak:\s+(-?[0-9.]+) dBFS", r.stderr)
    return (float(i[-1]) if i else None, float(pk[-1]) if pk else None)


def cinza(v, t, w=48, h=86):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, t):.2f}", "-i", v, "-frames:v", "1", "-vf", f"scale={w}:{h},format=gray", "-f", "rawvideo", "-"], capture_output=True)
    return r.stdout


def dif(a, b):
    if not a or not b or len(a) != len(b):
        return 0
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


def mmss(t):
    return f"{int(t // 60)}:{t % 60:04.1f}"


def revisar(pasta):
    c = ctx_de(pasta); v = os.path.join(pasta, "video.mp4"); D = duracao(v); P = c.get("projeto")
    itens, criticos = [], []
    ok = lambda s: itens.append(("OK", s))
    at = lambda s: itens.append(("ATENÇÃO", s))

    def crit(s):
        itens.append(("CRÍTICO", s)); criticos.append(s)
    # 1. o arquivo abre e toca do começo ao fim
    r = sh(["ffmpeg", "-v", "error", "-i", v, "-f", "null", "-"], timeout=1800)
    erros = [l for l in r.stderr.splitlines() if l.strip()]
    (crit(f"O arquivo tem {len(erros)} erro(s) de leitura (ex.: {erros[0][:120]}). Exporte de novo.") if erros else ok(f"O vídeo abre e toca até o fim ({mmss(D)})."))
    pr = sh(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate,codec_name,pix_fmt,color_space,color_range,bit_rate", "-of", "json", v])
    try:
        st = json.loads(pr.stdout)["streams"][0]
        if (st["width"], st["height"]) != (1080, 1920):
            at(f"Tamanho {st['width']}×{st['height']} (o ideal para Reels é 1080×1920).")
        else:
            ok("1080×1920, " + st["codec_name"] + ", " + st["pix_fmt"] + ".")
        # padrão de entrega do Reels: H.264, yuv420p, cores BT.709 em faixa limitada (sem isso o Instagram pode lavar ou escurecer as cores)
        prob = []
        if st.get("codec_name") != "h264": prob.append(f"codec {st.get('codec_name')} (use H.264)")
        if st.get("pix_fmt") != "yuv420p": prob.append(f"{st.get('pix_fmt')} (use yuv420p)")
        if st.get("color_space") not in ("bt709", None, "unknown"): prob.append(f"cor {st.get('color_space')} (use BT.709)")
        if st.get("color_range") == "pc": prob.append("faixa de cor cheia (use limitada/tv)")
        # checagens do reel-export (charlie947/motion-graphics-skills, MIT): um áudio AAC e faststart
        au = sh(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_name", "-of", "csv=p=0", v]).stdout.split()
        if not au: prob.append("sem faixa de áudio (o Instagram pode recusar; ponha um AAC, mesmo mudo)")
        elif au[0] != "aac": prob.append(f"áudio {au[0]} (use AAC)")
        with open(v, "rb") as fh:
            cab = fh.read(1 << 20)
        im, id_ = cab.find(b"moov"), cab.find(b"mdat")
        if im < 0 or (0 <= id_ < im): prob.append("sem faststart (o vídeo só começa a tocar depois de baixar inteiro; exporte com -movflags +faststart)")
        br = int(st.get("bit_rate") or 0)
        if br and br < 6_000_000: prob.append(f"{br/1e6:.1f} Mb/s (baixo para Reels; exporte acima de 8 Mb/s)")
        (at("Formato de entrega: " + "; ".join(prob) + ".") if prob else
         ok(f"Pronto para o Reels: H.264, yuv420p, BT.709 em faixa limitada, áudio AAC, faststart {'sem marcação de cor (o Instagram assume BT.709)' if st.get('color_space') in (None, 'unknown') else ''}{', ' + format(br/1e6, '.1f') + ' Mb/s (alta qualidade)' if br else ''}.".replace(" ,", ",")))
    except (ValueError, KeyError, IndexError):
        crit("Não achei a trilha de vídeo.")
    # 2. volume: voz em torno de -14 LUFS
    I, pk = lufs(v)
    if I is None:
        crit("Não achei o áudio do vídeo.")
    else:
        msg = f"Volume {I:.1f} LUFS, pico {pk:.1f} dBFS"
        if abs(I + 14) <= 1.5 and pk <= -0.5:
            ok(msg + " (alvo -14 LUFS, pico abaixo de -1).")
        elif abs(I + 14) > 3:
            crit(msg + ": longe do alvo de -14 LUFS. Rode o mixar.py de novo.")
        else:
            at(msg + ": perto, mas fora do ideal (-14 LUFS, pico até -1 dBFS).")
    # voz na frente: música e efeitos abaixo
    if P and os.path.isfile(os.path.join(P, "audio", "cues.json")):
        cues = json.load(open(os.path.join(P, "audio", "cues.json"), encoding="utf-8"))
        alto = [q for q in cues if float(q.get("vol", 0)) > 0.3]
        (at(f"{len(alto)} efeito(s) com volume acima de 0,3 (ex.: {alto[0].get('som')} em {alto[0].get('t')} s): podem competir com a voz.") if alto
         else ok(f"{len(cues)} efeitos sonoros, todos discretos (volume até 0,3), abaixo da voz."))
    voz = os.path.join(P or "/nao", "assets", "audio", "voz.wav")
    if os.path.isfile(voz) and I is not None:
        Iv, _ = lufs(voz)
        if Iv is not None:
            # a voz sozinha medida contra o vídeo inteiro: se a mistura soa muito mais alta que a voz normalizada, a trilha está forte
            ok("A voz está na frente da trilha.") if I - Iv < 4 else at(f"A mistura está {I - Iv:.1f} dB acima da voz sozinha: música/efeitos podem estar fortes.")
    # 3. quadros pretos e congelados
    r = sh(["ffmpeg", "-hide_banner", "-i", v, "-vf", "blackdetect=d=0.25:pix_th=0.08", "-an", "-f", "null", "-"], timeout=1800)
    pretos = [(float(a), float(b)) for a, b in re.findall(r"black_start:([0-9.]+) black_end:([0-9.]+)", r.stderr)]
    meio = [p for p in pretos if p[0] > 0.2 and p[1] < D - 0.2]
    if meio:
        crit("Tela preta no meio do vídeo: " + ", ".join(f"{mmss(a)}–{mmss(b)}" for a, b in meio[:5]) + ".")
    elif pretos:
        at("Tela preta no começo ou no fim: " + ", ".join(f"{mmss(a)}–{mmss(b)}" for a, b in pretos[:3]) + ".")
    else:
        ok("Nenhum quadro preto.")
    r = sh(["ffmpeg", "-hide_banner", "-i", v, "-vf", "freezedetect=n=0.002:d=2.5", "-an", "-f", "null", "-"], timeout=1800)
    fz = re.findall(r"freeze_start: ([0-9.]+).*?freeze_duration: ([0-9.]+)", r.stderr, re.S)
    (at("Imagem parada por mais de 2,5 s em " + ", ".join(f"{mmss(float(a))} ({float(b):.1f} s)" for a, b in fz[:4]) + ": confira se não travou.") if fz
     else ok("Nenhuma imagem congelada."))
    # 4. começo e fim
    ws = c.get("palavras") or []
    if ws:
        t0, tf = ws[0]["t"], ws[-1]["f"]
        ok(f"A fala começa em {t0:.1f} s (gancho no 1º segundo).") if t0 <= 0.8 else at(f"A fala só começa em {t0:.1f} s: corte o começo para o gancho entrar no 1º segundo.")
        sobra = D - tf
        if sobra < 0.12:
            # confere o som nos últimos 0,12 s: se ainda está alto, a palavra foi cortada
            r2 = sh(["ffmpeg", "-hide_banner", "-sseof", "-0.12", "-i", v, "-af", "volumedetect", "-vn", "-f", "null", "-"])
            mv = re.findall(r"mean_volume: (-?[0-9.]+) dB", r2.stderr)
            fim_db = float(mv[0]) if mv else -99
            if fim_db > -32:
                crit(f"O som ainda está alto no último quadro ({fim_db:.0f} dB): a última palavra pode estar cortada. Deixe uns 0,3 s depois dela.")
            else:
                at(f"O vídeo termina logo depois da última palavra ({sobra:.2f} s). Não cortou, mas 0,3 s de respiro fica mais limpo.")
        elif sobra > 3:
            at(f"Sobram {sobra:.1f} s depois da última palavra: encurte o final ou ponha o CTA ali.")
        else:
            ok(f"O fim está limpo ({sobra:.1f} s depois da última palavra).")
    # 5. textos na tela: zona segura, cortados nas bordas e legenda × fala (Vision no Mac)
    passo = 1.0 if D <= 90 else 2.0
    ts = [round(0.5 + i * passo, 2) for i in range(int((D - 0.6) / passo) + 1)]
    lidos = visao(v, "texto", ts)
    if lidos is None:
        at("Leitura dos textos na tela não feita (só no Mac). Olhe a folha revisao-quadros.jpg.")
    else:
        fora, borda, estranhas, perto, total = [], [], {}, 0, 0
        fala = {}
        for w in ws:
            k = re.sub(r"[^a-z0-9]", "", sem_acento(w["p"]))
            if k:
                fala.setdefault(k, []).append(w["t"])
        for q in lidos:
            for tx in q.get("textos", []):
                if tx["conf"] < 0.5 or len(tx["txt"].strip()) < 2:
                    continue
                x0, y0, x1, y1 = tx["x"], tx["y"], tx["x"] + tx["w"], tx["y"] + tx["h"]
                if x0 < 0.008 or x1 > 0.992 or y0 < 0.004 or y1 > 0.996:
                    borda.append((q["t"], tx["txt"]))
                elif x0 < ZX0 - 0.01 or x1 > ZX1 + 0.01 or y0 < ZY0 - 0.01 or y1 > ZY1 + 0.01:
                    fora.append((q["t"], tx["txt"], y0))
                for pal in re.findall(r"[\wÀ-ÿ]+", tx["txt"]):
                    k = re.sub(r"[^a-z0-9]", "", sem_acento(pal))
                    if len(k) < 4 or k.isdigit():
                        continue
                    total += 1
                    if k in fala:
                        perto += any(abs(t - q["t"]) <= 2.5 for t in fala[k])
                    else:
                        estranhas.setdefault(pal, q["t"])
        if borda:   # texto na borda durante uma transição (cartão deslizando) some meio segundo depois: só fica o que persiste
            de_novo = visao(v, "texto", sorted({round(t + 0.5, 2) for t, _ in borda})) or []
            fixo = {q["t"] for q in de_novo if any(tx["conf"] >= 0.5 and len(tx["txt"].strip()) >= 2 and
                    (tx["x"] < 0.008 or tx["x"] + tx["w"] > 0.992 or tx["y"] < 0.004 or tx["y"] + tx["h"] > 0.996) for tx in q.get("textos", []))}
            passou = [(t, s) for t, s in borda if round(t + 0.5, 2) not in fixo]
            borda = [(t, s) for t, s in borda if round(t + 0.5, 2) in fixo]
            if passou:
                ok("Texto na borda só durante a passagem de um cartão (some em meio segundo): " + ", ".join(sorted({mmss(t) for t, _ in passou})) + ".")
        (crit("Texto cortado na borda da tela: " + "; ".join(f"{mmss(t)} \"{s[:30]}\"" for t, s in borda[:5]) + ".") if borda
         else ok("Nenhum texto cortado nas bordas."))
        (at("Texto fora da zona segura do Reels (pode ficar embaixo dos botões ou do nome): " + "; ".join(f"{mmss(t)} \"{s[:30]}\" (altura {y*100:.0f}%)" for t, s, y in fora[:6]) + ".") if fora
         else ok("Todos os textos dentro da zona segura do Reels."))
        if total:
            pct = 100 * perto / total
            (ok(f"Legenda acompanha a fala ({pct:.0f}% das palavras lidas na tela aparecem até 2,5 s de quando são ditas).") if pct >= 50
             else at(f"Só {pct:.0f}% das palavras lidas na tela aparecem perto de quando são ditas: confira o tempo da legenda."))
        if estranhas:
            lst = sorted(estranhas.items(), key=lambda x: x[1])[:12]
            at("Palavras na tela que não estão na fala (confira a grafia; títulos de motion e números podem ser normais): " + ", ".join(f"\"{p}\" ({mmss(t)})" for p, t in lst) + ".")
    # 6. motions na frase certa
    pm = os.path.join(P or "/nao", "studio", "plano-motions.json")
    ed = os.path.join(P or "/nao", "studio", "edicao.json")
    plano = None
    if os.path.isfile(ed):   # o que foi montado de verdade (cenas do r02) vale mais que o plano automático
        cs = json.load(open(ed, encoding="utf-8")).get("conteudo", {}).get("cenas", [])
        plano = [{"entra": c["ini"], "motion": c.get("tipo"), "palavra": (c.get("h2") or c.get("h1") or "")[:30]} for c in cs if c.get("ini", 0) > 0.5 and c.get("tipo")]
    elif os.path.isfile(pm):
        plano = [f for f in json.load(open(pm, encoding="utf-8")).get("frases", []) if f.get("motion")]
    if plano:
        ruins = []
        for f in plano:
            e = float(f["entra"])
            if e + 0.8 > D:
                continue
            if dif(cinza(v, e - 0.35), cinza(v, e + 0.8)) < 6:
                ruins.append(f)
        (at("Motion que talvez não apareceu na hora da frase: " + "; ".join(f"{mmss(f['entra'])} {f['motion']} (\"{f['palavra']}\")" for f in ruins[:6]) + ". Olhe esses instantes.") if ruins
         else ok(f"Os {len(plano)} motions entram na frase certa (a imagem muda na palavra-gatilho)."))
    # folha de quadros para o revisor olhar
    fs = []
    for i in range(10):
        t = D * (0.03 + 0.94 * i / 9); f = os.path.join(pasta, ".capa", f"rev_{i}.jpg"); os.makedirs(os.path.dirname(f), exist_ok=True)
        sh(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", v, "-frames:v", "1", "-vf",
            "scale=216:384,pad=222:384:0:0:black", f])
        fs.append(f)
    sh(["ffmpeg", "-v", "error", "-y", *sum((["-i", f] for f in fs), []), "-filter_complex", "".join(f"[{i}]" for i in range(len(fs))) + f"hstack=inputs={len(fs)}",
        os.path.join(pasta, "revisao-quadros.jpg")])
    tempos_folha = [mmss(D * (0.03 + 0.94 * i / 9)) for i in range(10)]
    # relatório
    topo = ("## ⛔ ERROS CRÍTICOS: corrija antes de postar\n" + "\n".join(f"- {s}" for s in criticos)) if criticos else "## ✅ Sem erros críticos: pode postar"
    n_at = sum(1 for k, _ in itens if k == "ATENÇÃO")
    md = [f"# Revisão final · {c['video']}", "", topo, "", f"{sum(1 for k,_ in itens if k=='OK')} OK · {n_at} atenção · {len(criticos)} crítico(s)", "",
          "| | Item |", "|---|---|"] + [f"| {k} | {s.replace('|', '/')} |" for k, s in itens] + ["",
          "## Olhar humano (revisor-final)", "", "Folha revisao-quadros.jpg (da esquerda para a direita): " + " · ".join(tempos_folha), "", "_O agente revisor-final completa esta parte depois de olhar revisao-quadros.jpg e os instantes marcados._", ""]
    open(os.path.join(pasta, "revisao.md"), "w", encoding="utf-8").write("\n".join(md))
    json.dump({"criticos": criticos, "itens": itens}, open(os.path.join(pasta, ".revisao.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return criticos, itens


# ---------------------------------------------------------------- painel
def painel(pasta, pid):
    pasta = os.path.abspath(pasta)
    st = os.path.join(SK, "studio", "painel", "status.py")
    r = sh([sys.executable, st, pid, "--entrega", pasta])
    print(r.stdout.strip() or r.stderr.strip())


def main():
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    op = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    if a[0] == "tudo":
        pasta = preparar(a[1], op("--projeto"), op("--pedido"))
        print("pasta da entrega:", pasta)
        cs = candidatos(pasta)
        print(f"capa: {len(cs)} quadros candidatos em .capa/candidatos.jpg (melhor: t={cs[0]['t'] if cs else '?'})")
        cr, it = revisar(pasta)
        print(f"revisão: {sum(1 for k,_ in it if k=='OK')} OK, {sum(1 for k,_ in it if k=='ATENÇÃO')} atenção, {len(cr)} crítico(s) -> revisao.md")
        print("próximo: chame os agentes agente-capa, agente-publicacao e revisor-final com esta pasta; depois: entrega.py painel <pasta> <id>")
    elif a[0] == "capa":
        pasta = a[1]
        t = op("--t")
        if t is None:
            cf = os.path.join(pasta, ".capa", "candidatos.json")
            cs = json.load(open(cf)) if os.path.isfile(cf) else candidatos(pasta)
            t = cs[0]["t"] if cs else 1.0
        fs = render_capa(pasta, op("--headline", ""), op("--destaque"), float(t), op("--ac"))
        alt = op("--alternativas")
        if alt:
            open(os.path.join(pasta, "capa-alternativas.txt"), "w", encoding="utf-8").write(
                "Headline usada na capa:\n" + op("--headline", "") + "\n\nAlternativas:\n" + "\n".join(f"- {x.strip()}" for x in alt.split("|") if x.strip()) + "\n")
        print("ok:", *fs)
    elif a[0] == "revisar":
        cr, _ = revisar(a[1]); print("críticos:", len(cr))
    elif a[0] == "painel":
        painel(a[1], a[2])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
