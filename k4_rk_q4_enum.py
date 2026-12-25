# -*- coding: utf-8 -*-
"""Полный перебор для выравниваний бегущего ключа, уцелевших в k4_rk_q4.py (у каждого 4 свободных параметра).
Знак ключа не важен: замена обоих алфавитов на «минус» переводит y = x - K в y = x + K. Один процесс, низкий приоритет."""
import json, random, subprocess, sys
from k4_polyphonic import CT
import q4p8_driver as D
AZ = D.AZ; KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"; CRIBS = D.CRIBS
LOW = 0x00000040          # IDLE_PRIORITY_CLASS

def run(job, tag):
    jf, rf = f"rkq4_job_{tag}.json", f"rkq4_res_{tag}.json"
    json.dump(job, open(jf, "w"))
    subprocess.run(["node", "--max-old-space-size=3000", "q4p8_enum.js", jf, rf], check=True, stderr=subprocess.DEVNULL, creationflags=LOW)
    return json.load(open(rf))

hits = json.load(open("k4_rk_q4_hits.json")); seen = {}
for h in hits: seen.setdefault((h["alph"], h["key"]), h)
jobs = list(seen.values()); print("разных выравниваний:", len(jobs), flush=True)
rows = []
for n, h in enumerate(jobs):
    A = AZ if h["alph"] == "AZ" else KA; offs = [A.index(ch) for ch in h["key"]]
    base = {"L": 1, "d": 0, "K1": 100000, "K2": 2000, "offs": offs, "noUnitGauge": True, "cribs": CRIBS}
    res = run(dict(base, name=f"K4 rk{n}", ct=CT), f"k4_{n}")
    top = res["top"]
    if not top: print(f"{n} {h['tag']} {h['alph']}: противоречие", flush=True); continue
    for t in top: t["w"] = D.wordscore(t["text"])
    b2 = max(top, key=lambda t: t["s2"]); b3 = max(top, key=lambda t: t["s3"]); bw = max(top, key=lambda t: t["w"])
    rows.append((b2["s2"], b3["s3"], bw["w"], n, h, b2["text"], bw["text"]))
    print(f"{n} {h['tag']} {h['alph']}: решений {int(res['leaves'])} | этап 2 {b2['s2']:.1f} | четырёхбуквенная {b3['s3']:.1f} | слова {bw['w']:.1f} | {bw['text']}", flush=True)
# контроли: настоящий текст, тот же ключ, случайные алфавиты
passages = json.load(open("q4p8_passages.json")); rnd = random.Random(77)
for idx in range(4):
    h = jobs[idx * 5 % len(jobs)]; A = AZ if h["alph"] == "AZ" else KA; offs = [A.index(ch) for ch in h["key"]]
    p = list(passages[idx]);
    for i, ch in CRIBS: p[i] = ch
    p = "".join(p); want = len({CT[i] for i, _ in CRIBS})
    for _ in range(20000):
        pa = list(range(26)); rnd.shuffle(pa); ca = list(AZ); rnd.shuffle(ca)
        c = "".join(ca[(pa[AZ.index(ch)] + offs[i]) % 26] for i, ch in enumerate(p))
        if len({c[i] for i, _ in CRIBS}) == want: break
    res = run({"L": 1, "d": 0, "K1": 100000, "K2": 2000, "offs": offs, "noUnitGauge": True, "cribs": CRIBS, "name": f"контроль {idx}", "ct": c, "truth": p}, f"ctl_{idx}")
    top = res["top"]; tr = max(top, key=lambda t: t["match"]) if top else None
    b2 = max(top, key=lambda t: t["s2"]) if top else None
    print(f"контроль {idx}: решений {int(res['leaves'])} | " + (f"ближайший к истине {tr['match']}/97 (этап 2: {tr['s2']:.1f}, лучшая {b2['s2']:.1f}, её совпадение {b2['match']}/97), четырёхбуквенная {tr['s3']:.1f}, слова {D.wordscore(tr['text']):.1f}" if tr else "нет решений"), flush=True)
