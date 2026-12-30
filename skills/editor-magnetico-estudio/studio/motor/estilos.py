#!/usr/bin/env python3
"""Os 4 estilos do painel, num comando só (uso interno do Claude; a pessoa só escolhe o estilo).

  python3 estilos.py <projeto> <dinamica|dividida|podcast|so-motion> <roteiro.json> [--marca <id>] [--saida <mp4>] [--paralelo 3]

  dinamica   o padrão em ritmo rápido: pessoa em tela cheia com corte de zoom a cada batida, letreiros, motions e B-roll curtos
  dividida   pessoa embaixo, motion em cima (r02): um motion por frase, respiros com o rosto em tela cheia
  podcast    pessoa em tela cheia com legenda (r01 'cheio'): motions entram em tela cheia ou em cartão no ritmo da fala,
             com zoom suave na pessoa a cada frase e letreiros por cima
  so-motion  a pessoa não aparece (r01 com inserts cobrindo tudo): a voz dela por cima de motions em sequência

roteiro.json (o Claude escreve depois de escolher_motions.py, ilustrando ao pé da letra o que é dito):
{
  "motions": [{"ini": 1.7, "fim": 5.1, "template": "m03", "conteudo": {...campos do template...},
               "modo": "cheia|card", "tema": "claro-laranja"},           modo vale no podcast e na dinamica (padrão: cheia)
              {"ini": 5.2, "fim": 7.0, "arquivo": "assets/broll/cafe_1.mp4"}],   B-roll: vídeo do projeto no lugar do template
  "textos":  [{"ini": 0.1, "fim": 1.6, "texto": "deixa eu te *ajudar*", "y": 330, "tam": 80, "ani": "mascara"}],
  "cheia":   [[8.0, 10.0]],              (dividida) respiros com o rosto em tela cheia
  "destaques": ["passos", "mil"],         palavras em destaque na legenda
  "tema": "claro-laranja",
  "zoom": "padrao|dinamico|suave|seco|nenhum",             (podcast) nenhum = câmera parada, para referência calma
  "legY": 300,                             (podcast, so-motion) altura da legenda em px (tela de 1920); padrão 1250 / 1590
  "receita": "009-...",                    usa os ajustes da receita do banco (o que estiver neste roteiro vale mais)
  "textoAni": "composto|desfoque|mascara…", animação dos textos sem "ani" (22 no textanim.js)
  "legAni": "desfoque",                    (podcast, so-motion) legenda entra e sai em desfoque
  "corte": "impulso",                      cada troca de plano entra ampliada e assenta (no lugar do círculo e do zoom deslizante)
  "clarao": "auto|nenhum|[2.4, 9.1]",      luz quente nas trocas fortes; auto = até 1 a cada 5 s, no máximo 3 no vídeo
  "padrao": false,                         desliga o padrão do Editor Magnético (estilos/000-padrao.json), que sem isso vale por baixo de tudo:
                                           "recorte" (pessoa recortada), "cenario": "palco|real", "corte": "travessia", "legenda": "letreiro|palavra", "sons": "auto"
  "props":   [{"ini":…, "fim":…, "icone": "star", "x": 860, "y": 1180, "tam": 230, "rot": 8, "camada": "frente|atras", "de": "esq|dir|baixo|cima"}],   objetos em camadas
                                           (ou "img": arquivo com fundo transparente, ou "cartao": {"titulo": "React", "icone": "play"})
  "selos":   [{"ini":…, "fim":…, "n": 1, "titulo": "copy"}],   número da etapa no topo
  "forte": "serifa"                        letra da palavra forte no composto; só quando a pessoa deixou a letra com o Claude
}
Letreiro composto: {"ini":…, "fim":…, "ani":"composto", "texto":"a linha fina|*FORTE*|outra linha", "tam":170}. Sem "y", ele fica acima da cabeça ou abaixo do queixo. Cada palavra
entra no segundo em que é dita, e a legenda some enquanto ele está na tela ("legenda": true no texto mantém).
Precisa antes: preparar.py + montar.py (assets/transcript.json, assets/video/fala.mp4). Faz sozinho: render de cada motion
(em <projeto>/motions/estilo-*), fala.webm, rosto (dividida), cliques em audio/cues.json, mixar.py e o render em pedaços.
Só motion: no so-motion, cada trecho sem motion no roteiro vira um texto animado (m08) com a frase dita.
"""
import hashlib, json, os, pathlib, re, shutil, subprocess, sys, unicodedata
from concurrent.futures import ThreadPoolExecutor

