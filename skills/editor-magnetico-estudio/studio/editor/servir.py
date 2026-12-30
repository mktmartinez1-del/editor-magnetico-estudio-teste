#!/usr/bin/env python3
"""Editor Magnético Pro (ajustes) · abre no navegador tudo que foi feito no vídeo (motions, frases, legenda, tela cheia, cliques)
para a pessoa mexer de um jeito simples, e gera o vídeo final sem precisar do chat.

Uso:  python3 servir.py <pasta-do-projeto> [--porta 8765] [--sem-abrir]
O projeto precisa de studio/edicao.json:
  {"nome": "voce-nao-vende", "template": "r02-tela-dividida", "musica": "nenhuma",
   "conteudo": {...CONTEUDO do template, com "video" e "videoPrevia" relativos ao projeto...}}
Tudo roda no computador da pessoa (http://localhost), sem conta e sem internet.
"""
import json, os, sys, shutil, subprocess, threading, time, webbrowser, mimetypes
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import unquote, urlparse

AQUI = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.abspath(os.path.join(AQUI, '..', '..'))          # .../editor-magnetico-estudio
STUDIO = os.path.join(SKILL, 'studio')
TPL = os.path.join(STUDIO, 'templates')
MOTOR = os.path.join(STUDIO, 'motor')
EXPORT = os.path.expanduser('~/Constancy-Videos/exportacao')
mimetypes.add_type('video/webm', '.webm'); mimetypes.add_type('font/ttf', '.ttf'); mimetypes.add_type('audio/wav', '.wav')

args = sys.argv[1:]
if not args or args[0].startswith('-'):
    sys.exit(__doc__)
PROJ = os.path.abspath(os.path.expanduser(args[0]))
PORTA = int(args[args.index('--porta') + 1]) if '--porta' in args else 8765
EDICAO = os.path.join(PROJ, 'studio', 'edicao.json')
if not os.path.exists(EDICAO):
    sys.exit(f'Não achei {EDICAO}. Rode antes o montar.py do projeto (ele escreve o edicao.json).')

ESTADO = {'fase': 'parado', 'msg': '', 'inicio': 0, 'arquivo': ''}


def ler():
    return json.load(open(EDICAO, encoding='utf-8'))


def slug(s):
    import re, unicodedata
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-') or 'video'


def cues(C):
    """clique seco em cada troca de motion e em cada respiro de tela cheia (nunca swipe)"""
    cs = [{'t': c['ini'], 'som': 'clique', 'vol': .22} for c in C['cenas'][1:]]
    cs += [{'t': a, 'som': 'clique', 'vol': .18} for a, b in C.get('cheia', [])]
    return sorted(cs, key=lambda c: c['t'])


def pagina(E, nome):
    """escreve a página de render (CONTEUDO embutido, vídeo em file://) ao lado dos templates"""
    C = dict(E['conteudo'])
    C['video'] = 'file://' + os.path.join(PROJ, C['video'])
    C['base'] = 'file://' + PROJ + '/'   # fotos dos motions (ex.: casa) ficam no projeto
    tpl = open(os.path.join(TPL, E.get('template', 'r02-tela-dividida') + '.html'), encoding='utf-8').read()
    marca = '<script>\n// Tela dividida'
    assert marca in tpl, 'template sem o marcador do CONTEUDO'
    out = os.path.join(TPL, f'_edicao-{nome}.html')
    open(out, 'w', encoding='utf-8').write(tpl.replace(marca, f'<script>window.CONTEUDO={json.dumps(C, ensure_ascii=False)};</script>\n' + marca, 1))
    return out


def gerar():
    try:
        E = ler(); C = E['conteudo']; nome = slug(E.get('nome') or os.path.basename(PROJ))
        out = os.path.join(PROJ, 'studio', 'out'); os.makedirs(out, exist_ok=True)
        ESTADO.update(fase='som', msg='Mixando a voz com os cliques…', inicio=time.time(), arquivo='')
        os.makedirs(os.path.join(PROJ, 'audio'), exist_ok=True)
        json.dump(cues(C), open(os.path.join(PROJ, 'audio', 'cues.json'), 'w'))
        subprocess.run([sys.executable, os.path.join(SKILL, 'motor', 'mixar.py'), PROJ, '--musica', E.get('musica') or 'nenhuma'], check=True, capture_output=True)
        html = pagina(E, nome)
        dur = float(C['dur']); n = 1 if dur < 15 else 3 if dur < 90 else 5
        cortes = [round(dur * i / n, 3) for i in range(n + 1)]
        ESTADO.update(fase='render', msg=f'Renderizando em {n} partes ao mesmo tempo (leva alguns minutos)…')
        env = dict(os.environ, SUB='2')
        procs = []
        for i in range(n):
            q = f'de={cortes[i]}&ate={cortes[i + 1]}'
            log = open(os.path.join(out, f'parte{i}.log'), 'w')
            procs.append(subprocess.Popen(['node', 'render3d.js', html, os.path.join(out, f'parte{i}.mp4'), '30', q], cwd=MOTOR, env=env, stdout=log, stderr=log))
        for i, p in enumerate(procs):
            if p.wait() != 0:
                raise RuntimeError(f'a parte {i + 1} falhou: veja studio/out/parte{i}.log')
        ESTADO.update(fase='juntar', msg='Juntando as partes com o som…')
        lista = os.path.join(out, 'partes.txt')
        open(lista, 'w').write(''.join(f"file '{os.path.join(out, f'parte{i}.mp4')}'\n" for i in range(n)))
        final = os.path.join(out, 'final.mp4')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lista, '-i', os.path.join(PROJ, 'assets', 'audio', 'mix.wav'),
                        '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', final], check=True)
        os.makedirs(EXPORT, exist_ok=True)
        dest = os.path.join(EXPORT, nome + '.mp4'); shutil.copy(final, dest)
        try: os.remove(html)
        except OSError: pass
        ESTADO.update(fase='pronto', msg='Pronto! O vídeo final está na pasta exportacao.', arquivo=dest)
    except Exception as e:  # mostra o erro na página, em português simples
        ESTADO.update(fase='erro', msg=f'Não consegui gerar: {e}')


