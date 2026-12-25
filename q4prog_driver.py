# -*- coding: utf-8 -*-
"""Quagmire IV (две произвольные скрытые замены) с ПРОГРЕССИВНЫМ ключом: k(i) = k[i mod L] + r * floor((i + ph) / B).
Ключ длиной L после каждого блока из B букв сдвигается на r. Умножение всех мест на обратимое число переводит r в 1, 2 или 13,
поэтому достаточно r из {1, 2, 13}. Перебор - q4p8_enum.js в лучевом режиме (на 9 параметрах совпадает с полным перебором).
  python q4prog_driver.py k4 L r ph [B] [W]
  python q4prog_driver.py control номер L r ph [B] [W]"""
import json, random, subprocess, sys
from k4_polyphonic import CT, POS, PT
import q4p8_driver as D

AZ = D.AZ; CRIBS = D.CRIBS
def offsets(n, r, ph, B): return [(r * ((i + ph) // B)) % 26 for i in range(n)]

def make_control(idx, L, offs):
    passages = json.load(open("q4p8_passages.json")); rnd = random.Random(5000 + idx)
    p = list(passages[idx % len(passages)])
    for i, ch in CRIBS: p[i] = ch
    p = "".join(p); want = len({CT[i] for i, _ in CRIBS}); target = D.nparams(CT, L, 0)
    for _ in range(20000):
        pa = list(range(26)); rnd.shuffle(pa); ca = list(AZ); rnd.shuffle(ca); key = [rnd.randrange(26) for _ in range(L)]
        c = "".join(ca[(pa[AZ.index(ch)] + key[i % L] + offs[i]) % 26] for i, ch in enumerate(p))
        if len({c[i] for i, _ in CRIBS}) == want and D.nparams(c, L, 0) == target: return p, c
    raise RuntimeError("не удалось подобрать контроль")

def run(job, tag):
    jf, rf = f"q4prog_job_{tag}.json", f"q4prog_res_{tag}.json"
    json.dump(job, open(jf, "w"))
    subprocess.run(["node", "--max-old-space-size=6000", "q4p8_enum.js", jf, rf], check=True, stderr=subprocess.DEVNULL)
    return json.load(open(rf))

if __name__ == "__main__":
    mode = sys.argv[1]; a = sys.argv[2:]
    if mode == "control": idx = int(a[0]); a = a[1:]
    L, r, ph = int(a[0]), int(a[1]), int(a[2]); B = int(a[3]) if len(a) > 3 else L; W = int(a[4]) if len(a) > 4 else 1000000
    offs = offsets(97, r, ph, B); tag = f"L{L}_r{r}_ph{ph}_B{B}"
    base = {"L": L, "d": 0, "K1": 200000, "K2": 2000, "offs": offs, "noUnitGauge": True, "beamW": W, "cribs": CRIBS}
    if mode == "k4":
        res = run(dict(base, name="K4 " + tag, ct=CT), "k4_" + tag)
        top = res["top"]
        if not top: print(f"K4 {tag}: противоречие (нет ни одного решения)"); sys.exit()
        b2 = max(top, key=lambda t: t["s2"]); b3 = max(top, key=lambda t: t["s3"])
        for t in top: t["w"] = D.wordscore(t["text"])
        bw = max(top, key=lambda t: t["w"])
        print(f"K4 {tag}: решений в луче {int(res['leaves'])} | этап 2: {b2['s2']:.1f} | четырёхбуквенная: {b3['s3']:.1f} | слова: {bw['w']:.1f} | {b2['text']}")
    else:
        p, c = make_control(idx, L, offs)
        res = run(dict(base, name=f"контроль {idx} " + tag, ct=c, truth=p), f"ctl{idx}_" + tag)
        top = res["top"]; tr = max(top, key=lambda t: t["match"]) if top else None
        print(f"контроль {idx} {tag}: решений в луче {int(res['leaves'])} | этап 1: истина {res['truthScore1']:.1f}, лучше неё {int(res['better1'])} | " +
              (f"ближайший к истине: {tr['match']}/97, место на этапе 2: {tr['r2'] + 1}, оценка {tr['s2']:.1f} (лучшая {res['best2']:.1f}), четырёхбуквенная {tr['s3']:.1f}" if tr else "решений нет"))
