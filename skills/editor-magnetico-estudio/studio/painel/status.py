#!/usr/bin/env python3
"""Atualiza o que o painel mostra para a pessoa.

  python3 status.py <id> "Transcrevendo a sua fala…"          etapa atual
  python3 status.py <id> --pronto <video.mp4> "legenda…"       vídeo pronto (copia para ~/Constancy-Videos/exportacao)
  python3 status.py <id> --entrega <pasta_entrega>             vídeo pronto + capa, legenda e revisão (pasta <video>_entrega)
  python3 status.py <id> --pergunta "Quais cores você quer?"   a tela avisa que há uma pergunta no chat do Claude (o próximo status comum tira o aviso)
  python3 status.py <id> --erro "o que aconteceu, em palavras simples"
  python3 status.py <id> --estilo <estilo.json>                o "Estilo entendido" da referência, para a pessoa aprovar no painel
      estilo.json = {"resumo": "...", "ritmo": "...", "cortes": "...", "legenda": "...", "cores_texto": "de onde vêm as cores (marca / escolha)",
                     "motion": "...", "enquadramento": "...", "quadros": "<png da folha de contato, opcional>"}
      depois: python3 esperar_aprovacao.py <id>  (espera o botão Aprovar)
<id> pode ser "ultimo" (o pedido mais recente)."""
import glob, json, os, shutil, sys

PEDIDOS = os.path.expanduser('~/Constancy-Videos/pedidos')
EXPORT = os.path.expanduser('~/Constancy-Videos/exportacao')
a = sys.argv[1:]
if len(a) < 2:
    sys.exit(__doc__)
pid = a[0]
if pid == 'ultimo':
    fs = sorted(glob.glob(os.path.join(PEDIDOS, '*.json')), key=os.path.getmtime)
    if not fs:
        sys.exit('nenhum pedido')
    f = fs[-1]
else:
    f = os.path.join(PEDIDOS, os.path.basename(pid) + '.json')
if not os.path.isfile(f):
    sys.exit(f'pedido não encontrado: {pid}')
d = json.load(open(f, encoding='utf-8'))
if a[1] == '--pronto':
    if len(a) < 3 or not os.path.isfile(a[2]):
        sys.exit('passe o caminho do mp4 pronto')
    v = os.path.abspath(os.path.expanduser(a[2])); os.makedirs(EXPORT, exist_ok=True)
    if os.path.dirname(v) != os.path.realpath(EXPORT):
        destino = os.path.join(EXPORT, os.path.basename(v)); shutil.copy2(v, destino); v = destino
    d.update(estado='pronto', etapa='Pronto!', resultado={'arquivo': os.path.basename(v), 'legenda': a[3] if len(a) > 3 else ''})
elif a[1] == '--entrega':
    p = os.path.abspath(os.path.expanduser(a[2])) if len(a) > 2 else ''
    if not os.path.isdir(p) or not os.path.isfile(os.path.join(p, 'video.mp4')):
        sys.exit('passe a pasta _entrega (com video.mp4)')
    rel = os.path.relpath(p, os.path.realpath(EXPORT))
    if rel.startswith('..'):
        sys.exit('a pasta da entrega precisa estar dentro de ' + EXPORT)
    ler = lambda n: open(os.path.join(p, n), encoding='utf-8').read() if os.path.isfile(os.path.join(p, n)) else ''
    leg = ler('legenda.md')
    # o bloco "pronto para copiar" da legenda.md vai no campo de copiar
    m = leg.split('## Legenda do Instagram', 1)
    copiar = m[1].split('\n', 1)[1].split('\n## ', 1)[0].strip() if len(m) > 1 else leg
    rv = {}
    try:
        rv = json.load(open(os.path.join(p, '.revisao.json'), encoding='utf-8'))
    except (OSError, ValueError):
        pass
    itens = rv.get('itens', [])
    d.update(estado='pronto', etapa='Pronto!', resultado={
        'arquivo': rel + '/video.mp4', 'pasta': rel, 'legenda': copiar, 'legenda_md': leg,
        'capa': rel + '/capa.png' if os.path.isfile(os.path.join(p, 'capa.png')) else '',
        'capa_feed': rel + '/capa-feed.png' if os.path.isfile(os.path.join(p, 'capa-feed.png')) else '',
        'revisao': ler('revisao.md'), 'criticos': rv.get('criticos', []),
        'atencao': sum(1 for k, _ in itens if k == 'ATENÇÃO'), 'ok': sum(1 for k, _ in itens if k == 'OK')})
elif a[1] == '--estilo':
    e = json.load(open(a[2], encoding='utf-8')) if len(a) > 2 and os.path.isfile(a[2]) else None
    if not isinstance(e, dict):
        sys.exit('passe o estilo.json')
    e.pop('cores', None)  # cores da referência nunca: o vídeo usa as cores da pessoa
    q = e.get('quadros')
    if q and os.path.isfile(q):  # a folha de contato vai para a pasta das prévias do painel
        extra = os.path.join(PEDIDOS, 'extra'); os.makedirs(extra, exist_ok=True)
        dst = os.path.join(extra, d['id'] + '-referencia.jpg'); shutil.copy2(q, dst); e['quadros'] = os.path.basename(dst)
    else:
        e.pop('quadros', None)
    e['aprovado'] = False
    d.update(estado='aprovar', estilo_ref=e, etapa='Entendi o estilo da referência. Confira e aprove para eu editar.')
elif a[1] == '--pergunta':
    d.update(estado='pergunta', pergunta=a[2] if len(a) > 2 else 'Tenho uma pergunta para você')
elif a[1] == '--erro':
    d.update(estado='erro', etapa=a[2] if len(a) > 2 else 'Algo deu errado na edição.')
else:
    d['etapa'] = a[1]
    d.pop('pergunta', None)
    if d.get('estado') in ('novo', 'pergunta'):
        d['estado'] = 'editando'
tmp = f + '.tmp'
json.dump(d, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); os.replace(tmp, f)
print(d['estado'], '·', d['etapa'])