class H(SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

    def _json(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code); self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)

    def translate_path(self, path):
        p = unquote(urlparse(path).path)
        if p in ('/', '/index.html'): return os.path.join(AQUI, 'index.html')
        if p.startswith('/s/'): base, rel = SKILL, p[3:]
        elif p.startswith('/p/'): base, rel = PROJ, p[3:]
        else: base, rel = AQUI, p.lstrip('/')
        alvo = os.path.abspath(os.path.join(base, rel))
        return alvo if alvo.startswith(base) else os.path.join(AQUI, '404')

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store'); self.send_header('Accept-Ranges', 'bytes'); super().end_headers()

    def do_GET(self):
        p = urlparse(self.path).path
        if p == '/api/edicao':
            E = ler(); E['_projeto'] = os.path.basename(PROJ); return self._json(E)
        if p == '/api/status':
            return self._json({**ESTADO, 'segundos': int(time.time() - ESTADO['inicio']) if ESTADO['inicio'] else 0})
        rg = self.headers.get('Range')
        f = self.translate_path(self.path)
        if rg and rg.startswith('bytes=') and os.path.isfile(f):  # vídeo precisa de Range para pular para outro segundo
            tam = os.path.getsize(f); s, _, e = rg[6:].split(',')[0].strip().partition('-')
            if s == '': a, b = max(0, tam - int(e or 0)), tam - 1            # bytes=-500 (os últimos 500)
            else: a, b = int(s), (min(int(e), tam - 1) if e else tam - 1)
            if a >= tam:
                self.send_response(416); self.send_header('Content-Range', f'bytes */{tam}'); self.end_headers(); return
            self.send_response(206); self.send_header('Content-Type', self.guess_type(f)); self.send_header('Accept-Ranges', 'bytes')
            self.send_header('Content-Range', f'bytes {a}-{b}/{tam}'); self.send_header('Content-Length', str(b - a + 1)); self.end_headers()
            with open(f, 'rb') as fh:
                fh.seek(a); resta = b - a + 1
                while resta > 0:
                    pedaco = fh.read(min(1 << 16, resta))
                    if not pedaco: break
                    try: self.wfile.write(pedaco)
                    except (BrokenPipeError, ConnectionResetError): return
                    resta -= len(pedaco)
            return
        return super().do_GET()

    def do_POST(self):
        p = urlparse(self.path).path
        corpo = self.rfile.read(int(self.headers.get('Content-Length') or 0))
        if p == '/api/salvar':
            E = json.loads(corpo); E.pop('_projeto', None)
            shutil.copy(EDICAO, EDICAO + '.anterior')
            json.dump(E, open(EDICAO, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            return self._json({'ok': True})
        if p == '/api/gerar':
            if ESTADO['fase'] in ('som', 'render', 'juntar'): return self._json({'ok': False, 'msg': 'Já está gerando.'})
            threading.Thread(target=gerar, daemon=True).start(); return self._json({'ok': True})
        if p == '/api/abrir':
            if ESTADO.get('arquivo'): subprocess.run(['open' if sys.platform == 'darwin' else 'xdg-open', ESTADO['arquivo']])
            return self._json({'ok': True})
        self._json({'ok': False}, 404)


for porta in range(PORTA, PORTA + 20):
    try:
        srv = ThreadingHTTPServer(('127.0.0.1', porta), H); break
    except OSError:
        continue
url = f'http://localhost:{porta}/'
print(f'Editor Magnético Pro (ajustes) aberto em {url}  (Ctrl+C para fechar)', flush=True)
if '--sem-abrir' not in args:
    threading.Timer(.6, lambda: webbrowser.open(url)).start()
srv.serve_forever()
