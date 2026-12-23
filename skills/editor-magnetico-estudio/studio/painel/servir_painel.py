#!/usr/bin/env python3
"""Editor Magnético Estúdio · painel de entrada (a pessoa sobe o vídeo e escolhe a edição no navegador).

Uso:  python3 servir_painel.py [--porta 8770] [--sem-abrir]
Abre http://127.0.0.1:8770 no navegador. Tudo fica no computador da pessoa:
  vídeo enviado  → ~/Constancy-Videos/videos-brutos/<nome único>
  pedido         → ~/Constancy-Videos/pedidos/<id>.json   (o Claude lê com esperar_pedido.py)
  vídeo pronto   → ~/Constancy-Videos/exportacao/<arquivo> (o painel toca de lá)
"""
import json, os, re, sys, time, uuid, unicodedata, webbrowser, mimetypes, threading
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import unquote, urlparse, parse_qs

AQUI = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.abspath(os.path.join(AQUI, '..'))
SKILL = os.path.abspath(os.path.join(STUDIO, '..'))
BASE = os.path.expanduser('~/Constancy-Videos')
BRUTOS = os.path.join(BASE, 'videos-brutos')
PEDIDOS = os.path.join(BASE, 'pedidos')
EXPORT = os.path.join(BASE, 'exportacao')
AMOSTRAS = os.path.join(STUDIO, 'galeria-estudio')
MARCA = os.path.join(STUDIO, 'assets', 'marca')
FONTE = os.path.join(SKILL, 'assets', 'fonts', 'Inter.ttf')
for d in (BRUTOS, PEDIDOS, EXPORT):
    os.makedirs(d, exist_ok=True)
mimetypes.add_type('video/mp4', '.mp4'); mimetypes.add_type('font/ttf', '.ttf'); mimetypes.add_type('image/svg+xml', '.svg')

sys.path.insert(0, os.path.join(STUDIO, 'motor'))
import marca as MARCAS  # perfis de marca salvos (~/Constancy-Videos/marcas)
import base64
args = sys.argv[1:]
PORTA = int(args[args.index('--porta') + 1]) if '--porta' in args else 8770
LEMO = os.path.expanduser('~/lemo-opuscar')
PAINEL = os.path.join(PEDIDOS, '_painel.json')      # o Claude escreve: vídeo já trazido, estilo pré-escolhido e as 3 recomendações de cinema
EXTRA = os.path.join(PEDIDOS, 'extra')              # prévias feitas para o vídeo (ex.: um quadro do estilo recomendado)
THUMBS = os.path.join(PEDIDOS, '.miniaturas')
CATEGORIAS = {'Edit & Documentary': 'Edição e documentário', 'Painting & Illustration': 'Pintura e ilustração', 'Sketch & Board': 'Esboço e quadro',
              'Traditional Crafts': 'Artesanato tradicional', 'Print & Printmaking': 'Impressão e gravura', 'Graphic & Type': 'Gráfico e tipografia',
              'Line Diagrams': 'Diagramas de linha', 'Cartoons': 'Desenho animado', 'Games': 'Videogame', 'Film & Tape': 'Película e fita',
              'Screens & Interfaces': 'Telas e interfaces', 'Light & Lines': 'Luz e linhas', '3D & Miniature': '3D e miniatura',
              'Instruments & Evidence': 'Instrumentos e provas', 'Data & Maps': 'Dados e mapas'}


def estilos_cinema():
    out = []
    for d in sorted(os.listdir(os.path.join(LEMO, 'styles'))) if os.path.isdir(os.path.join(LEMO, 'styles')) else []:
        f = os.path.join(LEMO, 'styles', d, 'style.json')
        if d.startswith('_') or not os.path.isfile(f):
            continue
        try:
            j = json.load(open(f, encoding='utf-8'))
        except ValueError:
            continue
        out.append({'slug': d, 'nome': j.get('en', d), 'categoria': CATEGORIAS.get(j.get('category_en', ''), j.get('category_en', '')),
                    'num': j.get('num', ''), 'imagem': os.path.isfile(os.path.join(LEMO, 'styles', d, 'poster.jpg'))})
    return out


