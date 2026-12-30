#!/usr/bin/env python3
"""Perfis de marca salvos: a pessoa preenche uma vez (cores, fonte, logo, @, nome e cargo) e o Editor Magnético Pro usa em todo vídeo:
motions (cores + uma fonte só), tela dividida r02, etiqueta de nome m39, CTAs m21/m35, capa (agente-capa) e legenda (agente-publicacao).

Onde fica: ~/Constancy-Videos/marcas/<id>/marca.json (+ logo.png e fonte.ttf/otf, se houver); a marca em uso: marcas/ativa.txt.
Mais de um perfil é normal (agência, várias contas): o pedido do painel traz "marca": "<id>".

Uso:
  python3 marca.py listar
  python3 marca.py mostrar [<id>]                 o perfil (sem id: o ativo), em JSON
  python3 marca.py ativar <id>
  python3 marca.py criar <id> --nome "Marca" --arroba @x --pessoa "Nome" --cargo "..." --ac "#E2B053" --bg "#0A1A3A" [--ink "#FFFFFF"] [--fonte arquivo.ttf] [--logo logo.png]
  python3 marca.py r02 [<id>]                     as cores no formato do r02-tela-dividida (CONTEUDO.cores)

Formato (marca.json):
  {"id","nome_marca","arroba","nome","cargo","cores":{"bg","ac","ink","sub","onac","card","bg2","ac2"},
   "fonte":{"arquivo":"fonte.ttf"|"","familia":"Inter","uma":true},"logo":"logo.png"|"","voz":"tom da legenda (opcional)",
   "hashtags":["#…"] (opcional), "cta":"palavra do comenta (opcional)"}
"""
import json, os, re, shutil, sys

MARCAS = os.path.expanduser(os.environ.get("CONSTANCY_MARCAS") or "~/Constancy-Videos/marcas")
ATIVA = os.path.join(MARCAS, "ativa.txt")


def slug(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:40] or "marca"


def hexok(c, padrao):
    c = str(c or "").strip()
    return c.upper() if re.fullmatch(r"#[0-9A-Fa-f]{6}", c) else padrao


def _rgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _hex(r, g, b):
    return "#%02X%02X%02X" % tuple(max(0, min(255, round(x))) for x in (r, g, b))


def mistura(a, b, k):
    ra, rb = _rgb(a), _rgb(b); return _hex(*[x + (y - x) * k for x, y in zip(ra, rb)])


def luz(h):
    r, g, b = [x / 255 for x in _rgb(h)]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def completar(m):
    """preenche o que falta a partir de 3 cores (destaque, fundo, texto): sub, onac, card, bg2, ac2"""
    k = m.setdefault("cores", {})
    k["ac"] = hexok(k.get("ac"), "#CEFA20"); k["bg"] = hexok(k.get("bg"), "#090B0A")
    escuro = luz(k["bg"]) < 0.5
    k["ink"] = hexok(k.get("ink"), "#FFFFFF" if escuro else "#111111")
    k.setdefault("sub", mistura(k["ink"], k["bg"], 0.35))
    k.setdefault("onac", "#111111" if luz(k["ac"]) > 0.55 else "#FFFFFF")
    k.setdefault("card", mistura(k["bg"], k["ink"], 0.07))
    k.setdefault("bg2", mistura(k["bg"], k["ink"], 0.04))
    k.setdefault("ac2", mistura(k["ac"], "#FFFFFF", 0.25))
    f = m.setdefault("fonte", {})
    f.setdefault("arquivo", ""); f.setdefault("familia", "Inter"); f.setdefault("uma", True)
    m.setdefault("logo", ""); m.setdefault("arroba", ""); m.setdefault("nome", ""); m.setdefault("cargo", "")
    if m.get("arroba") and not m["arroba"].startswith("@"):
        m["arroba"] = "@" + m["arroba"]
    return m


def listar():
    out = []
    if os.path.isdir(MARCAS):
        for d in sorted(os.listdir(MARCAS)):
            f = os.path.join(MARCAS, d, "marca.json")
            if os.path.isfile(f):
                try:
                    m = json.load(open(f, encoding="utf-8")); m["id"] = d; out.append(m)
                except ValueError:
                    pass
    return out


