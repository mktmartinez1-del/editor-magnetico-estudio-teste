#!/usr/bin/env python3
"""Efeitos sonoros do Editor Magnético Pro com o Earshot (github.com/Leonxlnx/earshot, MIT): cada efeito é uma "tomada" nova,
gerada em código na CPU, em vez de repetir sempre o mesmo arquivo do pacote.

Uso:  python3 sons_earshot.py <pasta-do-projeto>
Lê   <projeto>/audio/cues.json  [{"t": 3.2, "som": "whoosh", "vol": 0.16}, ...]   (t = o quadro em que a coisa acontece)
Faz  <projeto>/audio/earshot/<apelido>_<n>.wav e <projeto>/audio/cues-earshot.json (caminho do arquivo + início já
     ajustado para o pico cair no quadro certo). O mixar.py usa esse arquivo sozinho quando o Earshot está instalado.
Um apelido sem par no Earshot (ou um erro) fica com o som do pacote: nada se perde.

Regras (do estudo de vídeos de motion do Earshot): som só onde algo acontece; o pico do whoosh no quadro mais rápido;
uma subida termina no quadro da revelação; nada de sino, marimba ou "braaam"; a voz sempre na frente (o nível vem do
"vol" de cada cue, como no pacote: os arquivos do Earshot saem com pico de -1 dBFS, igual aos do pacote).
"""
import json, os, re, subprocess, sys

PROG = os.path.join(os.path.expanduser("~"), "Constancy-Videos", ".programa", "earshot-venv")
EARSHOT = os.path.join(PROG, "Scripts", "earshot.exe") if os.name == "nt" else os.path.join(PROG, "bin", "earshot")

# apelido do Editor Magnético Pro -> (pedido em palavras, design do Earshot, onde o pico cai: "pico" no quadro | "inicio" no quadro)
MAPA = {
    "whoosh":        ("a soft whoosh for a transition", "whoosh/soft", "pico"),
    "whoosh-rapido": ("a fast whoosh", "whoosh/fast", "pico"),
    "swipe":         ("a card sliding in", "slide/paper", "pico"),
    "pop":           ("a rounded mid pop", "pop/soft", "pico"),
    "plop":          ("a rounded mid pop", "pop/soft", "pico"),
    "clique":        ("a mouse click", "click/cursor", "pico"),
    "tick":          ("a bright dry tick", "tick/key", "pico"),
    "blip":          ("a soft ui tick", "tick/soft", "pico"),
    "impacto":       ("a heavy bag dropped", "bag/drop", "pico"),
    "impacto-suave": ("a short low thump", "thump/door", "pico"),
    "batida":        ("a heavy bag dropped", "bag/drop", "pico"),
    "ding":          ("a soft notification knock", "notify/knock", "pico"),
    "notificacao":   ("a soft notification knock", "notify/knock", "pico"),
    "confirmar":     ("a soft notification knock", "notify/knock", "pico"),
    "glitch":        ("a glitch transition", "glitch/short", "pico"),
    "revelar":       ("a breath of air rising to a reveal", "rise/air", "pico"),
    "subida":        ("a breath of air rising to a reveal", "rise/air", "pico"),
    "digitar":       ("2 seconds of typing", "keyboard/mechanical", "inicio"),
}


def disponivel():
    return os.path.isfile(EARSHOT)


def gera(apelido, seed, destino):
    pedido, design, _ = MAPA[apelido]
    r = subprocess.run([EARSHOT, "make", pedido, "--sound", design, "--seed", str(seed), "-o", destino, "--json"],
                       capture_output=True, text=True, timeout=180)
    if r.returncode != 0 or not os.path.isfile(destino):
        raise RuntimeError((r.stderr or r.stdout).strip()[-300:])
    j = json.loads(r.stdout)
    tk = (j.get("takes") or [{}])[0]
    pico = tk.get("peak_s")
    if pico is None:
        m = re.search(r"peak at ([\d.]+) s", j.get("summary", ""))
        pico = float(m.group(1)) if m else 0.0
    return float(pico)


def converter(pasta):
    """cues.json -> cues-earshot.json. Devolve (lista, quantos do Earshot)."""
    f = os.path.join(pasta, "audio", "cues.json")
    cues = json.load(open(f, encoding="utf-8")) if os.path.exists(f) else []
    saida = os.path.join(pasta, "audio", "earshot"); os.makedirs(saida, exist_ok=True)
    meta_f = os.path.join(saida, "meta.json")
    meta = json.load(open(meta_f)) if os.path.exists(meta_f) else {}
    out, n = [], 0
    for i, c in enumerate(cues):
        ap = c.get("som")
        if ap not in MAPA or not disponivel():
            out.append(c); continue
        seed = c.get("seed", i + 1)                     # cada cue é uma tomada diferente
        nome = f"{ap}_{seed}.wav"; dst = os.path.join(saida, nome)
        try:
            if nome not in meta or not os.path.isfile(dst):
                meta[nome] = gera(ap, seed, dst)
            pico = meta[nome] if MAPA[ap][2] == "pico" else 0.0
            out.append({**c, "som": dst, "t": round(max(0.0, float(c["t"]) - pico), 3), "earshot": MAPA[ap][1]})
            n += 1
        except Exception as e:
            print(f"  aviso: Earshot falhou em '{ap}' ({e}); fica o som do pacote")
            out.append(c)
    json.dump(meta, open(meta_f, "w"), indent=1)
    json.dump(out, open(os.path.join(pasta, "audio", "cues-earshot.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return out, n


if __name__ == "__main__":
    if len(sys.argv) < 2: print(__doc__); sys.exit(1)
    if not disponivel(): print("Earshot não instalado (rode o instalador do Editor Magnético Pro); fica o som do pacote."); sys.exit(0)
    lst, n = converter(sys.argv[1])
    print(f"ok: {n} de {len(lst)} efeitos gerados pelo Earshot -> audio/cues-earshot.json")