AQUI = pathlib.Path(__file__).resolve().parent
ST = AQUI.parent; SK = ST.parent; T = ST / 'templates'
sys.path.insert(0, str(AQUI))
import marca as MP
from preencher import preencher
import padrao as PDR

a = sys.argv[1:]
if len(a) < 3 or a[1] not in ('dinamica', 'dividida', 'podcast', 'so-motion'):
    sys.exit(__doc__)
P = pathlib.Path(a[0]).expanduser().resolve(); NOME = a[1]; ESTILO = 'podcast' if NOME == 'dinamica' else NOME; R = json.load(open(a[2], encoding='utf-8'))
PROPRIO = dict(R)   # o que a receita e o roteiro pedem (o padrão entra por baixo)
if R.get('receita'):
    sys.path.insert(0, str(ST / 'estilos'))
    import banco
    rc = next((r for r in banco.todas() if r['id'] == R['receita']), None) or sys.exit(f"receita não encontrada: {R['receita']}")
    R = PROPRIO = {**rc['como_fazer'].get('roteiro', {}), **R}
if R.get('padrao') is not False:
    pd_ = PDR.carregar(); R = {**pd_['roteiro'], **pd_['estilos'].get(NOME, {}), **R}
    if 'legenda' not in PROPRIO and ('legAni' in PROPRIO or 'legY' in PROPRIO):   # receita que cuida da própria legenda
        R['legenda'] = 'palavra'
for p in R.get('props', []):   # cartão com texto nunca sai cortado na borda, nem com o zoom da câmera (até 1,14x)
    if p.get('cartao'):
        meio = float(p.get('tam', 230)) / 2 + 84; p['x'] = max(meio, min(1080 - meio, p.get('x', 860)))
opt = lambda k, d=None: a[a.index(k) + 1] if k in a else d
MARCA = opt('--marca') or MP.ativa() or 'exemplo'
SAIDA = pathlib.Path(opt('--saida', str(P / 'studio/out' / f'{NOME}.mp4'))).expanduser()
PAR = int(opt('--paralelo', 3))
TEMA = R.get('tema', 'claro-laranja')
M = MP.carregar(MARCA) or {}
W = [[float(w['start']), float(w['end']), str(w['text'])] for w in (lambda d: d['words'] if isinstance(d, dict) else d)(json.load(open(P / 'assets/transcript.json', encoding='utf-8')))]
DUR = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(P / 'assets/video/fala.mp4')]).decode())
OUT = P / 'motions'; OUT.mkdir(exist_ok=True)
TRAV = R.get('corte') == 'travessia'; LETREIRO = R.get('legenda') == 'letreiro'
ANTES = .24 if TRAV and ESTILO != 'dividida' else 0   # na travessia, o motion já começa a andar enquanto a câmera entra nele


def sh(*c, **k):
    return subprocess.run([str(x) for x in c], check=True, **k)


def webm(src, dst, filtro=None):
    """VP9 com keyframe a cada 10 quadros (o HyperFrames busca quadro a quadro)"""
    if not dst.exists():
        sh('nice', '-n', '10', 'ffmpeg', '-v', 'error', '-y', '-i', src, *(['-vf', filtro] if filtro else []), '-c:v', 'libvpx-vp9', '-crf', '24', '-b:v', '0',
           '-g', '10', '-row-mt', '1', '-deadline', 'good', '-cpu-used', '4', '-an', str(dst) + '.tmp.webm')
        pathlib.Path(str(dst) + '.tmp.webm').rename(dst)
    return dst


def fala(t0, t1):
    return [[w[2], round(w[0] - t0, 2)] for w in W if t0 - .05 <= w[0] <= t1 + 2]


