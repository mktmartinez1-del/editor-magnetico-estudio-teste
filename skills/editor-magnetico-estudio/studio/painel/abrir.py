#!/usr/bin/env python3
"""Abre o Editor Magnético Pro no navegador: liga o painel (se ainda não estiver ligado) e abre a página.
Uso: python3 abrir.py [--porta 8770]     (Mac, Windows e Linux; não pergunta nada)"""
import os, socket, subprocess, sys, time, webbrowser

AQUI = os.path.dirname(os.path.abspath(__file__))
a = sys.argv[1:]
PORTA = int(a[a.index('--porta') + 1]) if '--porta' in a else 8770
URL = f'http://127.0.0.1:{PORTA}/'


def ligado():
    with socket.socket() as s:
        s.settimeout(.4)
        return s.connect_ex(('127.0.0.1', PORTA)) == 0


if not ligado():
    log = open(os.path.join(os.path.expanduser('~/Constancy-Videos'), '.painel.log'), 'a') if os.path.isdir(os.path.expanduser('~/Constancy-Videos')) else subprocess.DEVNULL
    kw = {'creationflags': 0x00000008 | 0x00000200} if os.name == 'nt' else {'start_new_session': True}  # Windows: processo solto
    subprocess.Popen([sys.executable, os.path.join(AQUI, 'servir_painel.py'), '--porta', str(PORTA), '--sem-abrir'],
                     stdout=log, stderr=log, stdin=subprocess.DEVNULL, **kw)
    for _ in range(50):
        if ligado():
            break
        time.sleep(.1)
if sys.platform == 'darwin':
    subprocess.run(['open', URL])
elif os.name == 'nt':
    os.startfile(URL)
else:
    webbrowser.open(URL)
print('Editor Magnético Pro aberto em', URL)
