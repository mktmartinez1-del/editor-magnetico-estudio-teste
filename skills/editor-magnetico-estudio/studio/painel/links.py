"""Traz o vídeo da pessoa por link (YouTube, Google Drive e outros que o yt-dlp conhece). Usado pelo servir_painel.py.
Teste no terminal:  python3 links.py <link> <pasta>"""
import html, os, re, shutil, subprocess, sys, threading, time, uuid
from urllib.parse import unquote, urlparse, parse_qs

LIMITE = 4 << 30      # 4 GB
PEDE = ' Se preferir, envie o arquivo aqui.'
ERROS = {
    'link': 'Cole o link completo do vídeo, começando com https://',
    'pasta': 'Esse link é de uma pasta. No Google Drive, abra o vídeo, copie o link dele e cole aqui.',
    'drive': 'Não consegui abrir esse vídeo do Drive. Em Compartilhar, escolha “Qualquer pessoa com o link”.' + PEDE,
    'cota': 'O Google Drive bloqueou esse download por excesso de acessos.' + PEDE,
    'privado': 'Esse vídeo é privado ou pede login.' + PEDE,
    'site': 'Não consegui baixar desse link.' + PEDE,
    'video': 'Esse link não abriu um vídeo. Confira o link ou envie o arquivo aqui.',
    'grande': 'Esse vídeo passa de 4 GB. Envie uma versão menor.',
    'programa': 'Ainda não consigo baixar links neste computador. Envie o arquivo aqui.',
    'demora': 'O download demorou demais. Confira a internet ou envie o arquivo aqui.',
}
TAREFAS = {}


class Falha(Exception):
    pass


def programa(n):
    return shutil.which(n) or next((c for c in (os.path.expanduser('~/.local/bin/' + n), '/opt/homebrew/bin/' + n, '/usr/local/bin/' + n) if os.path.isfile(c)), None)


def valido(link):
    if len(link) > 1000 or re.search(r'\s', link):
        return False
    u = urlparse(link); h = (u.hostname or '').lower()
    return u.scheme in ('http', 'https') and '.' in h and not re.fullmatch(r'[\d.]+|.*\.(local|localhost|internal)', h) and not u.username


def eh_drive(link):
    return (urlparse(link).hostname or '').lower() in ('drive.google.com', 'docs.google.com', 'drive.usercontent.google.com')


def id_drive(link):
    u = urlparse(link); q = parse_qs(u.query)
    if '/folders/' in u.path or u.path.startswith('/drive/'):
        raise Falha('pasta')
    m = re.search(r'/d/([\w-]{10,})', u.path); i = m.group(1) if m else (q.get('id') or [''])[0]
    if not re.fullmatch(r'[\w-]{10,}', i):
        raise Falha('drive')
    return i, re.sub(r'[^\w-]', '', (q.get('resourcekey') or [''])[0])


