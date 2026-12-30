#!/usr/bin/env python3
"""Motion pela frase: lê a fala do projeto, divide em frases e escolhe um motion para cada frase que tem gatilho.

Uso:  python3 escolher_motions.py <projeto> [--cta PALAVRA] [--intervalo 1.2] [--todos]   (--todos: banco inteiro, não só os motions_padrao)
Lê assets/transcript.json (linha do tempo final, depois dos cortes) ou, se não existir, assets/transcricoes/principal.json.
Regras: grupos de studio/mapa-de-frases.json em ordem de prioridade; casa sem acento e no começo da palavra;
o motion entra 0,2 s antes da palavra-gatilho; dentro do grupo prefere o motion menos usado e nunca repete o anterior
(grupo de um motion só, como o CTA, não repete em menos de 8 s);
frase sem gatilho = só legenda e rosto. Opções de grupo no mapa: recebe_cta, min_numeros, pede_nome (ver _sobre).
Grava studio/plano-motions.json no projeto e imprime o plano."""
import json, os, re, sys, unicodedata

AQUI = os.path.dirname(os.path.abspath(__file__))
MAPA = os.path.join(AQUI, '..', 'mapa-de-frases.json')
INDICE = os.path.join(AQUI, '..', 'indice.json')
ANTES = 0.2


def sem_acento(s):
    return unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()


def palavras(proj):
    for rel in ('assets/transcript.json', 'assets/transcricoes/principal.json'):
        p = os.path.join(proj, rel)
        if os.path.isfile(p):
            d = json.load(open(p, encoding='utf-8'))
            ws = d['words'] if isinstance(d, dict) else d
            return [(float(w['start']), float(w['end']), str(w['text'])) for w in ws if str(w.get('text', '')).strip()], rel
    sys.exit('não achei a transcrição (assets/transcript.json ou assets/transcricoes/principal.json). Rode o preparar.py/montar.py antes.')


def frases(ws, pausa=.45, maximo=5.5):
    """divide nas pontuações finais e nas pausas; frase longa demais quebra na vírgula ou na pausa maior"""
    out, cur = [], []
    for i, w in enumerate(ws):
        cur.append(w)
        prox = ws[i + 1] if i + 1 < len(ws) else None
        fim = re.search(r'[.!?…]$', w[2]) or prox is None or prox[0] - w[1] > pausa
        longa = cur[-1][1] - cur[0][0] > maximo and (re.search(r'[,;:]$', w[2]) or (prox and prox[0] - w[1] > .2))
        if fim or longa:
            out.append(cur); cur = []
    if cur:
        out.append(cur)
    return out


def casa(gatilho, toks, texto):
    """gatilho com espaço = expressão; senão começo de qualquer palavra. devolve índice da palavra-gatilho"""
    g = sem_acento(gatilho)
    if g == '#numero':
        for i, t in enumerate(toks):
            if re.search(r'\d', t):
                return i
        return None
    if g == '%':
        for i, t in enumerate(toks):
            if '%' in t:
                return i
        return None
    if g.endswith('.'):
        g = g[:-1]
        for i, t in enumerate(toks):
            if re.sub(r'[^a-z0-9]+', '', t) == g:
                return i
        return None
    if ' ' in g:
        m = re.search(r'(?<![a-z0-9])' + re.escape(g), texto)
        return texto[:m.start()].count(' ') if m else None
    for i, t in enumerate(toks):
        t = re.sub(r'[^a-z0-9]+', '', t)
        if (t in (g, g + 's')) if len(g) <= 3 else t.startswith(g):
            return i
    return None


def tem_nome(fr, i, alcance=4):
    """há um nome próprio (palavra com maiúscula, não no começo da frase) logo depois da palavra-gatilho?"""
    for j in range(i + 1, min(len(fr), i + 1 + alcance)):
        w = re.sub(r'[^\wÀ-ÿ]+', '', fr[j][2])
        if w[:1].isupper():
            return True
    return False


def sugestao(m, fr, i):
    """campos que a fala já dá para o motion (o Claude confere e completa)"""
    ws = [w[2] for w in fr]
    if m == 'm35':
        for j, w in enumerate(ws):
            if re.match(r'coment[ae]', sem_acento(w)) and j + 1 < len(ws):
                return {'palavra': re.sub(r'[^\wÀ-ÿ]+', '', ws[j + 1]).upper()}
    if m in ('m36', 'm38'):
        nums = [re.sub(r'[^\d.,%]', '', w) for w in ws if re.search(r'\d', w)]
        return {'numeros': nums} if nums else {}
    if m == 'm39':
        nome = [re.sub(r'[^\wÀ-ÿ]+', '', w) for w in ws[i + 1:i + 5] if w[:1].isupper()]
        return {'nome': ' '.join(nome)} if nome else {}
    if m == 'm37':
        return {'comando': ' '.join(ws[i:])[:60]}
    return {}


