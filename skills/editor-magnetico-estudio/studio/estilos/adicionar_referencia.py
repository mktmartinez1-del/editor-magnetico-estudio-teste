#!/usr/bin/env python3
"""Transforma um vídeo de referência em receita do banco de estilos (uso interno do Claude).

  1) python3 adicionar_referencia.py medir <link|arquivo> --nome "nome do estilo" [--origem Pinterest] [--tags 3D,podcast]
     baixa para o cache, mede (referencia.py + Copy Effect e Claude Eyes, se instalados) e escreve rascunho.json
  2) o Claude olha a folha.jpg e os quadros do cache e troca cada "???" do rascunho pelo que VIU (sem nome de pessoa, marca,
     texto, link ou cor da referência). O que não deu para saber vira "não medido".
     o_que_importa.comentario = o que a pessoa falou da referência (fica só nesta máquina, fora da receita); peso_extra = os
     aspectos, em palavras neutras; pesos = medidas que valem mais (ex.: {"plano_medio": 2}).
     motor.falta usa as chaves de capacidades.json (capacidade nova: acrescente lá antes).
  3) python3 adicionar_referencia.py salvar <rascunho.json> [--pacote]
     confere e grava a receita (.json + .md). Sem --pacote vai para ~/Constancy-Videos/estilos (só desta máquina);
     com --pacote vai para studio/estilos/receitas (segue com o Editor Magnético Pro para todo mundo).

O vídeo e os quadros são de outra pessoa: ficam só em ~/Constancy-Videos/referencias/_cache-estilos, fora do pacote. Nada é apagado.
"""
import json, pathlib, re, subprocess, sys, time

AQUI = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parent / 'motor')]
import banco, referencia

PRIVADO = pathlib.Path.home() / 'Constancy-Videos/referencias/comentarios-privados.json'   # o que a pessoa falou da referência: nunca vai no pacote
CACHE = pathlib.Path.home() / 'Constancy-Videos/referencias/_cache-estilos'


