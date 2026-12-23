#!/usr/bin/env python3
"""Recorte de pessoa em vídeo com Robust Video Matting (estável entre quadros, cabelo fino).

Uso (com o Python do ambiente ~/MOTION/ferramentas/rvm-env):
  ~/MOTION/ferramentas/rvm-env/bin/python recorte_rvm.py <entrada.mp4> <saida.webm> [--inicio S] [--dur S] [--alfa alfa.mkv] [--ratio 0.25]

Gera um WebM VP9 com transparência (cor do vídeo original + alfa do RVM) e, se pedido, o alfa em tons de cinza (FFV1).
"""
import argparse, os, subprocess, sys, json
import numpy as np
import torch

FER = os.path.expanduser("~/MOTION/ferramentas")
sys.path.insert(0, os.path.join(FER, "RobustVideoMatting"))
from model import MattingNetwork  # noqa: E402

def probe(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate",
                        "-of", "json", f], capture_output=True, text=True)
    s = json.loads(r.stdout)["streams"][0]
    n, d = s["r_frame_rate"].split("/")
    return int(s["width"]), int(s["height"]), float(n) / float(d)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entrada"); ap.add_argument("saida")
    ap.add_argument("--inicio", type=float, default=0.0); ap.add_argument("--dur", type=float, default=0.0)
    ap.add_argument("--alfa", default=""); ap.add_argument("--ratio", type=float, default=0.25)
    a = ap.parse_args()
    w, h, fps = probe(a.entrada)
    dev = "mps" if torch.backends.mps.is_available() else "cpu"
    net = MattingNetwork("resnet50").eval().to(dev)
    net.load_state_dict(torch.load(os.path.join(FER, "modelos", "rvm_resnet50.pth"), map_location=dev))

    cut = (["-ss", str(a.inicio)] if a.inicio else []) + (["-t", str(a.dur)] if a.dur else [])
    rd = subprocess.Popen(["ffmpeg", "-v", "error", *cut, "-i", a.entrada, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
                            "-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "18", "-row-mt", "1", "-auto-alt-ref", "0", a.saida],
                           stdin=subprocess.PIPE)
    alf = None
    if a.alfa:
        alf = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
                                "-c:v", "ffv1", a.alfa], stdin=subprocess.PIPE)
    rec = [None] * 4
    n, tam = 0, w * h * 3
    with torch.no_grad():
        while True:
            buf = rd.stdout.read(tam)
            if len(buf) < tam: break
            fr = np.frombuffer(buf, np.uint8).reshape(h, w, 3)
            src = torch.from_numpy(fr).to(dev).permute(2, 0, 1).float().div(255).unsqueeze(0)
            fgr, pha, *rec = net(src, *rec, downsample_ratio=a.ratio)
            al = (pha[0, 0].clamp(0, 1) * 255).round().byte().cpu().numpy()
            rgba = np.dstack([fr, al])
            enc.stdin.write(rgba.tobytes())
            if alf: alf.stdin.write(al.tobytes())
            n += 1
    for p in (enc, alf):
        if p: p.stdin.close(); p.wait()
    rd.wait()
    print(f"ok: {a.saida} · {n} quadros · {dev}")

if __name__ == "__main__":
    main()