def miniatura(slug):
    slug = re.sub(r'[^a-z0-9-]', '', slug)
    if not slug or not os.path.isfile(os.path.join(LEMO, 'styles', slug, 'style.json')):
        return None
    os.makedirs(THUMBS, exist_ok=True)
    src = os.path.join(LEMO, 'styles', slug, 'poster.jpg')
    if not os.path.isfile(src):
        # a instalação da Lemo não traz os pôsteres: busca o pôster público do estilo no GitHub deles, uma vez
        src = os.path.join(THUMBS, slug + '-poster.jpg')
        if not os.path.isfile(src):
            try:
                import urllib.request
                u = f'https://raw.githubusercontent.com/lemomo-ai/lemo-opuscar/main/styles/{slug}/poster.jpg'
                with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'estudio-painel'}), timeout=20) as r:
                    b = r.read()
                if b[:2] != b'\xff\xd8':
                    return None
                open(src, 'wb').write(b)
            except Exception:
                return None
    dst = os.path.join(THUMBS, slug + '.jpg')
    if not os.path.isfile(dst):
        import subprocess
        for cmd in (['sips', '-Z', '520', src, '--out', dst], ['ffmpeg', '-v', 'error', '-y', '-i', src, '-vf', 'scale=520:-2', dst]):
            try:
                if subprocess.run(cmd, capture_output=True).returncode == 0 and os.path.isfile(dst):
                    break
            except OSError:
                pass
    return dst if os.path.isfile(dst) else src


CAMPOS = ('etapa', 'video', 'estilo', 'cortes', 'musica', 'cta', 'observacao', 'resultado')


def nome_limpo(s):
    base, ext = os.path.splitext(os.path.basename(s))
    base = unicodedata.normalize('NFKD', base).encode('ascii', 'ignore').decode()
    base = re.sub(r'[^A-Za-z0-9_-]+', '-', base).strip('-')[:60] or 'video'
    ext = re.sub(r'[^A-Za-z0-9.]', '', ext)[:6].lower() or '.mp4'
    return base, ext


def unico(pasta, base, ext):
    alvo = os.path.join(pasta, base + ext); n = 2
    while os.path.exists(alvo):
        alvo = os.path.join(pasta, f'{base}-{n}{ext}'); n += 1
    return alvo


