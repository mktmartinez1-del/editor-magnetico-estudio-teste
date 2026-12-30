#!/usr/bin/env python3
"""Banco de estilos do Editor Magnético Pro: receitas de edição (uso interno do Claude; não mostre como menu para a pessoa).

  python3 banco.py listar [--tags 2D,podcast]        receitas, com nome e tags
  python3 banco.py parecidos <medidas.json> [-n 3]   receitas mais perto de uma referência medida por referencia.py
  python3 banco.py sugerir "<palavras do assunto>"   receitas cujas tags e uso combinam com o vídeo ("escolha por mim")
  python3 banco.py ver <id>                          a receita inteira
  python3 banco.py lacunas                           o que falta no motor, por número de receitas que pedem
  python3 banco.py validar                           confere todas (campos, e nada de link ou mídia)

Receitas do pacote: studio/estilos/receitas/. Receitas da própria pessoa: ~/Constancy-Videos/estilos/ (não somem ao atualizar).
Cada receita guarda só o JEITO de editar. Cores e fontes vêm sempre da marca ou da escolha da pessoa.
"""
import json, math, pathlib, re, sys, unicodedata

PACOTE = pathlib.Path(__file__).resolve().parent / 'receitas'
PESSOAL = pathlib.Path.home() / 'Constancy-Videos/estilos'
CORES = 'Cores e fontes vêm da marca ou da escolha da pessoa, nunca da referência.'
CAMPOS = ('id', 'nome', 'tags', 'origem', 'ritmo', 'gancho', 'legenda', 'enquadramento', 'motion', 'transicoes', 'broll', 'energia', 'som', 'como_fazer', 'cores_e_fontes', 'medidas',
          'o_que_importa', 'som_design', 'camera', 'tipografia', 'motor')
TIPOGRAFIA = 'Só quando a pessoa deixa a escolha com o Claude. Com marca ou fonte escolhida, usar a da pessoa.'
CAPACIDADES = json.loads((pathlib.Path(__file__).resolve().parent / 'capacidades.json').read_text(encoding='utf-8'))
MEDIDAS = ('plano_medio', 'movimento', 'palavras_por_vez', 'legenda_y', 'legenda_tam', 'rosto_em', 'rosto_tam', 'rosto_y', 'texto_em')


def padrao():
    return json.loads((PACOTE.parent / '000-padrao.json').read_text(encoding='utf-8'))


def todas():
    out = {}
    for d in (PACOTE, PESSOAL):
        for f in sorted(d.glob('*.json')) if d.is_dir() else []:
            try:
                r = json.loads(f.read_text(encoding='utf-8')); out[r['id']] = r
            except (ValueError, KeyError) as e:
                print(f'aviso: {f.name} ignorada ({e})', file=sys.stderr)
    return list(out.values())


def perto(a, b, pesos=None):
    """0 a 100 entre duas medidas, só com o que é estilo (luz e cor ficam fora). pesos = o que mais importa na receita (medida: multiplicador)"""
    pesos = pesos or {}
    regras = [('rosto_em', .5, 30), ('movimento', 12, 10), ('palavras_por_vez', 4, 10), ('legenda_y', .4, 15), ('rosto_y', .3, 10), ('legenda_tam', .08, 5), ('rosto_tam', .25, 5)]
    soma = peso = 0.0
    if a.get('plano_medio') and b.get('plano_medio'):
        p = 25 * pesos.get('plano_medio', 1)
        soma += p * max(0, 1 - abs(math.log2(a['plano_medio'] / b['plano_medio'])) / 2); peso += p
    for k, escala, p in regras:
        if a.get(k) is not None and b.get(k) is not None:
            p *= pesos.get(k, 1); soma += p * max(0, 1 - abs(a[k] - b[k]) / escala); peso += p
    return round(100 * soma / peso) if peso else 0


def parecidos(medidas, n=3):
    rs = sorted(((perto(medidas, r['medidas'], r.get('o_que_importa', {}).get('pesos')), r) for r in todas() if r.get('medidas')), key=lambda x: -x[0])
    return [dict(id=r['id'], nome=r['nome'], parecido=p, estilo=r['como_fazer']['estilo']) for p, r in rs[:n]]