def ativa():
    i = open(ATIVA).read().strip() if os.path.isfile(ATIVA) else ""
    return i if i and os.path.isfile(os.path.join(MARCAS, i, "marca.json")) else ""


def ativar(i):
    if not os.path.isfile(os.path.join(MARCAS, i, "marca.json")):
        raise SystemExit(f"marca não encontrada: {i}")
    os.makedirs(MARCAS, exist_ok=True); open(ATIVA, "w").write(i)


def carregar(i=None):
    i = i or ativa()
    if not i:
        return None
    f = os.path.join(MARCAS, i, "marca.json")
    if not os.path.isfile(f):  # a marca de exemplo que vem no pacote (studio/marcas-exemplo/<id>)
        f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "marcas-exemplo", i, "marca.json")
    if not os.path.isfile(f):
        return None
    m = completar(json.load(open(f, encoding="utf-8"))); m["id"] = i; m["_pasta"] = os.path.dirname(f)
    return m


def arquivo(m, campo):
    """caminho absoluto do logo ou da fonte do perfil (ou '')"""
    v = (m.get("fonte") or {}).get("arquivo") if campo == "fonte" else m.get(campo)
    if not v:
        return ""
    p = os.path.join(m["_pasta"], v)
    return p if os.path.isfile(p) else ""


