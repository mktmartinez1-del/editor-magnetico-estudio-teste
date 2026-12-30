#!/usr/bin/env python3
"""Padrão do Editor Magnético: a base que toda edição segue (studio/estilos/000-padrao.json). Uso interno do Claude.

  python3 padrao.py planejar <projeto> [podcast|dividida|so-motion]   sugere o roteiro, batida por batida, a partir da fala
  python3 padrao.py conferir <projeto> <roteiro.json> [estilo]        confere o roteiro contra as regras do padrão

O plano é um rascunho: troque os motions pelo que ilustra ao pé da letra e deixe a palavra forte só no que importa.
O estilos.py usa este arquivo sozinho: completa os letreiros das batidas sem texto e põe o som em cada entrada.
"""
import json, pathlib, re, sys, unicodedata

AQUI = pathlib.Path(__file__).resolve().parent
ARQ = AQUI.parent / 'estilos/000-padrao.json'
NUM = dict(zip('dois duas três quatro cinco seis sete oito nove dez cem mil'.split(), '2 2 3 4 5 6 7 8 9 10 100 mil'.split()))
VAZIAS = set('a o as os um uma uns umas de do da dos das em no na nos nas e que se eu ele ela eles elas voce voces me te lhe meu minha seu sua nosso nossa com por pra para pro ao aos mais muito '
             'ja so esse essa isso este esta isto aquele aquela aqui la ali agora entao mas ou como quando onde ser ter tem vai vou foi era sao esta estamos estou deixa fazer tudo toda todo todos todas '
             'coisa coisas mesmo gente ai bem nao sim sabendo primeiro segundo terceiro quer pode'.split())
SOLTAS = set('a o as os um uma de do da dos das em no na nos nas e que com por pra para pro ao eu te me se mais'.split())   # não termina linha nem batida nelas
NOTICIA = set('noticia manchete jornal reportagem materia pesquisa estudo saiu'.split())
ORDEM = {'primeiro': 1, 'primeira': 1, 'segundo': 2, 'segunda': 2, 'terceiro': 3, 'terceira': 3, 'quarto': 4, 'quinto': 5}
CTA = set('segue siga salva salve comenta comente compartilha clica link'.split())


def carregar():
    return json.loads(ARQ.read_text(encoding='utf-8'))


def nrm(s):
    s = unicodedata.normalize('NFD', str(s).lower())
    return re.sub(r'[^a-z0-9]', '', ''.join(c for c in s if unicodedata.category(c) != 'Mn'))


def limpa(s):
    return re.sub(r'[.,!?:;…]+$', '', str(s))


def cidades():
    t = (AQUI / 'mapas.js').read_text(encoding='utf-8')
    return json.loads(t[t.index('window.MAPAS=') + 13:t.rindex(';')])['cidades']


def batidas(W, maximo=3.0):
    """parte a fala em batidas (uma ideia cada): pontuação forte, pausa, e frase longa cortada antes de 'que', 'com', 'e'…"""
    out, cur = [], []
    for i, w in enumerate(W):
        cur.append(w); prox = W[i + 1] if i + 1 < len(W) else None
        if prox is None or prox[0] - w[1] > .45 or w[2][-1:] in '.!?':
            out.append(cur); cur = []
    fim = []
    while out:
        b = out.pop(0)
        if b[-1][1] - b[0][0] > maximo and len(b) > 5:
            meio = (b[0][0] + b[-1][1]) / 2
            cs = [i for i in range(3, len(b) - 1) if b[i - 1][2][-1:] in ',;:' or (nrm(b[i][2]) in ('que', 'com', 'e', 'mas', 'porque', 'pra', 'para', 'sabendo', 'de', 'do') and nrm(b[i - 1][2]) not in SOLTAS)]
            if cs:
                k = min(cs, key=lambda i: abs(b[i][0] - meio) - (.6 if b[i - 1][2][-1:] in ',;:' else 0)); out[:0] = [b[:k], b[k:]]; continue
        fim.append(b)
    return fim


