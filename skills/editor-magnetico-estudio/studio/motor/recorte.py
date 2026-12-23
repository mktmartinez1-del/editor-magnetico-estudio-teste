"""Recorte da pessoa (alfa): gera um vídeo em tons de cinza (branco = pessoa), salvo ao lado do vídeo e reaproveitado.
uso: python3 recorte.py video.mp4 [saida.alfa.mp4]
Escolhe sozinho o melhor caminho disponível:
  1. RobustVideoMatting, se existir ~/MOTION/ferramentas/rvm-env (máquina de produção);
  2. Mac: recorte de pessoa da Apple (Vision), pelo motor/mascara_apple.swift;
  3. Windows/Linux: remove-background do motor de vídeo (HyperFrames).
ESTUDIO_RECORTE=apple|hyperframes força um caminho (para testar como na máquina do aluno).
"""
import os, sys, json, pathlib, platform, subprocess, tempfile, shutil
AQUI = pathlib.Path(__file__).resolve().parent
SKILL = AQUI.parent.parent
RVM_PY = pathlib.Path.home() / 'MOTION/ferramentas/rvm-env/bin/python'
HF = ['npx', '--yes', 'hyperframes@0.9.81']

def fps(v):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=r_frame_rate', '-of', 'json', str(v)],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)['streams'][0]['r_frame_rate']

def enc(args, out):
    # suaviza a borda e o tremido entre quadros (a máscara da Apple pisca um pouco no cabelo)
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', *args, '-vf', "format=gray,tmix=frames=3:weights='1 2 1',gblur=sigma=1.1",
                    '-c:v', 'libx264', '-crf', '8', '-pix_fmt', 'yuv420p', str(out)], check=True)

def apple(v, out):
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='recorte-'))
    try:
        r = subprocess.run(['swift', str(SKILL / 'motor/mascara_apple.swift'), str(v), str(tmp)], capture_output=True, text=True)
        if r.returncode: sys.exit('O recorte da Apple falhou:\n' + r.stderr[-1500:])
        enc(['-framerate', fps(v), '-i', str(tmp / 'm_%05d.png')], out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

def hyperframes(v, out):
    tmp = pathlib.Path(tempfile.mkdtemp(prefix='recorte-'))
    try:
        w = tmp / 'p.webm'
        r = subprocess.run(HF + ['remove-background', str(v), '-o', str(w), '--quality', 'best'], capture_output=True, text=True)
        if r.returncode or not w.exists(): sys.exit('A remoção de fundo falhou:\n' + r.stderr[-1500:])
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-c:v', 'libvpx-vp9', '-i', str(w), '-vf', 'alphaextract', '-c:v', 'ffv1', str(tmp / 'a.mkv')], check=True)
        enc(['-i', str(tmp / 'a.mkv')], out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    v = pathlib.Path(sys.argv[1]).resolve()
    out = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else v.with_suffix('.alfa.mp4')
    modo = os.environ.get('ESTUDIO_RECORTE')
    if not modo:
        modo = 'rvm' if RVM_PY.exists() else ('apple' if platform.system() == 'Darwin' and shutil.which('swift') else 'hyperframes')
    print(f'recorte da pessoa ({modo})…')
    if modo == 'rvm': subprocess.run([str(RVM_PY), str(AQUI / '_recorte_rvm.py'), str(v), str(out)], check=True)
    elif modo == 'apple': apple(v, out)
    else: hyperframes(v, out)
    print('ok', out)

if __name__ == '__main__':
    main()