def slug_nome(s):
    s = banco.unicodedata.normalize('NFD', s.lower()); s = ''.join(c for c in s if banco.unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')[:48] or 'estilo'


def volume(v):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', str(v), '-vn', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True)
    m = re.findall(r'I:\s+(-?[\d.]+) LUFS', r.stderr)
    return float(m[-1]) if m else None


def ritmo(m):
    lim = [0.0, *m['cortes_em'], m['duracao']]; pl = sorted(b - a for a, b in zip(lim, lim[1:])); q = lambda f: round(pl[min(len(pl) - 1, int(f * len(pl)))], 2)
    return dict(cortes_por_minuto=round(60 * len(m['cortes_em']) / m['duracao'], 1), plano_medio_s=m['plano_medio'], plano_mediano_s=q(.5),
                plano_curto_s=q(.1), plano_longo_s=round(pl[-1], 2), cortes_nos_3s=sum(t < 3 for t in m['cortes_em']))


def rascunho(m, v, nome, origem, tags):
    e = referencia.traduzir(m)
    return dict(id='', nome=nome, tags=tags or ['???'], usar_quando='???', origem=origem, ritmo=ritmo(m), gancho='???',
                legenda=dict(resumo=e['legenda'], palavras_por_vez=m['palavras_por_vez'], altura=m['legenda_y'], tamanho=m['legenda_tam'], caixa='???', peso='???', destaque='???'),
                enquadramento=dict(resumo=e['enquadramento'], zoom='???'), motion=dict(tipos=['???'], densidade='???'), transicoes='???', broll='???',
                energia='???', som=dict(volume_lufs=volume(v), musica='???'),
                como_fazer=dict(estilo=e['estilo'], motions=['???'], roteiro={}, passos='???'), cores_e_fontes=banco.CORES,
                o_que_importa=dict(comentario='???', peso_extra=['???'], pesos={}), som_design=dict(ouvido=False, nota='???', eventos=[dict(quando='???', som='???')]),
                camera=[dict(movimento='???', no_estudio='???')], tipografia=dict(carater='???', uso=banco.TIPOGRAFIA), motor=dict(pronto=['???'], falta=[]),
                medidas={k: m.get(k) for k in banco.MEDIDAS})


def em_md(r):
    g, l, q, mo, c = r['ritmo'], r['legenda'], r['enquadramento'], r['motion'], r['como_fazer']
    o, sd, mt = r['o_que_importa'], r['som_design'], r['motor']
    importa = f"\n**O que importa (peso extra):** {', '.join(o['peso_extra'])}\n" if o['peso_extra'] else ''
    sons = '; '.join(f"{e['quando']} → {e['som']}" for e in sd['eventos']); cam = '; '.join(f"{x['movimento']} ({x['no_estudio']})" for x in r['camera'])
    falta = ', '.join(banco.CAPACIDADES[k]['nome'] for k in mt['falta']) or 'nada'
    return f"""# {r['nome']}

{', '.join(r['tags'])}. Usar quando: {r.get('usar_quando', '')}
{importa}
- **Ritmo:** {g['cortes_por_minuto']} cortes por minuto; plano médio {g['plano_medio_s']} s (do mais curto {g['plano_curto_s']} s ao mais longo {g['plano_longo_s']} s)
- **Primeiros 3 s:** {r['gancho']}
- **Legenda:** {l['resumo']}; caixa {l['caixa']}, peso {l['peso']}, destaque: {l['destaque']}
- **Enquadramento:** {q['resumo']}; zoom: {q['zoom']}
- **Motion:** {', '.join(mo['tipos'])}; densidade: {mo['densidade']}
- **Transições:** {r['transicoes']}
- **B-roll:** {r['broll']}
- **Energia:** {r['energia']}
- **Som:** {r['som']['volume_lufs']} LUFS; música: {r['som']['musica']}
- **Efeitos sonoros:** {sons}. {sd['nota']}
- **Câmera:** {cam}
- **Tipografia:** {r['tipografia']['carater']}. {r['tipografia']['uso']}

## Como fazer no Editor Magnético Pro
Estilo `{c['estilo']}`, motions {', '.join(c['motions'])}. {c['passos']}

- **Já dá para fazer:** {', '.join(mt['pronto'])}
- **Ainda falta no motor:** {falta}

{r['cores_e_fontes']}
"""


def main():
    a = sys.argv[1:]; opt = lambda k, d='': a[a.index(k) + 1] if k in a else d
    if len(a) < 2 or a[0] not in ('medir', 'salvar'):
        sys.exit(__doc__)
    if a[0] == 'medir':
        nome = opt('--nome') or sys.exit('diga o --nome do estilo')
        pasta = CACHE / f"{time.strftime('%Y%m%d-%H%M%S')}-{slug_nome(nome)}"; pasta.mkdir(parents=True)
        v = referencia.baixar(a[1], pasta) if re.match(r'^https?://', a[1]) else pathlib.Path(a[1]).expanduser().resolve()
        if not v.exists():
            sys.exit(f'não achei {v}')
        m = referencia.medir(v, pasta); json.dump(m, open(pasta / 'medidas.json', 'w'), ensure_ascii=False, indent=1)
        referencia.dna(v, pasta); referencia.assistir(v, pasta)
        r = rascunho(m, v, nome, opt('--origem', 'arquivo'), [t.strip() for t in opt('--tags').split(',') if t.strip()])
        (pasta / 'rascunho.json').write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding='utf-8')
        print(json.dumps(dict(rascunho=str(pasta / 'rascunho.json'), folha=str(pasta / 'folha.jpg'), ja_parecidas=banco.parecidos(m)), ensure_ascii=False, indent=1))
        return
    r = json.load(open(a[1], encoding='utf-8')); d = banco.PACOTE if '--pacote' in a else banco.PESSOAL; d.mkdir(parents=True, exist_ok=True)
    if not r.get('id'):
        # pacote: 001, 002…  pessoal: p001, p002… (nunca bate com uma receita nova do pacote)
        pre = '' if '--pacote' in a else 'p'
        ns = [int(x.group(1)) for x in (re.match(pre + r'(\d+)-', f.name) for f in d.glob('*.json')) if x]
        r['id'] = f'{pre}{max(ns, default=0) + 1:03d}-{slug_nome(r["nome"])}'
    com = r['o_que_importa'].pop('comentario', '') if isinstance(r.get('o_que_importa'), dict) else ''
    ruim = banco.problemas(r)
    if ruim:
        sys.exit('não salvei: ' + '; '.join(ruim))
    if (d / f"{r['id']}.json").exists() and '--trocar' not in a:
        sys.exit(f"{r['id']} já existe (use --trocar)")
    if com and com != '???':
        j = json.loads(PRIVADO.read_text(encoding='utf-8')) if PRIVADO.exists() else {}
        j[r['id']] = com; PRIVADO.parent.mkdir(parents=True, exist_ok=True); PRIVADO.write_text(json.dumps(j, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    (d / f"{r['id']}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    (d / f"{r['id']}.md").write_text(em_md(r), encoding='utf-8')
    print('ok', d / f"{r['id']}.json")


if __name__ == '__main__':
    main()
