#!/usr/bin/env python3
"""Acha tomadas ruins num vídeo bruto: frase repetida (a pessoa errou e falou de novo), começo falso
("eu vou... eu vou te mostrar") e enrolação solta ("é...", "hum", "ahn").

Uso:  python3 tomadas.py <pasta-do-projeto> [papel=principal] [--aplicar [--tudo]]

Lê a transcrição por palavra da mídia (assets/midias.json), imprime as sugestões com tempo e texto e grava
<projeto>/assets/tomadas.json. Com --aplicar, junta os trechos no "remover" do edl.json (cria o edl com
"cortar_pausas": 0.18 se ainda não existir) só com as de certeza; as marcadas CONFIRMAR você mostra à pessoa
(texto que sai e texto que fica) e aplica as que ela aprovar (ou --tudo). Regra: de uma frase repetida fica a ÚLTIMA versão (a que a
pessoa terminou); mostre a lista para a pessoa antes de aplicar se houver dúvida.
"""
import json, os, re, sys, unicodedata
from difflib import SequenceMatcher

PAUSA_FRASE = 0.45      # silêncio que separa frases
JANELA = 4              # procura a repetição até 4 frases à frente
ENROLA = {"e", "é", "eh", "ehh", "ah", "ahn", "ã", "ãh", "hum", "hm", "humm", "uh", "um", "tipo", "né", "então", "assim"}

def norm(t):
    t = unicodedata.normalize("NFKD", t.lower())
    return re.sub(r"[^a-z0-9 ]", "", "".join(c for c in t if not unicodedata.combining(c))).strip()

def frases(words):
    out, cur = [], []
    for i, w in enumerate(words):
        if cur and (w["start"] - words[i - 1]["end"] > PAUSA_FRASE or words[i - 1]["text"].rstrip().endswith((".", "?", "!"))):
            out.append(cur); cur = []
        cur.append(w)
    if cur: out.append(cur)
    res = []
    for f in out:
        f = [x for x in f if norm(x["text"])] or f
        res.append({"ini": f[0]["start"], "fim": f[-1]["end"], "w": [norm(x["text"]) for x in f], "t": [x["start"] for x in f],
                    "texto": " ".join(x["text"] for x in f), "fechada": f[-1]["text"].rstrip().endswith((".", "?", "!"))})
    return res

def parecido(a, b):
    """a (a frase anterior) é uma tentativa de b? compara a frase anterior com o mesmo tamanho do começo de b."""
    if not a or not b: return 0.0
    n = len(a)
    return SequenceMatcher(None, a, b[:max(n, 2)]).ratio()

def achar(words):
    F = frases(words); tirar = []
    for i, f in enumerate(F):
        prox = F[i + 1] if i + 1 < len(F) else None
        # enrolação sozinha entre pausas
        if f["w"] and all(x in ENROLA for x in f["w"]) and len(f["w"]) <= 3:
            tirar.append({"de": f["ini"], "ate": prox["ini"] if prox else f["fim"], "tipo": "enrolação", "certeza": True, "texto": f["texto"]}); continue
        # correção no fim da frase: "...de você valorizar uma parte do patrimônio. De você dolarizar uma parte do patrimônio."
        if prox and 3 <= len(prox["w"]) < len(f["w"]):
            k = len(prox["w"]); cauda = f["w"][-k:]
            if SequenceMatcher(None, cauda, prox["w"]).ratio() >= 0.72 and cauda != prox["w"][:0]:
                tirar.append({"de": f["t"][-k], "ate": prox["ini"], "tipo": "corrigiu no meio", "certeza": cauda[0] == prox["w"][0],
                              "texto": " ".join(f["texto"].split()[-k:]), "ficou": prox["texto"]})
                continue
        for j in range(i + 1, min(len(F), i + 1 + JANELA)):
            g = F[j]
            curta = len(f["w"]) <= 4
            r = parecido(f["w"], g["w"])
            # começo falso: frase curta que é o começo da seguinte; repetição: frase parecida com o começo de outra logo depois
            if (curta and len(f["w"]) >= 1 and g["w"][:len(f["w"])] == f["w"]) or (len(f["w"]) >= 3 and r >= 0.72):
                ate = F[i + 1]["ini"] if j == i + 1 else g["ini"]
                # se entre f e g houve outras frases, elas também eram parte da tentativa que foi refeita
                prefixo = g["w"][:len(f["w"])] == f["w"]
                # certeza: era o começo exato da frase seguinte, ou ficou sem terminar. Senão, a pessoa confirma
                # (pode ser repetição de propósito: "o valor que estava / o valor que está agora").
                certeza = prefixo or not f["fechada"]
                tirar.append({"de": f["ini"], "ate": ate, "tipo": "começo falso" if curta else "repetida", "certeza": certeza,
                              "texto": " ".join(F[k]["texto"] for k in range(i, j)), "ficou": g["texto"], "semelhanca": round(r, 2)})
                break
    # junta trechos encostados
    tirar.sort(key=lambda x: x["de"]); res = []
    for t in tirar:
        if res and t["de"] <= res[-1]["ate"] + 0.05:
            res[-1]["ate"] = max(res[-1]["ate"], t["ate"]); res[-1]["texto"] += " | " + t["texto"]
            res[-1]["certeza"] = res[-1]["certeza"] and t["certeza"]
            if t.get("ficou"): res[-1]["ficou"] = t["ficou"]
        else: res.append(t)
    for t in res: t["de"] = round(max(0, t["de"] - 0.05), 3); t["ate"] = round(t["ate"] - 0.08, 3)
    return [t for t in res if t["ate"] - t["de"] > 0.2]

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args: print(__doc__); sys.exit(1)
    pasta = args[0]; papel = args[1] if len(args) > 1 else "principal"
    m = json.load(open(os.path.join(pasta, "assets", "midias.json")))[papel]
    w = json.load(open(os.path.join(pasta, m["transcricao"])))
    words = w.get("words", w) if isinstance(w, dict) else w
    res = achar(words)
    json.dump(res, open(os.path.join(pasta, "assets", "tomadas.json"), "w"), ensure_ascii=False, indent=1)
    if not res: print("Nenhuma tomada ruim encontrada."); return
    print(f"{len(res)} tomada(s) ruim(ns) para tirar ({sum(t['ate'] - t['de'] for t in res):.1f} s):")
    for t in res:
        print(f"  {t['de']:7.2f}–{t['ate']:7.2f}  [{t['tipo']}{'' if t['certeza'] else ' · CONFIRMAR'}]  sai: \"{t['texto']}\"" + (f"\n{'':19}fica: \"{t['ficou']}\"" if t.get("ficou") else ""))
    if "--aplicar" in sys.argv:
        ep = os.path.join(pasta, "edl.json")
        edl = json.load(open(ep)) if os.path.exists(ep) else {"cortar_pausas": 0.18}
        rem = edl.get("remover", [])
        for t in res:
            if not t["certeza"] and "--tudo" not in sys.argv: continue
            if [t["de"], t["ate"]] not in rem: rem.append([t["de"], t["ate"]])
        edl["remover"] = sorted(rem); json.dump(edl, open(ep, "w"), ensure_ascii=False, indent=1)
        print("aplicado em", ep)

if __name__ == "__main__":
    main()
