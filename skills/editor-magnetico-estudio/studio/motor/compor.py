"""Editor Magnético Studio · compositor.
Encaixa motions do banco no vídeo da pessoa, nos segundos certos.

uso: python3 compor.py blocos.json
blocos.json = {
  "video": "pessoa.mp4",            # vídeo vertical já editado (com a voz)
  "saida": "final.mp4",
  "rosto_y": "auto",                # rosto no dividido: "auto" acha altura, tamanho e lado do rosto em cada bloco (Mac)
                                    # e aproxima planos abertos; ou um número (0 = topo, 1 = base).
                                    # Um bloco pode ter o próprio "rosto_y" e "zoom" (1 = sem aproximar).
  "blocos": [
    {"inicio": 3.2, "motion": "m01_metade.mp4", "modo": "dividido"},      # motion em cima, pessoa embaixo
    {"inicio": 9.0, "motion": "m04_cheia.mp4",  "modo": "cheia"},         # só o motion, depois volta para a pessoa
    {"inicio": 15.5,"motion": "m07.mov",        "modo": "transparente"}, # por cima da pessoa (com alfa)
    {"inicio": 18.0,"motion": "m10.mov", "modo": "transparente", "posicao": "topo"}, # menor, acima da cabeça
    {"inicio": 20.0,"template": "m15", "modo": "dividido",                 # ou: o compositor preenche e renderiza
     "conteudo": {"frase": "Edita esse vídeo pra mim", "dur": 4.5}}
  ],
  "tema": "escuro-laranja"          # tema dos blocos com "template" (um tema por vídeo)
}
Blocos com "efeito" (efeitos.json: zoom-digital, apagao, holofote, parede-palavras, clones, tela-verde, vertigo…) mudam o próprio vídeo da pessoa
(recorte automático pelo recorte.py: RVM, Apple Vision ou HyperFrames) e são aplicados antes dos motions. Ex.: {"inicio": 9.1, "dur": 1.4, "efeito": "holofote"}
Blocos com "template" são renderizados em <pasta do json>/motions/ (só renderiza de novo se o conteúdo mudar).
O áudio é sempre o do vídeo da pessoa. Cada bloco dura o tempo do próprio motion (corte o motion antes se quiser mais curto).
"""
import json, subprocess, sys, pathlib, hashlib
from concurrent.futures import ThreadPoolExecutor
from preencher import preencher
AQUI = pathlib.Path(__file__).resolve().parent
MARCA_CFG = None
ROSTO_ALVO, ZOOM_MAX = .14, 2.0  # no dividido, rosto com ~14% da altura do quadro (≈27% da metade); aproxima até 2x
TEMAS_CLAROS = {"claro-laranja", "areia-dourado"}

def dur(f):
    return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f]).decode())

def arquivos(v, base):
    """Imagens com caminho relativo à pasta do projeto viram file:// (o template roda de outra pasta)."""
    if isinstance(v, dict): return {k: arquivos(x, base) for k, x in v.items()}
    if isinstance(v, list): return [arquivos(x, base) for x in v]
    if isinstance(v, str) and v.lower().endswith(('.jpg', '.jpeg', '.png', '.webp', '.gif')) and '://' not in v and (base / v).exists():
        return (base / v).resolve().as_uri()
    return v

def fala_do_bloco(base, b):
    """palavras ditas a partir da entrada do bloco (s relativos), da transcrição do projeto: o título 3D entra junto com a fala"""
    if 'fala' in b.get('conteudo', {}) or 'inicio' not in b:
        return None
    for d in [base, *base.parents][:4]:
        f = d / 'assets' / 'transcript.json'
        if f.is_file():
            ws = json.load(open(f, encoding='utf-8')); ws = ws['words'] if isinstance(ws, dict) else ws
            t0 = float(b['inicio'])
            return [[w['text'], round(float(w['start']) - t0, 2)] for w in ws if t0 - .05 <= float(w['start']) <= t0 + 8]
    return None

