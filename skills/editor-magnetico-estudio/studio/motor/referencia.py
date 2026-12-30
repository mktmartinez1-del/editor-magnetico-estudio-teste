#!/usr/bin/env python3
"""Entende o estilo de um vídeo de referência (o "DNA" da edição), para copiar o ESTILO, nunca o conteúdo.

  python3 referencia.py <video-ou-link> [--saida <pasta>]      grava <pasta>/estilo.json, folha.jpg e medidas.json
  python3 referencia.py comparar <referencia> <resultado>       nota de 0 a 100 de quão perto o resultado ficou do estilo

Mede sozinho (FFmpeg + Vision da Apple no Mac, sem nada de fora):
  ritmo        duração média de cada plano e cortes por segundo (detecção de cena)
  movimento    quanto a imagem se mexe entre quadros (parado, suave, intenso)
  cores        as 5 cores que mais aparecem + brilho e saturação médios
  legenda      se tem texto na tela, quantas palavras por vez, altura e tamanho (Vision lê o texto)
  rosto        se aparece pessoa, tamanho do rosto e onde ele fica (tela cheia, metade de baixo, não aparece)
  formato      o layout que mais combina: dividida, podcast (pessoa + inserts) ou só motion
O estilo.json sai no formato do "Estilo entendido" do painel (status.py <id> --estilo estilo.json).
O Claude olha a folha.jpg, completa o "motion" e o "resumo" com o que viu e decide a edição com os NOSSOS motions,
as cores da PESSOA (pedido.cores: marca salva, cores escolhidas ou paleta premium escolhida por ele) e legendas do Editor Magnético Pro.
Da referência copia só ritmo, cortes, enquadramento, jeito da legenda, tipo de motion, transições e energia: nunca as cores nem a fonte. Nada da referência (imagens, música, logos, textos) entra no vídeo.
Com o Copy Effect e o Claude Eyes instalados (MIT, o instalador baixa), roda os dois sozinho e guarda em <pasta>:
  copy-effect/  report.md, style_dna.json, contact_sheet.jpg, hook_sheet.jpg (primeiros 3 s) e shots/ (um quadro por plano)
  eyes.md       o vídeo "assistido": quadros com o tempo, fala e textos da tela (depois use o comando eyes para dar zoom num momento)
No comparar, a tabela do Copy Effect sai junto; brilho, contraste, saturação e tom são só informação (as cores são da pessoa).
Sem eles, ou com --rapido, vale só a medida própria.
"""
import json, os, pathlib, re, shutil, subprocess, sys, tempfile

AQUI = pathlib.Path(__file__).resolve().parent
H = pathlib.Path.home()


def ff(*a, **k):
    return subprocess.run(['ffmpeg', '-hide_banner', '-nostats', *map(str, a)], capture_output=True, text=True, **k)


def dur(v):
    return float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(v)]).decode() or 0)


def tamanho(v):
    o = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', str(v)]).decode().strip()
    w, h = o.split(',')[:2]; return int(w), int(h)


def baixar(link, pasta):
    yt = shutil.which('yt-dlp') or next((c for c in (H / '.local/bin/yt-dlp', pathlib.Path('/opt/homebrew/bin/yt-dlp')) if c.exists()), None)
    if not yt:
        sys.exit('sem yt-dlp: peça o arquivo do vídeo de referência')
    r = subprocess.run([str(yt), '--no-playlist', '--quiet', '--no-warnings', '--max-filesize', '300M', '-f', 'bv*[ext=mp4][height<=1920]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b',
                        '--merge-output-format', 'mp4', '-o', str(pasta / 'referencia.%(ext)s'), link], capture_output=True, text=True, timeout=300)
    fs = sorted(pasta.glob('referencia.*'))
    if r.returncode or not fs:
        sys.exit('não consegui baixar o link (privado ou pede login): peça o arquivo')
    return fs[0]