def render_motion(m, fmt):
    """renderiza um motion do roteiro (fmt = cheia | metade) e devolve o webm"""
    if m.get('arquivo'):   # B-roll
        src = pathlib.Path(m['arquivo']).expanduser(); src = src if src.is_absolute() else P / src
        alt = 'crop=1080:1920' if fmt == 'cheia' else 'crop=1080:1080'
        h = hashlib.sha1(f'{src}{src.stat().st_mtime}{fmt}'.encode()).hexdigest()[:10]
        return webm(src, OUT / f'broll-{src.stem}-{fmt}-{h}.webm', f'scale=1080:1920:force_original_aspect_ratio=increase,{alt},fps=30,setsar=1')
    # o motion anda no tempo natural dele (dur do template) e é cortado no fim do trecho: encurtar o dur quebra a animação
    from preencher import achar
    pad = re.search(r'const PADRAO=\{[^}]*?dur:([\d.]+)', achar(m['template']).read_text(encoding='utf-8'))
    t0 = m['ini'] - (ANTES if m.get('modo', 'cheia') == 'cheia' else 0)
    d = round(max(m['fim'] - t0 + .45, float(pad.group(1)) if pad else 0), 2)
    c = dict(m.get('conteudo', {}), dur=d); c.setdefault('fala', fala(t0, m['fim']))
    if 'tPin' in c:
        c['tPin'] = round(c['tPin'] + m['ini'] - t0, 2)
    tema = m.get('tema', TEMA)
    chave = json.dumps([m['template'], c, tema, fmt, MARCA], sort_keys=True, ensure_ascii=False)
    h = hashlib.sha1((chave + achar(m['template']).read_text(encoding='utf-8') + (AQUI / 'motor3d.js').read_text()).encode()).hexdigest()[:10]  # muda o template = renderiza de novo
    mp4 = OUT / f"estilo-{m['template']}-{fmt}-{h}.mp4"
    if not mp4.exists():
        html = OUT / f"estilo-{m['template']}-{h}.html"
        preencher(m['template'], c, html, MARCA)
        sh('nice', '-n', '10', 'node', AQUI / 'render3d.js', html, str(mp4) + '.tmp.mp4', '30', f'tema={tema}&formato={fmt}', stdout=subprocess.DEVNULL)
        pathlib.Path(str(mp4) + '.tmp.mp4').rename(mp4)
    return webm(mp4, mp4.with_suffix('.webm'))


def frases():
    """frases da fala (pausa > .45 s ou pontuação), para preencher o so-motion"""
    out, cur = [], []
    for i, w in enumerate(W):
        cur.append(w); prox = W[i + 1] if i + 1 < len(W) else None
        if prox is None or prox[0] - w[1] > .45 or w[2][-1:] in '.!?':
            out.append(cur); cur = []
    return out