def renderizar(base, b, tema, i):
    """Preenche e renderiza um bloco com "template"; devolve o caminho do motion."""
    fl = fala_do_bloco(base, b)
    if fl:
        b = dict(b, conteudo=dict(b.get('conteudo', {}), fala=fl))
    modo = b.get('modo', 'cheia'); fmt = {'dividido': 'dividido', 'transparente': 'transparente'}.get(modo, 'cheia')
    chave = json.dumps([b['template'], b.get('conteudo', {}), b.get('tema', tema), fmt, b.get('marca', MARCA_CFG)], sort_keys=True, ensure_ascii=False)
    from preencher import achar
    h = hashlib.sha1((chave + achar(b['template']).read_text() + (AQUI / 'motor3d.js').read_text() + (AQUI / 'motor3d.css').read_text()).encode()).hexdigest()[:10]
    pasta = base / 'motions'; pasta.mkdir(exist_ok=True)
    out = pasta / f"{i:02d}_{b['template']}_{fmt}_{h}{'.mov' if fmt == 'transparente' else '.mp4'}"
    if not out.exists():
        html = pasta / f"{i:02d}_{b['template']}.html"; preencher(b['template'], arquivos(b.get('conteudo', {}), base), html, b.get('marca', MARCA_CFG))
        q = f"tema={b.get('tema', tema)}&formato={fmt}"
        subprocess.run(['node', str(AQUI / 'render3d.js'), str(html), str(out) + '.tmp' + out.suffix, '30', q], check=True)
        pathlib.Path(str(out) + '.tmp' + out.suffix).rename(out)
    print(f'  bloco {i}: {b["template"]} ({fmt})', out.name); return str(out)