def cortes(v, limiar=.12):
    """trocas de plano: cortes secos e também entradas animadas de tela cheia (nota de cena > .12 numa cópia pequena)"""
    r = ff('-i', v, '-an', '-vf', "scale=270:-2,select='gte(scene,0)',metadata=print:key=lavfi.scene_score", '-f', 'null', '-')
    ts = re.findall(r'pts_time:([\d.]+)', r.stderr); sc = re.findall(r'scene_score=([\d.]+)', r.stderr)
    out = []
    for t, x in zip(ts, sc):
        if float(x) > limiar and (not out or float(t) - out[-1] > .4):
            out.append(float(t))
    return out


def movimento(v):
    """média da diferença entre quadros (0-255) em 4 quadros/s, imagem pequena"""
    r = ff('-i', v, '-vf', 'fps=4,scale=160:-2,format=gray,tblend=all_mode=difference,signalstats,metadata=print:key=lavfi.signalstats.YAVG', '-f', 'null', '-')
    vals = [float(x) for x in re.findall(r'YAVG=([\d.]+)', r.stderr)]
    return sum(vals) / len(vals) if vals else 0.0


def py_imagem():
    for c in [H / 'MOTION/ferramentas/rvm-env/bin/python', H / '.claude/skills/corte-viral/.venv/bin/python',
              H / '.claude/skills/corte-viral/.venv/Scripts/python.exe', H / 'lemo-opuscar/.venv/bin/python']:
        if c.exists():
            return str(c)
    return None


def folha_e_cores(v, d, pasta, n=12):
    """folha de contato (12 quadros) + cores dominantes (só para medir; nunca vão para o vídeo)"""
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='ref-', dir=pasta))
    ts = [d * (k + .5) / n for k in range(n)]
    for i, t in enumerate(ts):
        ff('-y', '-ss', f'{t:.2f}', '-i', v, '-frames:v', '1', '-vf', 'scale=270:-2', tmp / f'{i:02d}.jpg')
    py = py_imagem(); cores = []; luz = sat = None
    if py:
        cod = r'''
import sys,json,glob
from PIL import Image,ImageDraw
fs=sorted(glob.glob(sys.argv[1]+'/*.jpg'));ims=[Image.open(f).convert('RGB') for f in fs]
w,h=ims[0].size;cols=6;rows=(len(ims)+cols-1)//cols
out=Image.new('RGB',(w*cols,h*rows),'black');[out.paste(im,((i%cols)*w,(i//cols)*h)) for i,im in enumerate(ims)];out.save(sys.argv[2],quality=86)
big=Image.new('RGB',(w,h*len(ims)));[big.paste(im,(0,i*h)) for i,im in enumerate(ims)]
q=big.resize((120,120*len(ims)//4)).quantize(colors=6,method=Image.Quantize.MEDIANCUT)
pal=q.getpalette();cnt=sorted(q.getcolors(),reverse=True)
cores=['#%02X%02X%02X'%tuple(pal[i*3:i*3+3]) for n,i in cnt[:5]]
hsv=big.resize((80,80*len(ims)//4)).convert('HSV');px=list(hsv.getdata())
print(json.dumps({'cores':cores,'luz':sum(p[2] for p in px)/len(px)/255,'sat':sum(p[1] for p in px)/len(px)/255}))
'''
        r = subprocess.run([py, '-I', '-c', cod, str(tmp), str(pasta / 'folha.jpg')], capture_output=True, text=True)
        try:
            j = json.loads(r.stdout.strip().splitlines()[-1]); cores, luz, sat = j['cores'], j['luz'], j['sat']
        except (ValueError, IndexError):
            pass
    return ts, cores, luz, sat


