#!/usr/bin/env python3
"""Espera o pedido "novo" mais recente do painel, marca como "editando" e imprime o JSON.

Uso:  python3 esperar_pedido.py [--tempo 3600]
Sai com código 2 se o tempo acabar sem pedido (rode de novo)."""
import glob, json, os, sys, time

PEDIDOS = os.path.expanduser('~/Constancy-Videos/pedidos')
os.makedirs(PEDIDOS, exist_ok=True)
args = sys.argv[1:]
LIMITE = float(args[args.index('--tempo') + 1]) if '--tempo' in args else 3600


def novos():
    out = []
    for f in glob.glob(os.path.join(PEDIDOS, '*.json')):
        try:
            d = json.load(open(f, encoding='utf-8'))
        except (ValueError, OSError):
            continue
        if d.get('estado') == 'novo':
            out.append((d.get('criado', 0), f, d))
    return sorted(out)


fim = time.time() + LIMITE
while time.time() < fim:
    n = novos()
    if n:
        _, f, d = n[-1]
        d['estado'] = 'editando'; d['etapa'] = 'Recebi o seu vídeo. Começando a edição…'
        tmp = f + '.tmp'
        json.dump(d, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); os.replace(tmp, f)
        print(json.dumps(d, ensure_ascii=False, indent=1))
        sys.exit(0)
    time.sleep(1.5)
print('Nenhum pedido chegou no tempo. Rode de novo para continuar esperando.', file=sys.stderr)
sys.exit(2)
