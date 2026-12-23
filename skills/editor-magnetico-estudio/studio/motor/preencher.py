"""Editor Magnético Studio · preenche um template com o conteúdo do vídeo.
uso: python3 preencher.py <m15 | caminho/do/template.html> conteudo.json saida.html [--marca <id | pasta | marca.json | nenhuma>]
Sem --marca, usa a marca ativa (~/Constancy-Videos/marcas/ativa.txt), se houver: cores, fonte (uma fonte só), @, nome, cargo e logo entram em CONTEUDO.perfil.
A página gerada pode ficar em qualquer pasta (usa <base> apontando para os templates).
Depois: node render3d.js saida.html motion.mp4 30 "tema=...&formato=cheia|dividido|transparente"
"""
import json, os, sys, pathlib
S = pathlib.Path(__file__).resolve().parent.parent
MARCAS = pathlib.Path(os.path.expanduser('~/Constancy-Videos/marcas'))


def carregar_marca(qual=None):
    """perfil de marca salvo: ~/Constancy-Videos/marcas/<id>/marca.json (fonte e logo com caminho relativo à pasta)"""
    if qual in ('nenhuma', 'nao', 'none'):
        return None
    if not qual:
        at = MARCAS / 'ativa.txt'
        qual = at.read_text().strip() if at.is_file() else ''
        if not qual:
            return None
    p = pathlib.Path(os.path.expanduser(qual))
    if p.is_dir():
        p = p / 'marca.json'
    elif not p.is_file():
        p = MARCAS / qual / 'marca.json'
    if not p.is_file():
        return None
    m = json.loads(p.read_text(encoding='utf-8'))
    try:
        sys.path.insert(0, str(pathlib.Path(__file__).parent)); from marca import completar; m = completar(m)
    except Exception:
        pass
    f = m.get('fonte') or {}
    if f.get('arquivo') and not str(f['arquivo']).startswith('file:'):
        a = (p.parent / f['arquivo']).resolve()
        f['arquivo'] = a.as_uri() if a.is_file() else ''
    m['fonte'] = f
    if m.get('logo') and not str(m['logo']).startswith('file:'):
        a = (p.parent / m['logo']).resolve(); m['logo'] = a.as_uri() if a.is_file() else ''
    return m

def achar(tpl):
    p = pathlib.Path(tpl)
    if p.suffix == '.html' and p.exists(): return p.resolve()
    ach = sorted((S / 'templates').glob(f'{tpl}-*.html'))
    if not ach: raise SystemExit(f'template não encontrado: {tpl}')
    return ach[0]

def preencher(tpl, conteudo, saida, marca=None):
    p = achar(tpl); h = p.read_text()
    m = carregar_marca(marca)
    if m and 'perfil' not in conteudo:
        conteudo = dict(conteudo, perfil=m)
    base = f'<base href="{p.parent.as_uri()}/">'
    js = '<script>window.CONTEUDO=' + json.dumps(conteudo, ensure_ascii=False).replace('</', '<\\/') + ';</script>'
    h = h.replace('<head>', '<head>' + base, 1)
    alvo = '<script src="../motor/temas3d.js"></script>'
    if alvo not in h: raise SystemExit(f'{p.name}: não achei o script do motor')
    h = h.replace(alvo, js + alvo, 1)
    pathlib.Path(saida).write_text(h); return saida

if __name__ == '__main__':
    a = sys.argv[1:]
    mq = a[a.index('--marca') + 1] if '--marca' in a else None
    t, c, o = [x for i, x in enumerate(a) if x != '--marca' and (i == 0 or a[i - 1] != '--marca')][:3]
    print(preencher(t, json.load(open(c)), o, mq))