def palavras(s):
    s = unicodedata.normalize('NFD', str(s).lower()); s = ''.join(c for c in s if unicodedata.category(c) != 'Mn')
    return {w for w in re.findall(r'[a-z0-9]+', s) if len(w) > 2 or w in ('2d', '3d', 'ia')}


def sugerir(texto, n=3):
    q = palavras(texto)
    rs = sorted(((len(q & palavras(' '.join(r['tags']) + ' ' + r.get('usar_quando', ''))), r) for r in todas()), key=lambda x: -x[0])
    return [dict(id=r['id'], nome=r['nome'], combina=p, estilo=r['como_fazer']['estilo']) for p, r in rs[:n] if p]


def lacunas():
    c = {k: [r['id'] for r in todas() if k in r.get('motor', {}).get('falta', [])] for k in CAPACIDADES}
    return [dict(capacidade=k, nome=CAPACIDADES[k]['nome'], receitas=len(v), quais=v, base=CAPACIDADES[k]['base']) for k, v in sorted(c.items(), key=lambda x: -len(x[1])) if v]


def problemas(r):
    p = [f'falta {c}' for c in CAMPOS if c not in r]
    s = json.dumps(r, ensure_ascii=False)
    if re.search(r'https?://|www\.|pin\.it|/Users/|[A-Z]:\\\\|\.(mp4|mov|webm|jpe?g|png)\b', s, re.I):
        p.append('tem link, caminho ou arquivo de mídia')
    if re.search(r'#[0-9a-f]{6}\b', s, re.I):
        p.append('tem cor da referência')
    if 'comentario' in r.get('o_que_importa', {}):
        p.append('tem comentário pessoal (vai para ~/Constancy-Videos/referencias/comentarios-privados.json)')
    if '???' in s:
        p.append('ainda tem ??? para preencher')
    if r.get('como_fazer', {}).get('estilo') not in ('dividida', 'podcast', 'so-motion'):
        p.append('como_fazer.estilo inválido')
    p += [f'motor.falta desconhecida: {k}' for k in r.get('motor', {}).get('falta', []) if k not in CAPACIDADES]
    p += [f'peso de medida desconhecida: {k}' for k in r.get('o_que_importa', {}).get('pesos', {}) if k not in MEDIDAS]
    return p


def main():
    a = sys.argv[1:]
    mostra = lambda x: print(json.dumps(x, ensure_ascii=False, indent=1))
    if not a:
        sys.exit(__doc__)
    if a[0] == 'listar':
        t = palavras(a[a.index('--tags') + 1]) if '--tags' in a else set()
        mostra([dict(id=r['id'], nome=r['nome'], tags=r['tags']) for r in todas() if t <= palavras(' '.join(r['tags']))])
    elif a[0] == 'parecidos' and len(a) > 1:
        mostra(parecidos(json.load(open(a[1], encoding='utf-8')), int(a[a.index('-n') + 1]) if '-n' in a else 3))
    elif a[0] == 'sugerir' and len(a) > 1:
        mostra(sugerir(' '.join(a[1:])))
    elif a[0] == 'ver' and len(a) > 1:
        mostra(next((r for r in todas() if r['id'] == a[1]), None) or sys.exit('receita não encontrada'))
    elif a[0] == 'lacunas':
        mostra(lacunas())
    elif a[0] == 'validar':
        ruins = {r['id']: problemas(r) for r in todas() if problemas(r)}
        s = json.dumps(padrao(), ensure_ascii=False)
        if re.search(r'https?://|www\.|/Users/|\.(mp4|mov|webm|jpe?g|png)\b|#[0-9a-f]{6}\b', s, re.I) or 'comentario' in s:
            ruins['000-padrao'] = ['tem link, mídia, cor ou comentário']
        extras = [f.name for f in PACOTE.iterdir() if f.suffix not in ('.json', '.md')]
        mostra(dict(receitas=len(todas()), problemas=ruins, arquivos_a_mais=extras)); sys.exit(1 if ruins or extras else 0)
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()
