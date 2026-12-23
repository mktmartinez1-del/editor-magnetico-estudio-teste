"""Recorte com RobustVideoMatting (só onde existir ~/MOTION/ferramentas/rvm-env). Chamado pelo recorte.py.
uso: ~/MOTION/ferramentas/rvm-env/bin/python _recorte_rvm.py video.mp4 saida.alfa.mp4
"""
import sys, pathlib, subprocess, torch, cv2, numpy as np
RVM = pathlib.Path.home() / 'MOTION/ferramentas'
sys.path.insert(0, str(RVM / 'RobustVideoMatting'))
from model import MattingNetwork
v = pathlib.Path(sys.argv[1]).resolve()
out = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else v.with_suffix('.alfa.mp4')
dev = 'mps' if torch.backends.mps.is_available() else 'cpu'
m = MattingNetwork('resnet50').eval().to(dev)
m.load_state_dict(torch.load(RVM / 'modelos/rvm_resnet50.pth', map_location=dev))
cap = cv2.VideoCapture(str(v)); fps = cap.get(cv2.CAP_PROP_FPS)
w, h = int(cap.get(3)), int(cap.get(4))
ff = subprocess.Popen(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'gray', '-s', f'{w}x{h}', '-r', str(fps), '-i', '-',
                       '-c:v', 'libx264', '-crf', '8', '-pix_fmt', 'yuv420p', str(out)], stdin=subprocess.PIPE)
rec = [None] * 4
with torch.no_grad():
    while True:
        ok, f = cap.read()
        if not ok: break
        x = torch.from_numpy(cv2.cvtColor(f, cv2.COLOR_BGR2RGB)).to(dev).permute(2, 0, 1).float().div(255).unsqueeze(0)
        fgr, pha, *rec = m(x, *rec, downsample_ratio=0.25)
        ff.stdin.write((pha[0, 0].clamp(0, 1).mul(255).byte().cpu().numpy()).tobytes())
ff.stdin.close(); ff.wait(); print('ok', out)