motions = sorted(R.get('motions', []), key=lambda m: m['ini'])
if ESTILO == 'so-motion':
    # cobre o vídeo inteiro: cada buraco entre motions vira um texto animado com a frase dita naquele trecho
    cheio, t = [], 0.0
    marcos = [(m['ini'], m['fim']) for m in motions] + [(DUR, DUR)]
    for ini, fim in marcos:
        if ini - t > .35:
            txt = ' '.join(w[2] for w in W if t - .05 <= w[0] < ini).strip() or ' '
            pal = txt.split(); meio = max(1, len(pal) // 2)
            cheio.append(dict(_texto=True, ini=round(t, 2), fim=round(ini, 2), template='m08', conteudo=dict(linha1=' '.join(pal[:meio]), linha2=' '.join(pal[meio:]) or ' ',
                                                                                                 destaque=max(pal, key=len).strip('.,!?') if pal else '')))
        t = max(t, fim)
    motions = sorted(motions + cheio, key=lambda m: m['ini'])
    # cada motion vai até o começo do próximo (sem buraco)
    for i, m in enumerate(motions):
        m['fim'] = motions[i + 1]['ini'] if i + 1 < len(motions) else DUR

NUM = dict(zip('um dois três quatro cinco seis sete oito nove dez'.split(), map(str, range(1, 11)))); NUM['uma'] = '1'; NUM['duas'] = '2'


def nrm(s):
    s = unicodedata.normalize('NFD', NUM.get(str(s).lower().strip('.,!?:;'), str(s)).lower())
    return re.sub(r'[^a-z0-9]', '', ''.join(c for c in s if unicodedata.category(c) != 'Mn'))


def tempos(x):
    """segundo em que cada palavra do letreiro é dita (0,06 s antes); a que não está na fala entra logo depois da anterior"""
    P2 = [w for w in W if x['ini'] - .35 <= w[0] < x['fim']]; k, ant, out = 0, x['ini'] - .1, []
    for p in x['texto'].replace('*', '').replace('|', ' ').split():
        j = next((i for i in range(k, len(P2)) if nrm(P2[i][2]) == nrm(p)), None)
        ant = max(ant + .1, P2[j][0] - .06) if j is not None else ant + .1
        k = j + 1 if j is not None else k; out.append(round(max(ant, x['ini']), 2))
    return out


def espacar(ts, minimo):
    out = []
    for t in sorted(ts):
        if not out or t - out[-1] >= minimo:
            out.append(round(t, 2))
    return out


COR = M['cores']['ac'] if M else '#CEFA20'
for _ in range(12):   # destaque escuro (vinho, marinho) some em cima do vídeo: clareia só o texto, até dar leitura
    if MP.luz(COR) >= .36:
        break
    COR = MP.mistura(COR, '#FFFFFF', .08)


def altura_livre(x, tam):
    """y e tamanho do letreiro composto sem cobrir o rosto: acima da cabeça, se couber; senão, abaixo do queixo (fora da faixa de botões do Reels)"""
    if ESTILO == 'dividida':   # na tela cheia do dividido o rosto é reenquadrado no terço de cima: o letreiro fica no peito
        return 1060, tam
    ls = x['texto'].split('|'); alt = sum(tam * ((1.2 if (x.get('forte') or R.get('forte')) == 'serifa' else .94) if '*' in l else .43) for l in ls)
    rf = P / 'assets/video/fala.rosto.json'
    try:
        if not rf.exists():
            sh('nice', '-n', '10', 'python3', AQUI / 'enquadrar.py', P / 'assets/video/fala.mp4', rf, stdout=subprocess.DEVNULL)
        tr = json.load(open(rf))['trilha']; tr = [r for r in tr if x['ini'] - .5 <= r[0] <= x['fim'] + .5] or tr
        topo = min(r[2] - r[3] * 1.05 for r in tr) * 1920; queixo = max(r[2] + r[3] * .62 for r in tr) * 1920
    except (OSError, ValueError, KeyError, IndexError, subprocess.CalledProcessError):
        return 300, tam
    sobra = lambda y0, y1: (y1 - y0) / alt
    cima, baixo = sobra(250, topo - 20), sobra(queixo + 20, 1500)      # quanto cabe em cada lado (1 = no tamanho pedido)
    if cima >= min(1, baixo):
        k = max(.55, min(1, cima)); return round(max(250, min(topo - alt * k - 40, 420))), round(tam * k)
    k = max(.55, min(1, baixo)); return round(queixo + 20), round(tam * k)


# ---- padrão do Editor Magnético: pessoa recortada, letreiro automático e palavra gigante atrás
RECORTE = bool(R.get('recorte')) and ESTILO != 'so-motion'; PESSOA = P / 'assets/video/fala.pessoa.webm'
if RECORTE and not PESSOA.exists():
    alfa = P / 'assets/video/fala.alfa.mp4'
    try:
        if not alfa.exists():
            sh('nice', '-n', '10', sys.executable, AQUI / 'recorte.py', P / 'assets/video/fala.mp4', alfa)
        tmp = str(PESSOA) + '.tmp.webm'
        sh('nice', '-n', '10', 'ffmpeg', '-v', 'error', '-y', '-i', P / 'assets/video/fala.mp4', '-i', alfa, '-filter_complex', '[1:v]format=gray[a];[0:v][a]alphamerge,format=yuva420p[v]', '-map', '[v]', '-an',
           '-c:v', 'libvpx-vp9', '-crf', '22', '-b:v', '0', '-g', '10', '-auto-alt-ref', '0', '-row-mt', '1', '-deadline', 'good', '-cpu-used', '4', tmp)
        pathlib.Path(tmp).rename(PESSOA)
    except (subprocess.CalledProcessError, OSError) as e:
        print('aviso: o recorte da pessoa falhou; sigo com o fundo original.', e); RECORTE = False
PALCO = RECORTE and R.get('cenario') != 'real'; DY = 60 if PALCO and ESTILO == 'podcast' else 0
KM = MP.completar(dict(M))['cores'] if M else dict(bg='#090B0A', ink='#E7E9EC', ac='#CEFA20', onac='#090B0A', card='#151917')
if MP.luz(KM['bg']) < .5:
    KM = dict(KM, ac=COR)
CENAS_PADRAO = dict(cores={k: KM[k] for k in ('bg', 'ink', 'ac', 'onac', 'card')}, cenario=R.get('cenario', 'palco'), dy=DY)
if ESTILO == 'dividida':   # onde a pessoa NÃO está em tela cheia, o letreiro é só apoio, entre o motion e ela
    ch = sorted(R.get('cheia', [])); com_motion = [dict(ini=a_, fim=b_) for a_, b_ in zip([0.0] + [c[1] for c in ch], [c[0] for c in ch] + [DUR + 1]) if b_ - a_ > .1]
else:
    com_motion = motions
if LETREIRO:
    R['textos'] = PDR.completar(R, W, com_motion, DUR, ESTILO)


def cabeca(ini, fim):
    """(topo da cabeça, queixo) em px na tela, no trecho"""
    rf = P / 'assets/video/fala.rosto.json'
    try:
        if not rf.exists():
            sh('nice', '-n', '10', 'python3', AQUI / 'enquadrar.py', P / 'assets/video/fala.mp4', rf, stdout=subprocess.DEVNULL)
        tr = json.load(open(rf))['trilha']; tr = [r for r in tr if ini - .5 <= r[0] <= fim + .5] or tr
        cy = lambda r: .59 if ESTILO == 'dividida' else r[2]
        return min(cy(r) - r[3] * .87 for r in tr) * 1920 + DY, max(cy(r) + r[3] * .5 for r in tr) * 1920 + DY
    except (OSError, ValueError, KeyError, IndexError, subprocess.CalledProcessError):
        return 640, 1320


def por_gigante(x):
    """posição do letreiro do padrão: gigante atrás da cabeça, resto da frase no peito, apoio no alto"""
    ls = x['texto'].split('|'); g = next((l.strip('* ') for l in ls if '*' in l), None); L = dict(camada='frente', apoio=60, tam=60)
    sobre = any(m.get('modo', 'cheia') == 'cheia' and m['ini'] - .3 <= x['ini'] < m['fim'] - .2 for m in com_motion) or ESTILO == 'so-motion'
    topo, queixo = cabeca(x['ini'], x['fim']); selo = any(s['ini'] - .3 <= x['ini'] < s['fim'] for s in R.get('selos', []))
    if sobre and ESTILO == 'dividida':
        return dict(L, y=962 if len(ls) > 1 else 990, apoio=54, alinha='centro')
    if sobre:
        return dict(L, y=1560 if selo else 236, sombra=True)
    if x.get('papel') == 'resto':
        return dict(L, camada='peito', y=round(min(queixo + 40, 1400)), apoio=74, **({} if PALCO else {'sombra': True}))
    if not g:
        return dict(L, y=round(max(236, min(topo - 66 * len(ls) - 90, 420))), apoio=64, **({} if PALCO else {'sombra': True}))
    na = len(ls) - 1; piso = 356 if selo else 225
    tam = max(120, min(340, 920 / (.54 * max(3, len(g))), (topo - piso - na * 66) / .72))
    return dict(L, tam=round(tam), y=round(max(piso, topo + .2 * tam - .92 * tam - na * 66)), camada='atras' if RECORTE else 'frente', **({} if PALCO else {'sombra': True}))


letras, fora = [], []
for x in R.get('textos', []):
    if x.get('ani') == 'gigante' or (LETREIRO and not x.get('ani') and not R.get('textoAni') and '|' in x['texto']):
        L = dict(ini=x['ini'], fim=x['fim'], texto=x['texto'], ani='gigante', tempos=x.get('tempos') or tempos(dict(x, texto=x['texto'].replace('_', ''))))
        letras.append({**L, **por_gigante(x), **{k: x[k] for k in ('y', 'tam', 'apoio', 'alinha', 'camada', 'sombra') if k in x}}); fora.append((x['ini'] - .1, x['fim'] + .1)); continue
    ani = x.get('ani') or R.get('textoAni')
    L = dict(ini=x['ini'], fim=x['fim'], texto=x['texto'], camada='frente', y=x.get('y', 330), tam=x.get('tam', 170 if ani == 'composto' else 78))
    if ani:
        L['ani'] = ani
    if ani in ('composto', 'desfoque'):
        L['tempos'] = x.get('tempos') or tempos(x)
        L.update({k: v for k, v in (('forte', x.get('forte') or R.get('forte')), ('alinha', x.get('alinha'))) if v})
    if ani == 'composto' and not x.get('legenda'):
        fora.append((x['ini'] - .1, x['fim'] + .1))
    if ani == 'composto' and 'y' not in x:
        L['y'], L['tam'] = altura_livre(x, L['tam']) if ESTILO != 'so-motion' else (300, L['tam'])
    letras.append(L)
LEG, g, n = [], 0, 0   # legenda em grupos de até 3 palavras; pausa ou letreiro no meio começa outro grupo
for i, w in enumerate(W):
    if any(a <= w[0] < b for a, b in fora):
        n = 9; continue
    if n >= 3 or (LEG and w[0] - LEG[-1][1] > .7):
        g += 1; n = 0
    LEG.append([*w, g]); n += 1
if LETREIRO:
    LEG = []   # no padrão, o letreiro é a própria fala
IMPULSO = R.get('corte') == 'impulso'
trocas = [m['ini'] for m in motions if m.get('modo', 'cheia') == 'cheia']           # entra um motion em tela cheia
voltas = [m['fim'] for m in motions if m.get('modo', 'cheia') == 'cheia' and m['fim'] < DUR - .3 and ESTILO == 'podcast']   # volta para a pessoa
if ESTILO == 'dividida':
    trocas = [a_ for a_, _ in R.get('cheia', [])]; voltas = [b_ for _, b_ in R.get('cheia', []) if b_ < DUR - .3]
cl_ = R.get('clarao', 'nenhum')
if cl_ == 'auto' and not trocas + voltas:   # sem motion em tela cheia: o clarão marca a virada entre blocos da fala
    trocas_luz = [fr[0][0] for fr in frases() if fr[0][0] > 2]
else:
    trocas_luz = trocas + voltas
CLAROES = [dict(t=t, lado='esq' if i % 2 else 'dir') for i, t in enumerate(espacar(cl_, 1.5) if isinstance(cl_, list) else (espacar([t for t in trocas_luz if t > .8], 5)[:3] if cl_ == 'auto' else []))]

fmt = 'metade' if ESTILO == 'dividida' else 'cheia'
print(f'{ESTILO}: renderizando {len(motions)} motions ({fmt})…', flush=True)
with ThreadPoolExecutor(PAR) as ex:
    clipes = list(ex.map(lambda m: render_motion(m, fmt), motions))


def bordas(clipe, t, y, h=150):
    """quanto texto/desenho nítido o motion tem numa faixa da tela (0 = vazia)"""
    r = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{max(0, t):.2f}', '-i', str(clipe), '-frames:v', '1', '-vf', f'scale=1080:1920,crop=900:{h}:60:{y},scale=300:-2,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
    return sum(abs(r[i] - r[i - 2]) > 45 for i in range(2, len(r)) if i % 300 > 1)


# o letreiro de apoio nunca cai em cima do título do motion: se o alto está ocupado, vai para baixo
if LETREIRO and ESTILO != 'dividida':
    pedidos = {(x['ini'], x['texto']) for x in R.get('textos', []) if 'y' in x}
    for m, c in zip(motions, clipes):
        ls = [L for L in letras if L.get('ani') == 'gigante' and L['y'] == 236 and m['ini'] - .3 <= L['ini'] < m['fim'] - .2 and (L['ini'], L['texto']) not in pedidos]
        if m.get('modo', 'cheia') == 'cheia' and ls:
            q = [(m['fim'] - m['ini']) * k for k in (.5, .9)]; alto, baixo = (max(bordas(c, t, y) for t in q) for y in (226, 1550))
            print(f"  {m.get('template', 'broll')}: ocupação no alto {alto}, embaixo {baixo}")
            if alto > 60 and baixo < alto:
                for L in ls:
                    L['y'] = 1560
falaw = webm(P / 'assets/video/fala.mp4', P / 'assets/video/fala.webm')
rel = lambda p: os.path.relpath(p, P)
base = 'file://' + str(P) + '/'
cores = MP.cores_r02(M) if M else None

if ESTILO == 'dividida':
    rf = P / 'assets/video/fala.rosto.json'
    if not rf.exists():
        sh('nice', '-n', '10', 'python3', AQUI / 'enquadrar.py', P / 'assets/video/fala.mp4', rf, stdout=subprocess.DEVNULL)
    cenas = [dict(ini=m['ini'], tipo='motion', arquivo=rel(c), h1=m.get('h1', ''), h2=m.get('h2', '')) for m, c in zip(motions, clipes)]
    C = dict(dur=round(DUR, 3), video=base + rel(falaw), base=base, palavras=LEG, cenas=cenas, cheia=R.get('cheia', []), letras=letras, claroes=CLAROES,
             destaques=R.get('destaques', []), fonte='uma', legenda='seca')
    try:
        C['rosto'] = json.load(open(rf))['trilha']
    except (OSError, ValueError, KeyError):
        pass
    if cores:
        C['cores'] = cores
    if RECORTE:
        C.update(recorte=CENAS_PADRAO, pessoa=base + rel(PESSOA), props=R.get('props', []), selos=R.get('selos', []))
    if IMPULSO:
        C.update(troca='impulso', impulsos=[dict(t=t) for t in espacar([0] + trocas + voltas, .8)])
    tpl_nome = 'r02-tela-dividida.html'; marca_js = '<script src="../motor/textanim.js"></script>'
else:
    ins = [dict(ini=m['ini'], fim=m['fim'], src=base + rel(c), modo=('cheia' if ESTILO == 'so-motion' else m.get('modo', 'cheia')), de=ANTES if m.get('modo', 'cheia') == 'cheia' else 0, **({'troca': R['corte']} if IMPULSO or TRAV else {})) for m, c in zip(motions, clipes)]
    # zoom suave na pessoa a cada frase (só podcast)
    cam = [[0, 1.0, 0, 0]]; imp = [0.0] + voltas
    if ESTILO == 'podcast' and R.get('zoom') in ('padrao', 'dinamico'):
        # câmera do padrão: gancho bem perto, recua na palavra forte e depois respira devagar a cada batida
        g0 = next((L for L in letras if '*' in L['texto'] and L['ini'] < 2.5), None)
        tg = g0['tempos'][len(g0['texto'].split('*')[0].replace('|', ' ').split())] if g0 else .6
        cam = [[0, 1.26, 0, 40], [round(max(.1, tg - .16), 2), 1.22, 0, 36], [round(tg + .34, 2), 1.0, 0, 0]]; z = 1.0
        for b in PDR.batidas(W)[1:]:
            if R['zoom'] == 'dinamico':   # corte de zoom seco no começo da batida e um empurrão lento até a próxima
                t = b[0][0]; z = 1.13 if z == 1.0 else 1.0
                if t > cam[-1][0] + .3:
                    cam += [[round(t - .03, 2), cam[-1][1] + (.03 if len(cam) > 3 else 0), 0, cam[-1][3]], [round(t, 2), z, 0, -30 if z > 1 else 0]]
                continue
            z = 1.06 if z == 1.0 else 1.0; t = b[-1][1]
            if t > cam[-1][0] + .4:
                cam.append([round(t, 2), z, 0, 0])
    elif ESTILO == 'podcast' and R.get('zoom') != 'nenhum':
        # zoom: "suave" (padrão, 0,3 s) ou "seco" (corte de zoom instantâneo, para referências de corte rápido)
        seco = R.get('zoom') == 'seco'; z = 1.0
        for fr in frases():
            z = (1.16 if z == 1.0 else 1.0) if seco else (1.1 if z == 1.0 else 1.0)
            t = fr[0][0]
            if seco or IMPULSO:
                imp.append(round(t - .01, 2))
                cam += [[round(max(cam[-1][0] + .05, t - .04), 2), cam[-1][1], 0, cam[-1][3]], [round(max(cam[-1][0] + .06, t - .01), 2), z, 0, -40 if z > 1 else 0]]
            else:
                cam += [[round(max(cam[-1][0] + .1, t - .12), 2), cam[-1][1], 0, cam[-1][3]], [round(t + .18, 2), z, 0, -30 if z > 1 else 0]]
    C = dict(formato='cheio', dur=round(DUR, 3), video=base + rel(falaw), palavras=LEG, legY=R.get('legY') or (1590 if ESTILO == 'so-motion' else 1250),  # só motion: legenda abaixo do motion, sem cobrir o centro
              letras=letras, ins=ins, camera=cam, tema='marca-estudio', legAni=R.get('legAni', ''), claroes=CLAROES,
             impulsos=[dict(t=t) for t in espacar(imp, 1.2)] if IMPULSO and ESTILO == 'podcast' else [])
    if R.get('padrao') is not False and (RECORTE or LETREIRO):
        C.update(recorte=CENAS_PADRAO, pessoa=(base + rel(PESSOA)) if RECORTE else '', props=R.get('props', []), selos=R.get('selos', []))
    tpl_nome = 'r01-formatos-reels.html'; marca_js = '<script src="../motor/temas3d.js"></script>'

tpl = (T / tpl_nome).read_text(encoding='utf-8')
if M and tpl_nome.startswith('r01'):   # legenda e letreiros na cor e na letra da marca
    ac = COR; tpl = tpl.replace('#CEFA20', ac).replace('206,250,32', ','.join(str(int(ac[i:i + 2], 16)) for i in (1, 3, 5)))
    if MP.arquivo(M, 'fonte'):
        tpl = tpl.replace('url(../../assets/fonts/Inter.ttf)', f"url('{pathlib.Path(MP.arquivo(M, 'fonte')).resolve().as_uri()}')")
if M:
    tpl = tpl.replace('<script src="../motor/textanim.js"></script>', f'<script>window.TXA_COR={json.dumps(COR)};</script>\n<script src="../motor/textanim.js"></script>', 1)
if ESTILO == 'dividida' and M:
    marca_js = '<script>window.TXA_COR='
cont = f'<script>window.CONTEUDO={json.dumps(C, ensure_ascii=False)};</script>\n'
pag = tpl.replace(marca_js, cont + marca_js, 1)
assert pag != tpl, 'não achei onde pôr o CONTEUDO no template'
pagina = T / f'_{P.name}-{NOME}.html'; pagina.write_text(pag, encoding='utf-8')
(P / 'studio').mkdir(exist_ok=True)
json.dump(dict(nome=P.name, estilo=NOME, template=tpl_nome[:-5], marca=MARCA, conteudo=C), open(P / 'studio/edicao.json', 'w'), ensure_ascii=False, indent=1)
# som: clique seco em cada troca de motion (a voz sempre na frente)
mp_ = [dict(ini=m['ini'], pin=m.get('conteudo', {}).get('tPin')) for m in motions]
cues = PDR.sons(espacar(trocas + voltas, .3), letras, R.get('props', []), R.get('selos', []), mp_) if R.get('sons') == 'auto' else [{'t': m['ini'], 'som': 'clique', 'vol': .16} for m in motions[1:]] + [{'t': x, 'som': 'clique', 'vol': .14} for x, _ in R.get('cheia', [])]
(P / 'audio').mkdir(exist_ok=True); json.dump(sorted(cues, key=lambda c: c['t']), open(P / 'audio/cues.json', 'w'))
voz = P / 'assets/audio/voz.wav'
if not voz.exists():   # projeto sem montar.py: a voz sai do próprio vídeo da fala
    voz.parent.mkdir(parents=True, exist_ok=True)
    sh('ffmpeg', '-v', 'error', '-y', '-i', P / 'assets/video/fala.mp4', '-vn', '-ar', '48000', voz)
sh('nice', '-n', '10', 'python3', SK / 'motor/mixar.py', P, '--musica', 'nenhuma', stdout=subprocess.DEVNULL)
SAIDA.parent.mkdir(parents=True, exist_ok=True)
# render em pedaços de 4 s; a pasta de pedaços é por estilo para não misturar
env = dict(os.environ, PEDACOS=str(P / 'studio/out' / f'pedacos-{ESTILO}'))
sh('nice', '-n', '10', 'python3', AQUI / 'render_partes.py', P, pagina, '--saida', SAIDA, '--paralelo', str(PAR), env=env)
print('ok', SAIDA)