def lugar(b, cid=None):
    """(índice da palavra, quantas palavras, chave) do primeiro lugar conhecido na batida"""
    cid = cid or cidades(); p = [nrm(w[2]) for w in b]
    for i in range(len(p)):      # o primeiro lugar dito (a cidade costuma vir antes do país)
        for n in (3, 2, 1):
            k = ' '.join(p[i:i + n])
            if k in cid and k not in ('natal', 'vitoria', 'salvador', 'belem') or (k in cid and i and p[i - 1] == 'em'):
                return i, n, k
    return None


def forte(b, destaques=(), gancho=False):
    """a palavra que importa: lugar, número com o que ele conta, ou um destaque do roteiro. Sem nada disso, a batida fica só com o apoio."""
    p = [nrm(w[2]) for w in b]; D = {nrm(d) for d in destaques}
    l = lugar(b)
    if l:
        return l[0], l[1]
    for i, x in enumerate(p):
        if re.fullmatch(r'\d+', x) or (limpa(b[i][2]).lower() in NUM and x != 'mil'):
            n = 1
            if i + 1 < len(p) and p[i + 1] in ('mil', 'milhoes', 'milhao', 'por'):
                n = 2
            elif i + 1 < len(p) and len(p[i + 1]) <= 7 and p[i + 1] not in VAZIAS:
                n = 2
            return i, n
    for i, x in enumerate(p):
        if x in D:
            return i, 1
    if gancho:
        c = [i for i, x in enumerate(p) if x not in VAZIAS and len(x) > 3]
        if c:
            return max(c, key=lambda i: (len(p[i]) <= 10, len(p[i]))), 1
    return None


def linhas(ps, largura=24):
    """quebra o apoio em linhas curtas, sem deixar artigo sozinho no fim da linha"""
    L, cur = [], []
    for w in ps:
        if cur and len(' '.join(cur + [w])) > largura:
            resto = []
            while len(cur) > 1 and nrm(cur[-1]) in SOLTAS:
                resto.insert(0, cur.pop())
            L.append(' '.join(cur)); cur = resto
        cur.append(w)
    if cur:
        L.append(' '.join(cur))
    return L


def dizer(ws):
    return ' '.join(NUM.get(limpa(w[2]).lower(), limpa(w[2])) for w in ws)


def letreiro(b, fim, sobre_motion=False, destaques=(), gancho=False, largura=24):
    """textos de uma batida: apoio pequeno + palavra gigante (atrás da pessoa) + o que vem depois, na frente. Em cima de motion, só o apoio."""
    f = forte(b, destaques, gancho); base = dict(ini=round(b[0][0] - .08, 2), fim=round(fim, 2), ani='gigante')
    baixo = lambda s: s[:1].lower() + s[1:] if not s.split()[0].isupper() or len(s.split()[0]) == 1 else s
    if sobre_motion or not f:
        ls = linhas([limpa(w[2]) for w in b], largura)
        return [dict(base, texto='|'.join([baixo(l) for l in ls[:-1]] + ['_' + baixo(ls[-1]) + '_']), papel='apoio')]
    i, n = f; antes, meio, depois = b[:i], b[i:i + n], b[i + n:]
    out = [dict(base, texto='|'.join([baixo(l) for l in linhas([limpa(w[2]) for w in antes])] + ['*' + dizer(meio) + '*']), papel='forte')]
    while depois and nrm(depois[-1][2]) in SOLTAS:
        depois = depois[:-1]
    if depois:
        out.append(dict(ini=round(depois[0][0] - .08, 2), fim=round(fim, 2), ani='gigante', texto='|'.join('_' + baixo(l) + '_' for l in linhas([limpa(w[2]) for w in depois], 20)[:2]), papel='resto'))
    return out