def vision(v, modo, ts):
    if sys.platform != 'darwin' or not shutil.which('swift'):
        return []
    r = subprocess.run(['swift', str(AQUI / 'visao_apple.swift'), str(v), modo, *[f'{t:.2f}' for t in ts]], capture_output=True, text=True, timeout=900)
    try:
        return json.loads(r.stdout[r.stdout.index('{'):])['quadros']
    except (ValueError, KeyError):
        return []


def medir(v, pasta):
    d = dur(v); w, h = tamanho(v)
    cs = cortes(v); planos = (len(cs) + 1)
    mov = movimento(v)
    ts, cores, luz, sat = folha_e_cores(v, d, pasta)
    rostos = vision(v, 'rosto', ts); textos = vision(v, 'texto', ts)
    com_rosto = [q['rosto'] for q in rostos if q.get('rosto')]
    rosto_h = sum(f['h'] for f in com_rosto) / len(com_rosto) if com_rosto else 0
    rosto_y = sum(f['y'] + f['h'] / 2 for f in com_rosto) / len(com_rosto) if com_rosto else None
    # só texto grande (título/legenda); letra miúda de interface de celular não conta
    linhas = [t for q in textos for t in (q.get('textos') or []) if t.get('h', 0) >= .018]
    pal_tela = [len(str(t.get('txt') or t.get('texto', '')).split()) for t in linhas]
    leg_y = sum(t['y'] + t.get('h', 0) / 2 for t in linhas) / len(linhas) if linhas else None
    leg_h = sum(t.get('h', 0) for t in linhas) / len(linhas) if linhas else None
    return dict(duracao=round(d, 2), largura=w, altura=h, vertical=h > w, planos=planos, plano_medio=round(d / planos, 2), cortes_por_s=round(planos / max(d, .1), 2),
                movimento=round(mov, 2), cores=cores, luz=round(luz, 2) if luz is not None else None, sat=round(sat, 2) if sat is not None else None,
                rosto_em=round(len(com_rosto) / max(1, len(rostos)), 2) if rostos else None, rosto_tam=round(rosto_h, 3), rosto_y=round(rosto_y, 2) if rosto_y is not None else None,
                texto_em=round(sum(1 for q in textos if any(t.get('h', 0) >= .018 for t in (q.get('textos') or []))) / max(1, len(textos)), 2) if textos else None,
                palavras_por_vez=round(sum(pal_tela) / len(pal_tela), 1) if pal_tela else 0, legenda_y=round(leg_y, 2) if leg_y is not None else None,
                legenda_tam=round(leg_h, 3) if leg_h is not None else None, cortes_em=[round(x, 2) for x in cs[:80]])


def traduzir(m):
    """medidas → cartão "Estilo entendido" em português simples + o estilo do Editor Magnético Pro mais perto"""
    pm = m['plano_medio']
    ritmo = 'muito rápido' if pm < 1.2 else 'rápido' if pm < 2.2 else 'médio' if pm < 4 else 'calmo'
    mov = 'intenso' if m['movimento'] > 14 else 'suave' if m['movimento'] > 5 else 'quase parado'
    cortes = f"um corte a cada {pm:.1f} s ({m['planos']} planos em {m['duracao']:.0f} s), movimento {mov}"
    if m['palavras_por_vez'] == 0 or not m.get('texto_em'):
        leg = 'sem legenda na tela'
    else:
        pos = 'no meio' if (m['legenda_y'] or .5) < .62 and (m['legenda_y'] or .5) > .38 else 'embaixo' if (m['legenda_y'] or .5) >= .62 else 'em cima'
        tam = 'grande' if (m['legenda_tam'] or 0) > .045 else 'média' if (m['legenda_tam'] or 0) > .025 else 'pequena'
        leg = f"{'1 a 2 palavras' if m['palavras_por_vez'] < 2.6 else 'frases curtas' if m['palavras_por_vez'] < 6 else 'frases longas'} por vez, {tam}, {pos}"
    re_ = m.get('rosto_em')
    if re_ is None:
        enq, estilo = 'não deu para medir o rosto', 'dividida'
    elif re_ < .25:
        enq, estilo = 'a pessoa quase não aparece', 'so-motion'
    elif (m.get('rosto_y') or .5) > .6:
        enq, estilo = 'pessoa na metade de baixo, imagem em cima', 'dividida'
    else:
        enq = 'pessoa em tela cheia' + (', rosto bem perto' if m['rosto_tam'] > .2 else ', plano médio' if m['rosto_tam'] > .1 else ', plano aberto')
        estilo = 'podcast'
    tom = ('escuro' if (m['luz'] or .5) < .35 else 'claro' if (m['luz'] or .5) > .65 else 'equilibrado') + (', cores vivas' if (m['sat'] or 0) > .45 else ', cores suaves' if (m['sat'] or 0) < .2 else '')
    nomes = {'dividida': 'Tela dividida', 'podcast': 'Podcast com motion', 'so-motion': 'Só motion'}
    # as cores da referência ficam só em medidas.json: o vídeo usa as cores da pessoa (marca, escolha dela ou paleta escolhida pelo Claude)
    return dict(resumo=f"Vídeo {ritmo}, {tom}. O jeito mais perto no Editor Magnético Pro: {nomes[estilo]}.", ritmo=f"{ritmo} ({m['cortes_por_s']} cortes/s)", cortes=cortes,
                legenda=leg, enquadramento=enq, motion='', estilo=estilo)