def dentro(raiz, rel):
    """caminho seguro dentro de raiz (sem ../)"""
    p = os.path.realpath(os.path.join(raiz, unquote(rel)))
    return p if p.startswith(os.path.realpath(raiz) + os.sep) and os.path.isfile(p) else None


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _json(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code); self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(b))); self.send_header('Cache-Control', 'no-store'); self.end_headers(); self.wfile.write(b)

    def _arquivo(self, p):
        if not p:
            return self._json({'erro': 'não achei'}, 404)
        tam = os.path.getsize(p); tipo = mimetypes.guess_type(p)[0] or 'application/octet-stream'
        rng = self.headers.get('Range'); ini, fim = 0, tam - 1
        m = re.match(r'bytes=(\d*)-(\d*)', rng or '')
        if m and (m.group(1) or m.group(2)):
            if m.group(1):
                ini = int(m.group(1)); fim = int(m.group(2)) if m.group(2) else tam - 1
            else:
                ini = max(0, tam - int(m.group(2)))
            fim = min(fim, tam - 1)
            self.send_response(206); self.send_header('Content-Range', f'bytes {ini}-{fim}/{tam}')
        else:
            self.send_response(200)
        self.send_header('Content-Type', tipo); self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Content-Length', str(fim - ini + 1)); self.end_headers()
        with open(p, 'rb') as f:
            f.seek(ini); falta = fim - ini + 1
            try:
                while falta > 0:
                    b = f.read(min(1 << 20, falta))
                    if not b:
                        break
                    self.wfile.write(b); falta -= len(b)
            except (BrokenPipeError, ConnectionResetError):
                pass

    def do_GET(self):
        u = urlparse(self.path); p = u.path
        if p in ('/', '/index.html'):
            return self._arquivo(os.path.join(AQUI, 'index.html'))
        if p.startswith('/amostras/'):
            return self._arquivo(dentro(AMOSTRAS, p[len('/amostras/'):]))
        if p.startswith('/marca/'):
            return self._arquivo(dentro(MARCA, p[len('/marca/'):]))
        if p == '/fonte/Inter.ttf':
            return self._arquivo(FONTE if os.path.isfile(FONTE) else None)
        if p.startswith('/pronto/'):
            return self._arquivo(dentro(EXPORT, p[len('/pronto/'):]))
        if p == '/config':
            cf = {'cinema': os.path.isfile(os.path.join(LEMO, 'AGENTS.md'))}
            if os.path.isfile(PAINEL):
                try:
                    extra = json.load(open(PAINEL, encoding='utf-8'))
                    if extra.get('video') and not os.path.isfile(extra['video']):
                        extra.pop('video', None)
                    cf.update(extra)
                except ValueError:
                    pass
            return self._json(cf)
        if p == '/cinema/estilos':
            return self._json(estilos_cinema())
        if p.startswith('/cinema/miniatura/'):
            return self._arquivo(miniatura(os.path.splitext(p.rsplit('/', 1)[-1])[0]))
        if p.startswith('/extra/'):
            return self._arquivo(dentro(EXTRA, p[len('/extra/'):]) if os.path.isdir(EXTRA) else None)
        if p == '/marcas':
            at = MARCAS.ativa(); lista = []
            for m in MARCAS.listar():
                m = MARCAS.carregar(m['id'])
                lista.append({k: m.get(k) for k in ('id', 'nome_marca', 'arroba', 'nome', 'cargo', 'cores', 'fonte', 'publico', 'oferta', 'sensacao', 'nunca')} | {'logo': '/marcas/' + m['id'] + '/logo' if MARCAS.arquivo(m, 'logo') else ''})
            return self._json({'ativa': at, 'lista': lista})
        if p.startswith('/marcas/') and p.endswith('/logo'):
            m = MARCAS.carregar(MARCAS.slug(p.split('/')[2]))
            return self._arquivo(MARCAS.arquivo(m, 'logo') if m else None)
        if p == '/cenas':
            # motions do vídeo pronto (edicao.json do projeto), para "trocar / remover" um trecho
            q = parse_qs(u.query); pid = os.path.basename((q.get('id') or [''])[0])
            f = os.path.join(PEDIDOS, pid + '.json')
            if not os.path.isfile(f):
                return self._json({'erro': 'pedido não encontrado'}, 404)
            proj = json.load(open(f, encoding='utf-8')).get('projeto') or ''
            ed = os.path.join(proj, 'studio', 'edicao.json')
            if not proj or not os.path.isfile(ed):
                return self._json({'cenas': []})
            c = json.load(open(ed, encoding='utf-8')).get('conteudo', {})
            cenas = [{'ini': x.get('ini', 0), 'tipo': x.get('tipo', ''), 'texto': ' '.join(str(x.get(k) or '') for k in ('h1', 'h2')).strip()}
                     for x in c.get('cenas', []) if x.get('tipo') and (x.get('h1') or x.get('h2') or x.get('tipo') == 'motion')]
            return self._json({'cenas': cenas, 'dur': c.get('dur')})
        if p == '/status':
            pid = re.sub(r'[^a-z0-9-]', '', (parse_qs(u.query).get('id') or [''])[0])
            arq = os.path.join(PEDIDOS, pid + '.json')
            if not pid or not os.path.isfile(arq):
                return self._json({'erro': 'pedido não encontrado'}, 404)
            return self._json(json.load(open(arq, encoding='utf-8')))
        self._json({'erro': 'não achei'}, 404)

    def do_POST(self):
        p = urlparse(self.path).path
        n = int(self.headers.get('Content-Length') or 0)
        if p == '/enviar':
            base, ext = nome_limpo(unquote(self.headers.get('X-Nome') or 'video.mp4'))
            alvo = unico(BRUTOS, base, ext); tmp = alvo + '.parcial'
            with open(tmp, 'wb') as f:
                falta = n
                while falta > 0:
                    b = self.rfile.read(min(1 << 20, falta))
                    if not b:
                        break
                    f.write(b); falta -= len(b)
            if falta > 0:
                os.remove(tmp); return self._json({'erro': 'o envio parou no meio, tente de novo'}, 400)
            os.replace(tmp, alvo)
            return self._json({'video': alvo, 'nome': os.path.basename(alvo)})
        if p == '/marca':
            try:
                d = json.loads(self.rfile.read(n) or b'{}')
            except ValueError:
                return self._json({'erro': 'dados inválidos'}, 400)
            def dados_url(u):
                m = re.match(r'data:[^;]*;base64,(.*)$', str(u or ''), re.S)
                return base64.b64decode(m.group(1)) if m else None
            logo, fonte = dados_url(d.get('logo')), dados_url(d.get('fonteArq'))
            if (logo and len(logo) > 8 << 20) or (fonte and len(fonte) > 8 << 20):
                return self._json({'erro': 'arquivo grande demais (máx. 8 MB)'}, 400)
            i = MARCAS.salvar(d, logo, fonte, os.path.splitext(str(d.get('logoNome') or '.png'))[1].lower(), os.path.splitext(str(d.get('fonteNome') or '.ttf'))[1].lower())
            MARCAS.ativar(i)
            return self._json({'id': i})
        if p == '/marca/ativar':
            try:
                i = MARCAS.slug(json.loads(self.rfile.read(n) or b'{}').get('id', '')); MARCAS.ativar(i)
            except (ValueError, SystemExit):
                return self._json({'erro': 'marca não encontrada'}, 404)
            return self._json({'id': i})
        if p == '/ajuste':
            # pedido de correção de um trecho: volta para a fila do Claude (estado "novo", tipo "ajuste")
            try:
                d = json.loads(self.rfile.read(n) or b'{}')
            except ValueError:
                return self._json({'erro': 'pedido inválido'}, 400)
            f = os.path.join(PEDIDOS, os.path.basename(str(d.get('id') or '')) + '.json')
            if not os.path.isfile(f):
                return self._json({'erro': 'pedido não encontrado'}, 404)
            ped = json.load(open(f, encoding='utf-8'))
            aj = [{'acao': re.sub(r'[^a-z]', '', str(x.get('acao') or ''))[:12], 'segundo': float(x.get('segundo') or 0),
                   'texto': str(x.get('texto') or '').strip()[:400], 'cena': str(x.get('cena') or '')[:120]} for x in (d.get('ajustes') or [])][:20]
            if not aj:
                return self._json({'erro': 'nada para ajustar'}, 400)
            ped.setdefault('historico_ajustes', []).append(aj)
            ped.update(estado='novo', tipo='ajuste', ajustes=aj, etapa='Pedido de ajuste recebido. Vou refazer só esse trecho.')
            json.dump(ped, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            return self._json(ped)
        if p == '/pedido':
            try:
                d = json.loads(self.rfile.read(n) or b'{}')
            except ValueError:
                return self._json({'erro': 'pedido inválido'}, 400)
            v = os.path.realpath(str(d.get('video') or ''))
            if not v.startswith(os.path.realpath(BRUTOS) + os.sep) or not os.path.isfile(v):
                return self._json({'erro': 'suba o vídeo primeiro'}, 400)
            m = d.get('musica') or ''
            if m:
                m = os.path.realpath(m)
                if not m.startswith(os.path.realpath(BRUTOS) + os.sep) or not os.path.isfile(m):
                    m = ''
            pid = time.strftime('%Y%m%d-%H%M%S') + '-' + uuid.uuid4().hex[:4]
            ped = {'id': pid, 'estado': 'novo', 'etapa': 'Pedido recebido. O editor já vai começar.', 'criado': time.time(),
                   'video': v, 'estilo': str(d.get('estilo') or 'dividida'), 'cortes': str(d.get('cortes') or 'dinamico'),
                   'musica': m, 'estiloCinema': re.sub(r'[^a-z0-9-]', '', str(d.get('estiloCinema') or '')), 'cta': str(d.get('cta') or '').strip()[:40], 'observacao': str(d.get('observacao') or '').strip()[:2000],
                   'marca': MARCAS.slug(d['marca']) if d.get('marca') and MARCAS.carregar(MARCAS.slug(d['marca'])) else MARCAS.ativa(),
                   'resultado': None}
            json.dump(ped, open(os.path.join(PEDIDOS, pid + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            return self._json(ped)
        self._json({'erro': 'não achei'}, 404)


if __name__ == '__main__':
    srv = ThreadingHTTPServer(('127.0.0.1', PORTA), H)
    url = f'http://127.0.0.1:{PORTA}/'
    print(f'Editor Magnético Estúdio aberto em {url}  (Ctrl+C para fechar)', flush=True)
    if '--sem-abrir' not in args:
        threading.Timer(.6, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