def completar(R, W, motions, dur, estilo):
    """letreiros das batidas que o roteiro não escreveu. O que está no roteiro sempre vale mais."""
    feitos = [dict(x) for x in R.get('textos', [])]; novos = []; B = batidas(W)
    for i, b in enumerate(B):
        ini = b[0][0]; fim = min(b[-1][1] + .35, B[i + 1][0][0] - .14 if i + 1 < len(B) else dur)
        if any(x['ini'] - .2 <= b[-1][1] and x['fim'] > ini + .15 for x in feitos):
            continue
        m = next((m for m in motions if m.get('modo', 'cheia') == 'cheia' and m['ini'] - .3 <= ini < m['fim'] - .3), None)
        if m and m.get('_texto'):   # so-motion: o motion já é a própria frase
            continue
        novos += letreiro(b, fim, bool(m), R.get('destaques', []), gancho=i == 0, largura=32 if m and estilo == 'dividida' else 24)
    return sorted(feitos + novos, key=lambda x: x['ini'])


def sons(viagens, letras, props, selos, trocas_motion):
    """som em cada entrada, baixo e sem empilhar: a voz é sempre a principal"""
    c = [(t - .2, 'whoosh-rapido', .13, 3) for t in viagens]
    for L in letras:
        if '*' in L['texto']:
            ts = L.get('tempos') or [L['ini']]; ap = sum(len(l.split()) for l in L['texto'].split('|') if '*' not in l and L['texto'].index(l) < L['texto'].index('*'))
            c.append((ts[min(ap, len(ts) - 1)], 'impacto-suave', .16, 4))
    c += [(p['ini'], 'pop', .1, 1) for p in props] + [(s['ini'], 'tick', .16, 2) for s in selos] + [(m['ini'] + m['pin'], 'plop', .16, 5) for m in trocas_motion if m.get('pin')]
    out = []
    for t, s, v, p in sorted(c, key=lambda x: -x[3]):
        if t >= 0 and all(abs(t - o['t']) >= .22 for o in out):
            out.append(dict(t=round(t, 2), som=s, vol=v))
    return sorted(out, key=lambda x: x['t'])


def ler(projeto):
    d = json.load(open(pathlib.Path(projeto).expanduser() / 'assets/transcript.json', encoding='utf-8'))
    return [[float(w['start']), float(w['end']), str(w['text'])] for w in (d['words'] if isinstance(d, dict) else d)]


def planejar(W, estilo):
    """sequência do padrão: gancho com a pessoa, depois mostra o que é dito; volta para a pessoa a cada bloco; fecha com ela"""
    B = batidas(W); cid = cidades(); motions, cheia, selos, plano = [], [], [], []
    for i, b in enumerate(B):
        p = {nrm(w[2]) for w in b}; ini, fim = b[0][0], (B[i + 1][0][0] if i + 1 < len(B) else b[-1][1] + .6); l = lugar(b, cid); tipo = 'pessoa'; motivo = 'volta para a pessoa, com a palavra forte atrás'
        if i == 0:
            tipo, motivo = 'gancho', 'pessoa recortada bem perto; a câmera abre na palavra forte'
        elif l:
            tipo, motivo = 'mapa', 'falou de um lugar: mostra o mapa'
            motions.append(dict(ini=round(ini, 2), fim=round(fim, 2), template='m40', conteudo=dict(lugar=l[2], tPin=round(b[l[0]][0] - ini, 2))))
        elif p & NOTICIA:
            tipo, motivo = 'manchete', 'falou de notícia ou pesquisa: mostra a manchete'
            motions.append(dict(ini=round(ini, 2), fim=round(fim, 2), template='m10', conteudo=dict(frase=dizer(b), eyebrow='Notícia', destaque='', pilula='')))
        elif p & CTA:
            tipo, motivo = 'pedido', 'um gesto só: seguir, salvar ou comentar'
        elif i == len(B) - 1:
            tipo, motivo = 'fecho', 'termina na pessoa, com a palavra forte'
        elif plano and plano[-1]['tipo'] in ('pessoa', 'gancho'):
            tipo, motivo = 'mostrar', 'mostra o que está sendo dito: escolha o motion ou o objeto que ilustra ao pé da letra (escolher_motions.py)'
        o = next((ORDEM[nrm(w[2])] for w in b[:3] if nrm(w[2]) in ORDEM), None)
        if o:
            selos.append(dict(ini=round(ini, 2), fim=round(fim, 2), n=o, titulo='???'))
        plano.append(dict(ini=round(ini, 2), fim=round(fim, 2), fala=' '.join(w[2] for w in b), tipo=tipo, porque=motivo))
        if estilo == 'dividida' and tipo in ('gancho', 'pessoa', 'fecho'):
            cheia.append([round(ini if i else 0, 2), round(fim, 2)])
    return dict(_plano=plano, motions=motions, selos=selos, props=[], destaques=[], **({'cheia': cheia} if estilo == 'dividida' else {}))