def nota(a, b):
    """0-100: quão perto o resultado ficou do estilo da referência (ritmo, movimento, luz, legenda, enquadramento)"""
    def perto(x, y, escala):
        if x is None or y is None:
            return .5
        return max(0.0, 1 - abs(x - y) / escala)
    pesos = [(perto(a['plano_medio'], b['plano_medio'], max(1.0, a['plano_medio'])), 30), (perto(a['movimento'], b['movimento'], 12), 15),
             (perto(a['luz'], b['luz'], .4), 15), (perto(a['palavras_por_vez'], b['palavras_por_vez'], 4), 15),
             (perto(a.get('rosto_em'), b.get('rosto_em'), .6), 15), (perto(a.get('legenda_y'), b.get('legenda_y'), .4), 10)]
    return round(100 * sum(p * w for p, w in pesos) / sum(w for _, w in pesos))


def copy_effect():
    """pasta scripts/ do Copy Effect instalado, ou None"""
    p = H / '.claude/skills/copy-effect/scripts'
    return p if (p / 'analyze.py').exists() and (p / 'compare.py').exists() else None


def eyes_bin():
    v = H / 'Constancy-Videos/.programa/eyes-venv'
    return next((str(c) for c in (v / 'bin/eyes', v / 'Scripts/eyes.exe') if c.exists()), None) or shutil.which('eyes')


def extra(cmd, nome, limite=600):
    """roda uma ferramenta de apoio; se falhar, avisa e o modo referência continua com a medida própria"""
    try:
        r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=limite)
    except (OSError, subprocess.TimeoutExpired) as e:
        print(f'aviso: {nome} não rodou ({type(e).__name__})', file=sys.stderr); return None
    if r.returncode:
        print(f'aviso: {nome} não rodou: {(r.stderr or r.stdout).strip()[-200:]}', file=sys.stderr); return None
    return r.stdout


COR = ('luma_mean', 'luma_std', 'saturation_mean', 'warmth')   # nunca viram alvo: as cores são da pessoa


def dna(v, pasta):
    """mede a referência com o Copy Effect; devolve o caminho do style_dna.json ou None"""
    ce, d = copy_effect(), pasta / 'copy-effect'
    if not ce or extra([py_imagem() or sys.executable, ce / 'analyze.py', v, '--out', d, '--no-transcribe'], 'Copy Effect') is None:
        return None
    return d / 'style_dna.json' if (d / 'style_dna.json').exists() else None