def rostos(video, blocos, padrao=.45):
    """Rosto (mediana de 5 amostras) em cada bloco dividido: (cy, altura, cx) como fração do quadro 1080x1920.
    Sem Vision: (padrao, None, .5)."""
    pedidos = {i: [b['_t0'] + (b['_t1'] - b['_t0']) * k / 4 for k in range(5)] for i, b in enumerate(blocos) if b.get('modo') == 'dividido' and b.get('rosto_y', 'auto') == 'auto'}
    if not pedidos: return {}
    ts = [t for v in pedidos.values() for t in v]
    try:
        r = json.loads(subprocess.run(['swift', str(AQUI / 'rosto_apple.swift'), video, *map(str, ts)], capture_output=True, text=True, timeout=300).stdout)
    except Exception:
        print('  aviso: não achei o rosto automaticamente; usando rosto_y', padrao); return {i: (padrao, None, .5) for i in pedidos}
    w, h = r['w'] or 1080, r['h'] or 1920; s = max(1080 / w, 1920 / h); ox = (w * s - 1080) / 2; oy = (h * s - 1920) / 2
    achados = {round(x[0], 3): x[1:] for x in r['rostos'] if x[1] is not None}
    med = lambda v: sorted(v)[len(v) // 2]
    out = {}
    for i, v in pedidos.items():
        f = [achados[round(t, 3)] for t in v if round(t, 3) in achados]
        if not f:
            out[i] = (padrao, None, .5); print(f'  bloco {i}: não achei o rosto; padrão {padrao}'); continue
        cy = med([(a[0] * h * s - oy) / 1920 for a in f]); fh = med([a[1] * h * s / 1920 for a in f])
        cx = med([(a[2] * w * s - ox) / 1080 for a in f]) if len(f[0]) > 2 else .5
        out[i] = (cy, fh, cx); print(f'  bloco {i}: rosto em {cy:.2f} da altura, {fh:.2f} de tamanho')
    return out

def py_imagem():
    """Python com cv2, numpy e PIL: o rvm-env (produção) ou o ambiente dos cortes automáticos, que todo aluno recebe."""
    H = pathlib.Path.home()
    for c in [H / 'MOTION/ferramentas/rvm-env/bin/python', H / '.claude/skills/corte-viral/.venv/bin/python',
              H / '.claude/skills/corte-viral/.venv/Scripts/python.exe']:
        if c.exists(): return c
    raise SystemExit('Falta o ambiente de imagem (cortes automáticos): rode o instalador de novo.')

def main(cfg_path):
    cfg = json.load(open(cfg_path)); base = pathlib.Path(cfg_path).resolve().parent
    global MARCA_CFG; MARCA_CFG = cfg.get('marca')  # id do perfil de marca (~/Constancy-Videos/marcas/<id>); sem: a marca ativa
    # 1) efeitos na pessoa (efeitos.json): aplicados no próprio vídeo antes dos motions
    if any(b.get('efeito') for b in cfg['blocos']):
        fxv = (base / cfg['video']).resolve().with_suffix('.fx.mp4')
        subprocess.run([str(py_imagem()), str(AQUI / 'efeitos.py'), str(pathlib.Path(cfg_path).resolve()), str(fxv)], check=True)
        cfg['video'] = str(fxv); cfg['blocos'] = [b for b in cfg['blocos'] if not b.get('efeito')]
        if not cfg['blocos']:
            out = str((base / cfg.get('saida', 'final.mp4')).resolve()); subprocess.run(['cp', str(fxv), out], check=True); print('ok', out); return
    tema = cfg.get('tema', 'escuro-laranja')
    tpl = [(i, b) for i, b in enumerate(cfg['blocos']) if 'template' in b]
    with ThreadPoolExecutor(3) as ex:
        for (i, b), m in zip(tpl, ex.map(lambda a: renderizar(base, a[1], tema, a[0]), tpl)): b['motion'] = m
    P = lambda f: str((base / f).resolve()) if not str(f).startswith('/') else f
    video = P(cfg['video']); saida = P(cfg.get('saida', 'final.mp4'))
    ry0 = cfg.get('rosto_y', 'auto'); ry0 = .45 if ry0 == 'auto' else float(ry0); F = .16  # F = fade de entrada/saída (cheia e transparente)
    for b in cfg['blocos']:
        b['_t0'] = float(b['inicio']); b['_t1'] = b['_t0'] + dur(P(b['motion']))
        if b.get('rosto_y', cfg.get('rosto_y', 'auto')) != 'auto': b['rosto_y'] = float(b.get('rosto_y', ry0))
    auto = rostos(video, cfg['blocos'], ry0)
    # enquadramento automático: segue o rosto a cada 0,5 s (enquadrar.py). Vídeo horizontal em tela cheia também segue o rosto.
    base_f, tr = 'scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920', []
    if cfg.get('enquadrar', 'auto') != 'nao':
        import enquadrar as EQ
        try:
            vw, vh = EQ.tamanho(video); horiz = vw / vh > 1080 / 1920 + .02
            if horiz or any(b.get('modo') == 'dividido' for b in cfg['blocos']):
                tr0 = EQ.trilha(video, .5)
                if tr0 and horiz:
                    base_f, tr = EQ.base_vertical(tr0, vw, vh); print('  enquadramento: vídeo horizontal, seguindo o rosto')
                elif tr0:
                    tr = EQ.para_quadro(tr0, vw, vh)
        except Exception as e:
            print('  aviso: enquadramento automático falhou, fica o fixo:', e)
    inp = ['-i', video]; fc = ['[0:v]%s,setsar=1,format=yuv420p,split=%d[b0]%s' % (base_f,
        len(cfg['blocos']) + 1, ''.join(f'[p{i}]' for i in range(len(cfg['blocos']))))]
    cur = 'b0'
    for i, b in enumerate(cfg['blocos']):
        m = P(b['motion']); d = dur(m); t0 = float(b['inicio']); t1 = t0 + d; modo = b.get('modo', 'cheia')
        inp += ['-i', m]; n = i + 1
        fade = f"fade=t=in:st=0:d={F}:alpha=1,fade=t=out:st={d-F:.3f}:d={F}:alpha=1"
        if modo == 'dividido':
            # pessoa na metade de baixo: rosto um pouco acima do meio; se o rosto estiver pequeno (plano aberto), aproxima
            cy, fh, cx = auto.get(i, (b.get('rosto_y', ry0), None, .5))
            z = min(ZOOM_MAX, max(1.0, ROSTO_ALVO / fh)) if fh else 1.0
            z = float(b.get('zoom', z)); cw, ch = 1080 / z, 960 / z
            x0 = min(1080 - cw, max(0, cx * 1080 - cw / 2)); y0 = min(1920 - ch, max(0, cy * 1920 - .45 * ch))
            if z > 1.01: print(f'  bloco {i}: aproximando {z:.2f}x (plano aberto)')
            # corte seco na entrada e na saída: o próprio motion já entra e sai animado (fade aqui duplicaria a pessoa)
            fc.append(f"[{n}:v]scale=1080:960:force_original_aspect_ratio=increase,crop=1080:960,setsar=1,format=yuv420p,setpts=PTS-STARTPTS+{t0}/TB[m{i}]")
            tb = [x for x in tr if t0 - 1 <= x[0] <= t1 + 1] if b.get('rosto_y', 'auto') == 'auto' and 'zoom' not in b else []
            if len(tb) >= 2:
                crop, z = EQ.crop_expr(tb, 1080, 1920, 1080, 960)
                fc.append(f"[p{i}]{crop},scale=1080:960:flags=lanczos,setsar=1[pc{i}]"); print(f'  bloco {i}: segue o rosto ({z:.2f}x)')
            else:
                fc.append(f"[p{i}]crop={cw:.0f}:{ch:.0f}:{x0:.0f}:{y0:.0f},scale=1080:960:flags=lanczos,setsar=1[pc{i}]")
            fc.append(f"[m{i}]pad=1080:1920:0:0:black[mp{i}];[mp{i}][pc{i}]overlay=0:960:shortest=1[c{i}]")
            src = f'c{i}'
        else:
            fc.append(f"[p{i}]nullsink")
            fmt = 'yuva420p'
            if modo == 'transparente' and b.get('posicao') == 'topo':
                # encolhe e sobe o motion para ficar acima da cabeça (zona 250–800), sem cobrir o rosto
                e = float(b.get('escala', .62)); hh = int(1920 * e) // 2 * 2; ww = int(1080 * e) // 2 * 2
                yy = int(b.get('centro_y', 520) - hh / 2)
                fc.append(f"[{n}:v]scale={ww}:{hh},setsar=1,format={fmt},{fade},pad=1080:1920+{max(0,-yy)}:(ow-iw)/2:{max(0,yy)}:black@0,crop=1080:1920:0:{max(0,-yy)},setpts=PTS-STARTPTS+{t0}/TB[tx{i}]")
                # véu: degradê da cor do tema no alto da tela, para o texto ler bem sobre qualquer fundo ("veu": false desliga)
                if b.get('veu', True):
                    claro = b.get('tema', cfg.get('tema', 'escuro-laranja')) in TEMAS_CLAROS; vh = int(min(1920, b.get('centro_y', 520) * 1.75)) // 2 * 2
                    lum = 240 if claro else 16; amax = 215 if claro else 190
                    fc.append(f"color=c=black:s=1080x{vh}:d={d:.3f}:r=30,format=yuva420p,geq=lum={lum}:cb=128:cr=128:a='{amax}*pow(1-Y/H\\,1.6)',{fade},pad=1080:1920:0:0:black@0,setpts=PTS-STARTPTS+{t0}/TB[vu{i}];[vu{i}][tx{i}]overlay=0:0:format=auto[c{i}]")
                else:
                    fc.append(f"[tx{i}]null[c{i}]")
            else:
                fc.append(f"[{n}:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,format={fmt},{fade},setpts=PTS-STARTPTS+{t0}/TB[c{i}]")
            src = f'c{i}'
        fc.append(f"[{cur}][{src}]overlay=0:0:enable='between(t,{t0},{t1})':eof_action=pass[o{i}]")
        cur = f'o{i}'
    fc.append(f"[{cur}]format=yuv420p[vout]")
    cmd = ['ffmpeg', '-loglevel', 'error', '-y', *inp, '-filter_complex', ';'.join(fc), '-map', '[vout]', '-map', '0:a?',
           '-c:v', 'libx264', '-crf', '17', '-preset', 'medium', '-c:a', 'copy', '-movflags', '+faststart', saida]
    subprocess.run(cmd, check=True); print('ok', saida)

if __name__ == '__main__':
    main(sys.argv[1])