def conferir(R, W, estilo, dur=None):
    dur = dur or W[-1][1] + .4; B = batidas(W); cid = cidades(); av = []; pd_ = carregar(); PD = {**pd_['limites'], **pd_['estilos'].get(estilo, {}).get('limites', {})}
    ms = [m for m in R.get('motions', []) if m.get('modo', 'cheia') == 'cheia']
    muda = sorted({0.0, dur} | {m['ini'] for m in ms} | {m['fim'] for m in ms} | {p['ini'] for p in R.get('props', [])} | {s['ini'] for s in R.get('selos', [])} | {x for c in R.get('cheia', []) for x in c}
                  | {x['ini'] for x in completar(R, W, ms, dur, estilo) if '*' in x['texto'] or x.get('papel') == 'resto'})
    for a, b in zip(muda, muda[1:]):
        if b - a > PD['sem_novidade_s'] + .05 and not any(m['ini'] <= a + .3 and m['fim'] >= b - .3 for m in ms):   # motion já se mexe sozinho
            av.append(f'{a:.1f}–{b:.1f} s: {b - a:.1f} s sem nada novo entrar (máximo {PD["sem_novidade_s"]} s). Ponha um objeto, um motion ou uma palavra forte.')
    for m in ms:
        if m['fim'] - m['ini'] > PD['cena_max_s']:
            av.append(f"{m['ini']:.1f} s: {m.get('template', 'o B-roll')} fica {m['fim'] - m['ini']:.1f} s na tela (máximo {PD['cena_max_s']} s).")
    for b in B:
        l = lugar(b, cid); t = b[0][0]
        if l and not any(m.get('template') == 'm40' and m['ini'] - .3 <= b[l[0]][0] < m['fim'] for m in R.get('motions', [])):
            av.append(f'{b[l[0]][0]:.1f} s: falou "{cid[l[2]][0]}" e não tem mapa (m40).')
        if {nrm(w[2]) for w in b} & NOTICIA and not any(m['ini'] - .3 <= t < m['fim'] for m in ms):
            av.append(f'{t:.1f} s: falou de notícia e não tem manchete.')
    for x in R.get('textos', []):
        f = re.findall(r'\*([^*]+)\*', x['texto'])
        if len(f) > 1:
            av.append(f"{x['ini']:.1f} s: mais de uma palavra gigante no mesmo letreiro.")
        if f and len(f[0]) > PD['gigante_letras']:
            av.append(f'{x["ini"]:.1f} s: "{f[0]}" é comprida demais para ser gigante (até {PD["gigante_letras"]} letras).')
    if estilo != 'so-motion' and ms and ms[0]['ini'] < .8:
        av.append('o gancho começa sem a pessoa: abra com ela.')
    return av


def main():
    a = sys.argv[1:]
    if len(a) >= 2 and a[0] == 'planejar':
        print(json.dumps(planejar(ler(a[1]), a[2] if len(a) > 2 else 'podcast'), ensure_ascii=False, indent=1))
    elif len(a) >= 3 and a[0] == 'conferir':
        av = conferir(json.load(open(a[2], encoding='utf-8')), ler(a[1]), a[3] if len(a) > 3 else 'podcast')
        print('\n'.join(av) or 'ok: dentro do padrão')
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