def main():
    a = sys.argv[1:]
    if not a or a[0].startswith('-'):
        sys.exit(__doc__)
    proj = os.path.abspath(os.path.expanduser(a[0]))
    cta = a[a.index('--cta') + 1] if '--cta' in a else ''
    intervalo = float(a[a.index('--intervalo') + 1]) if '--intervalo' in a else 1.2
    mapa = json.load(open(MAPA, encoding='utf-8')); grupos = mapa['grupos']; limite = mapa.get('max_por_video', 2)
    padrao = set(mapa.get('motions_padrao') or [])
    if padrao and '--todos' not in a:  # só os motions mais fortes entram sozinhos; --todos usa o banco inteiro
        for g in grupos:
            g['motions'] = [m for m in g['motions'] if m in padrao] or g['motions']
    if cta:
        alvo = next((g for g in grupos if g.get('recebe_cta')), grupos[0])
        alvo['gatilhos'] = [cta] + alvo['gatilhos']
    nomes = {}
    try:
        idx = json.load(open(INDICE, encoding='utf-8'))['motions']
        nomes = {m['id']: m['nome'] for m in (idx.values() if isinstance(idx, dict) else idx)}
    except (OSError, ValueError, KeyError):
        pass
    nomes['texto'] = 'Animação de texto'
    ws, fonte = palavras(proj)
    uso, plano, anterior, ultimo_t = {}, [], None, -99
    for fr in frases(ws):
        toks = [sem_acento(w[2]) for w in fr]
        texto = ' '.join(toks)
        frase = ' '.join(w[2] for w in fr)
        item = {'ini': round(fr[0][0], 2), 'fim': round(fr[-1][1], 2), 'frase': frase, 'motion': None}
        for g in grupos:
            hit = None
            for gat in g['gatilhos']:
                i = casa(gat, toks, texto)
                if i is not None and gat in g.get('so_maiuscula', []) and not re.sub(r'[^\w]+', '', fr[i][2]).isupper():
                    i = None  # 'ia' minúsculo é o verbo ir ("ela ia gravar"); a sigla vem escrita IA
                if i is not None and (hit is None or i < hit[0]):
                    hit = (i, gat)
            if hit is None:
                continue
            if g.get('min_numeros') and sum(1 for t in toks if re.search(r'\d', t)) < g['min_numeros']:
                continue  # poucos números: o contador simples (grupos seguintes) ilustra melhor
            if g.get('pede_nome') and not tem_nome(fr, hit[0]):
                continue
            livres = [m for m in g['motions'] if m == 'texto' or uso.get(m, 0) < limite]
            if not livres:
                item['obs'] = f'motions do grupo {g["nome"]} já usados {limite}x: fica só legenda'
                break
            opcoes = [m for m in livres if m != anterior] or livres
            m = min(opcoes, key=lambda x: (uso.get(x, 0), g['motions'].index(x)))
            entra = round(max(0, fr[hit[0]][0] - ANTES), 2)
            if m == anterior and entra - ultimo_t < 8:
                item['obs'] = f'mesmo motion da frase anterior ({m}): continua o anterior, sem repetir'
                break
            if entra - ultimo_t < intervalo:
                item['obs'] = f'gatilho "{hit[1]}" ({g["nome"]}) muito perto do motion anterior: fica só legenda'
                break
            item.update(motion=m, nome=nomes.get(m, m), grupo=g['nome'], gatilho=hit[1], palavra=fr[hit[0]][2], entra=entra)
            # tempo de cada palavra dita, em relação à entrada do motion: o título 3D entra junto com a fala (CONTEUDO.fala)
            item['fala'] = [[w[2], round(w[0] - entra, 2)] for w in ws if entra <= w[0] <= entra + 7]
            sug = sugestao(m, fr, hit[0])
            if sug:
                item['sugestao'] = sug
            uso[m] = uso.get(m, 0) + 1; anterior = m; ultimo_t = entra
            break
        plano.append(item)
    os.makedirs(os.path.join(proj, 'studio'), exist_ok=True)
    out = os.path.join(proj, 'studio', 'plano-motions.json')
    json.dump({'fonte': fonte, 'cta': cta, 'frases': plano}, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    com = sum(1 for p in plano if p['motion'])
    print(f'Plano de motions ({com} de {len(plano)} frases com motion) · {fonte}')
    for p in plano:
        if p['motion']:
            print(f"{p['entra']:6.2f}s  {p['motion']:<5} {p['nome'][:34]:<34} ← \"{p['palavra']}\" ({p['grupo']})  | {p['frase'][:70]}" + (f"  {p['sugestao']}" if p.get('sugestao') else ''))
        else:
            print(f"{p['ini']:6.2f}s  {'—':<5} {'só legenda e rosto':<34}   | {p['frase'][:70]}" + (f"  [{p['obs']}]" if p.get('obs') else ''))
    print('salvo em', out)


if __name__ == '__main__':
    main()