def do_drive(link, base, t):
    """download direto de um arquivo compartilhado com qualquer pessoa que tenha o link"""
    curl = programa('curl') or _falha('programa')
    i, rk = id_drive(link); tmp, cab = base + '.parcial', base + '.cab'
    url = f'https://drive.usercontent.google.com/download?id={i}&export=download&confirm=t' + (f'&resourcekey={rk}' if rk else '')
    try:
        for volta in range(2):
            p = subprocess.Popen([curl, '-sSL', '--proto', '=https', '--proto-redir', '=https', '--max-filesize', str(LIMITE), '--connect-timeout', '20', '--speed-time', '60', '--speed-limit', '1000',
                                  '-D', cab, '-o', tmp, url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            while p.poll() is None:
                time.sleep(.4); tam = re.findall(r'(?im)^content-length:\s*(\d+)', _ler(cab))
                if tam and int(tam[-1]) > 1 << 20 and os.path.isfile(tmp):
                    t['pct'] = min(99, round(100 * os.path.getsize(tmp) / int(tam[-1])))
            c = _ler(cab); tipo = (re.findall(r'(?im)^content-type:\s*([^\s;]+)', c) or [''])[-1]
            if p.returncode == 63:
                raise Falha('grande')
            if p.returncode or not os.path.isfile(tmp):
                raise Falha('drive')
            if tipo != 'text/html':
                n = re.findall(r"(?im)^content-disposition:.*?filename\*=UTF-8''([^;\r\n]+)", c) or re.findall(r'(?im)^content-disposition:.*?filename="([^"]+)"', c)
                return tmp, unquote(n[-1]) if n else 'video-do-drive.mp4'
            pag = _ler(tmp, 200000); u = re.search(r'name="uuid" value="([\w-]+)"', pag)   # aviso de arquivo grande
            if volta == 0 and u:
                url += '&uuid=' + u.group(1); continue
            raise Falha('cota' if re.search(r'quota|cota', pag, re.I) and 'accounts.google' not in pag else 'drive')
    except Falha:
        if os.path.isfile(tmp):
            os.remove(tmp)
        raise
    finally:
        if os.path.isfile(cab):
            os.remove(cab)


def do_site(link, base, t):
    yt = programa('yt-dlp') or _falha('programa')
    p = subprocess.Popen([yt, '--no-playlist', '--no-warnings', '--newline', '--no-colors', '--match-filter', '!is_live', '--max-filesize', '4G', '--socket-timeout', '20',
                          '-S', 'res:1080,vcodec:h264,acodec:aac', '-f', 'bv*+ba/b', '--merge-output-format', 'mp4', '--print', 'after_move:ARQ %(title)s', '--progress',
                          '--progress-template', 'download:PCT %(progress._percent_str)s', '-o', base + '.%(ext)s', '--', link],
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
    vigia = threading.Timer(1800, p.kill); vigia.start(); nome, fim = '', []
    for l in p.stdout:
        m = re.match(r'PCT\s+([\d.]+)%', l)
        if m:
            t['pct'] = max(t['pct'], min(99, round(float(m.group(1)))))
        elif l.startswith('ARQ '):
            nome = l[4:].strip()
        else:
            fim = (fim + [l])[-8:]
    r = p.wait(); passou = not vigia.is_alive(); vigia.cancel()
    pasta = os.path.dirname(base); fs = [f for f in os.listdir(pasta) if f.startswith(os.path.basename(base) + '.') and not f.endswith(('.part', '.ytdl'))]
    if r or not nome or not fs:
        for f in os.listdir(pasta):
            if f.startswith(os.path.basename(base)):
                os.remove(os.path.join(pasta, f))
        x = ' '.join(fim).lower()
        raise Falha('demora' if passou else 'privado' if re.search(r'private|login|log in|sign in|members|cookies', x) else 'grande' if 'max-filesize' in x else 'site')
    return os.path.join(pasta, fs[0]), nome + os.path.splitext(fs[0])[1]


def _falha(k):
    raise Falha(k)


def _ler(f, n=20000):
    try:
        return open(f, encoding='utf-8', errors='replace').read(n)
    except OSError:
        return ''


def tem_video(f):
    pb = programa('ffprobe')
    if not pb:
        return True
    r = subprocess.run([pb, '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=codec_type:format=duration', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout
    return 'video' in r and any(float(x) > .5 for x in re.findall(r'\d+\.\d+', r))


def baixar(link, pasta, t, destino):
    """baixa e devolve (caminho, nome). destino(nome) escolhe o caminho final"""
    if not valido(link):
        raise Falha('link')
    base = os.path.join(pasta, '.link-' + uuid.uuid4().hex[:10])
    arq, nome = (do_drive if eh_drive(link) else do_site)(link, base, t)
    if not tem_video(arq):
        os.remove(arq); raise Falha('video')
    alvo = destino(html.unescape(nome)); os.replace(arq, alvo)
    return alvo, os.path.basename(alvo)


def comecar(link, pasta, destino):
    i = uuid.uuid4().hex[:12]; t = TAREFAS[i] = {'estado': 'baixando', 'pct': 0}

    def vai():
        try:
            v, n = baixar(link, pasta, t, destino); t.update(estado='ok', pct=100, video=v, nome=n)
        except Falha as e:
            t.update(estado='erro', erro=ERROS[str(e)])
        except Exception as e:
            print('link:', repr(e), file=sys.stderr, flush=True); t.update(estado='erro', erro=ERROS['site'])
    threading.Thread(target=vai, daemon=True).start()
    return i


if __name__ == '__main__':
    t = {'pct': 0}
    try:
        print(*baixar(sys.argv[1], sys.argv[2], t, lambda n: os.path.join(sys.argv[2], re.sub(r'[^\w.-]+', '-', n))))
    except Falha as e:
        sys.exit(ERROS[str(e)])
