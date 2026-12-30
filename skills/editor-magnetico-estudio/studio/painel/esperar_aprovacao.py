#!/usr/bin/env python3
"""Espera a pessoa aprovar o "Estilo entendido" no painel (depois de status.py <id> --estilo …).

  python3 esperar_aprovacao.py <id> [--minutos 60]
Imprime o pedido (JSON) quando aprovado; "nota" traz o que ela pediu para mudar. Código 2 = passou o tempo sem resposta."""
import json, os, sys, time

a = sys.argv[1:]
if not a:
    sys.exit(__doc__)
f = os.path.join(os.path.expanduser('~/Constancy-Videos/pedidos'), os.path.basename(a[0]) + '.json')
lim = time.time() + 60 * float(a[a.index('--minutos') + 1] if '--minutos' in a else 60)
while time.time() < lim:
    try:
        d = json.load(open(f, encoding='utf-8'))
        if (d.get('estilo_ref') or {}).get('aprovado'):
            print(json.dumps(d, ensure_ascii=False)); sys.exit(0)
    except (OSError, ValueError):
        pass
    time.sleep(2)
sys.exit(2)