def salvar(dados, logo=None, fonte=None, ext_logo=".png", ext_fonte=".ttf"):
    """grava (ou atualiza) um perfil; logo e fonte em bytes. Devolve o id."""
    i = slug(dados.get("id") or dados.get("nome_marca") or dados.get("arroba") or "marca")
    pasta = os.path.join(MARCAS, i); os.makedirs(pasta, exist_ok=True)
    f = os.path.join(pasta, "marca.json")
    m = json.load(open(f, encoding="utf-8")) if os.path.isfile(f) else {}
    for k in ("nome_marca", "arroba", "nome", "cargo", "voz", "cta", "publico", "oferta", "sensacao", "nunca"):
        if k in dados:
            m[k] = str(dados[k] or "").strip()[:200]
    if "hashtags" in dados:
        m["hashtags"] = [h for h in (dados["hashtags"] or [])][:8]
    if "cores" in dados:
        m["cores"] = {k: hexok(v, None) for k, v in (dados["cores"] or {}).items() if hexok(v, None)}
    m.setdefault("fonte", {})
    if "fonte" in dados and isinstance(dados["fonte"], dict):
        fam = str(dados["fonte"].get("familia") or "Inter")
        m["fonte"].update(familia=fam, uma=bool(dados["fonte"].get("uma", True)))
        if fam in ("Inter", "Manrope") and not fonte:
            m["fonte"]["arquivo"] = "" if fam == "Inter" else "Manrope.ttf"
            if fam == "Manrope":
                src = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets", "fonts", "Manrope.ttf")
                if os.path.isfile(src):
                    shutil.copy2(src, os.path.join(pasta, "Manrope.ttf"))
    if logo:
        n = "logo" + (ext_logo if ext_logo in (".png", ".jpg", ".jpeg", ".webp", ".svg") else ".png")
        open(os.path.join(pasta, n), "wb").write(logo); m["logo"] = n
    if fonte:
        n = "fonte" + (ext_fonte if ext_fonte in (".ttf", ".otf", ".woff", ".woff2") else ".ttf")
        open(os.path.join(pasta, n), "wb").write(fonte); m["fonte"]["arquivo"] = n; m["fonte"]["familia"] = dados.get("fonte", {}).get("familia") or "Marca"
    m["id"] = i
    m = completar(m)
    json.dump(m, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    ficha(m, pasta)
    if not ativa():
        ativar(i)
    return i


PAPEIS = {"bg": "fundo do vídeo e da capa", "bg2": "fundo secundário (degradê)", "card": "cartões e painéis", "chip": "etiquetas pequenas",
          "ink": "texto principal", "sub": "texto secundário", "ac": "destaque: a palavra-chave, números, botões", "ac2": "destaque mais claro (brilho)",
          "onac": "texto em cima do destaque", "vermelho": "alerta / selo", "azul": "detalhe"}


def ficha(m, pasta=None):
    """marca.md: a ficha da marca que todo agente lê antes de criar (ideia do brand.md + MOTION.md do brand-intake,
    de charlie947/motion-graphics-skills, MIT). Só o que a pessoa informou; o que falta fica "PERGUNTE"."""
    pasta = pasta or os.path.join(MARCAS, m["id"])
    q = lambda k: (m.get(k) or "").strip() or "PERGUNTE (não informado)"
    K = m.get("cores") or {}
    f = m.get("fonte") or {}
    linhas = [f"# Marca · {m.get('nome_marca') or m['id']}", "",
              "## Quem é e o que faz", f"{q('nome_marca')} · {q('arroba')} · {q('nome')}, {q('cargo')}", "",
              "## Para quem é", q("publico"), "",
              "## O que divulga (com o link real)", q("oferta"), "",
              "## O que a pessoa deve sentir no 1º segundo", q("sensacao"), "",
              "## Cores (hex) e para que serve cada uma"] + \
             [f"- `{v}` {k}: {PAPEIS.get(k, '')}" for k, v in K.items()] + ["",
              "## Fonte", f"{f.get('familia') or 'Inter'} ({'arquivo ' + f['arquivo'] if f.get('arquivo') else 'do Editor Magnético Pro'}), uma fonte só em tudo (títulos, motions 3D, capa).", "",
              "## Movimento (padrão do Editor Magnético Pro)",
              "- 30 fps; entra com ease-out em 0,3–0,5 s, segura enquanto a frase é dita, sai em 0,25 s. Sem quique, sem confete.",
              "- Título nunca aparece antes da palavra ser dita. Textos dentro da zona segura do Reels.", "",
              "## Nunca", q("nunca"), "- Nunca inventar número, depoimento ou @. Usar só o que a pessoa deu.", "",
              "## Logo", m.get("logo") or "sem logo (usa a inicial na cor de destaque)", ""]
    open(os.path.join(pasta, "marca.md"), "w", encoding="utf-8").write("\n".join(linhas))
    return os.path.join(pasta, "marca.md")


def cores_r02(m):
    """CONTEUDO.cores do r02-tela-dividida a partir do perfil"""
    k = completar(dict(m))["cores"]
    return dict(bg=k["bg"], card=k["card"], card2=mistura(k["card"], k["ink"], 0.05), line=mistura(k["card"], k["ink"], 0.14), ink=k["ink"], sub=k["sub"],
                ac=k["ac"], acg=f"linear-gradient(180deg,{k['ac2']},{mistura(k['ac'], '#000000', 0.12)})", onac=k["onac"],
                red=k.get("vermelho", "#E5484D"), deep=mistura(k["bg"], k["ink"], 0.03), soft=mistura(k["card"], k["ink"], 0.08),
                muted=mistura(k["card"], k["ink"], 0.12), sky=k.get("azul", "#6FA3E6"))


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    op = lambda k, d=None: a[a.index(k) + 1] if k in a else d
    if a[0] == "listar":
        at = ativa()
        for m in listar():
            print(("* " if m["id"] == at else "  ") + f"{m['id']:<20} {m.get('nome_marca','')} {m.get('arroba','')}")
    elif a[0] == "mostrar":
        m = carregar(a[1] if len(a) > 1 else None); print(json.dumps(m, ensure_ascii=False, indent=1) if m else "nenhuma marca")
    elif a[0] == "ativar":
        ativar(a[1]); print("ativa:", a[1])
    elif a[0] == "r02":
        m = carregar(a[1] if len(a) > 1 else None); print(json.dumps(cores_r02(m) if m else {}, ensure_ascii=False))
    elif a[0] == "criar":
        lg, ft = op("--logo"), op("--fonte")
        i = salvar({"id": a[1], "nome_marca": op("--nome", a[1]), "arroba": op("--arroba", ""), "nome": op("--pessoa", ""), "cargo": op("--cargo", ""),
                    "cores": {"ac": op("--ac"), "bg": op("--bg"), "ink": op("--ink")}, "fonte": {"familia": "Inter", "uma": True}},
                   open(lg, "rb").read() if lg else None, open(ft, "rb").read() if ft else None,
                   os.path.splitext(lg or ".png")[1].lower(), os.path.splitext(ft or ".ttf")[1].lower())
        print("ok:", i)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