def comparar_dna(dna_json, video, pasta):
    """tabela do Copy Effect (referência x resultado), separando o que é estilo do que é cor"""
    if extra([py_imagem() or sys.executable, copy_effect() / 'compare.py', dna_json, video, '--out', pasta], 'Copy Effect (comparar)') is None:
        return None
    j = json.loads((pasta / 'compare.json').read_text(encoding='utf-8'))
    ref, meu = j['reference'], j['edit']
    return dict(estilo={k: [ref[k], meu.get(k)] for k in ref if k not in COR}, cor_so_informacao={k: [ref[k], meu.get(k)] for k in COR if k in ref},
                folha=str(pasta / 'compare.jpg'))


def assistir(v, pasta):
    """indexa o vídeo no Claude Eyes (tudo local) e guarda o resumo em eyes.md"""
    e = eyes_bin()
    if not e:
        return None
    # auto = legenda do arquivo ou whisper local; nunca o elevenlabs, que enviaria o áudio
    o = extra([e, 'index', v, '--transcriber', 'auto'], 'Claude Eyes', 900)
    if o is None:
        return None
    (pasta / 'eyes.md').write_text(o, encoding='utf-8')
    return pasta / 'eyes.md'


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    if a[0] == 'comparar':
        if len(a) < 3:
            sys.exit(__doc__)
        ce = None
        with tempfile.TemporaryDirectory() as t:
            t = pathlib.Path(t)
            ma = medir(a[1], t); mb = medir(a[2], t)
            if copy_effect() and '--rapido' not in a:
                # guarda a comparação ao lado do resultado
                res = pathlib.Path(a[2]).expanduser().resolve(); d = dna(a[1], t)
                ce = comparar_dna(d, res, res.with_name(res.stem + '_comparar')) if d else None
        n = nota(ma, mb)
        dif = []
        if abs(ma['plano_medio'] - mb['plano_medio']) > max(.6, ma['plano_medio'] * .35):
            dif.append(f"ritmo: referência corta a cada {ma['plano_medio']} s, o resultado a cada {mb['plano_medio']} s")
        if ma['palavras_por_vez'] and abs(ma['palavras_por_vez'] - mb['palavras_por_vez']) > 1.5:
            dif.append(f"legenda: referência {ma['palavras_por_vez']} palavras por vez, resultado {mb['palavras_por_vez']}")
        if ma['luz'] is not None and mb['luz'] is not None and abs(ma['luz'] - mb['luz']) > .2:
            dif.append(f"luz: referência {ma['luz']}, resultado {mb['luz']}")
        print(json.dumps({'nota': n, 'diferencas': dif, **({'copy_effect': ce} if ce else {})}, ensure_ascii=False, indent=1))
        return
    pasta = pathlib.Path(a[a.index('--saida') + 1] if '--saida' in a else '.').expanduser().resolve(); pasta.mkdir(parents=True, exist_ok=True)
    v = a[0]
    if re.match(r'^https?://', v):
        v = baixar(v, pasta)
    m = medir(v, pasta)
    json.dump(m, open(pasta / 'medidas.json', 'w'), ensure_ascii=False, indent=1)
    e = traduzir(m)
    if (pasta / 'folha.jpg').exists():
        e['quadros'] = str(pasta / 'folha.jpg')
    if '--rapido' not in a:
        d = dna(v, pasta)
        if d:
            e['copy_effect'] = str(d.parent / 'report.md')
        olho = assistir(v, pasta)
        if olho:
            e['eyes'] = str(olho)
    # receitas do banco interno (studio/estilos) mais perto desta referência
    try:
        sys.path.insert(0, str(AQUI.parent / 'estilos')); import banco
        e['receitas'] = banco.parecidos(m)
    except (ImportError, OSError) as x:
        print(f'aviso: banco de estilos indisponível ({x})', file=sys.stderr)
    json.dump(e, open(pasta / 'estilo.json', 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(e, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
