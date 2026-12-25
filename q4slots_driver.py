# -*- coding: utf-8 -*-
"""Quagmire IV (две произвольные скрытые замены) с ПРОИЗВОЛЬНОЙ раскладкой ключа по позициям: slot(i) задаётся формулой.
Раскладка «line»: ключ периода L начинается заново в каждой строке шириной W; K4 начинается со столбца off этой строки.
  python q4slots_driver.py k4 line W off L [beamW]
  python q4slots_driver.py control номер line W off L [beamW]
beamW = 0 - полный перебор."""
import json, random, subprocess, sys
from k4_polyphonic import CT
import q4p8_driver as D
import k4_rowcol_q4 as R

AZ = D.AZ; CRIBS = D.CRIBS
def layout(kind, W, off, L, ct=None):
    if kind == "line": return [((i + off) % W) % L for i in range(97)]
    if kind == "route":                 # раскладка номер W из k4_routekey_q4_hits.json
        return json.load(open("k4_routekey_q4_hits.json", encoding="utf-8"))[W]["slots"]
    if kind in ("cia", "cio"):          # прерываемый ключ: заново после буквы шифра с номером W ("cia") или на ней ("cio")
        import k4_interrupted_q4 as I
        return I.slots_cipher(CT if ct is None else ct, AZ[W], L, kind == "cia")
    raise ValueError(kind)

def dims(ct, slots):
    res, free = R.feasible(lambda i: [("s", slots[i])], ct=ct, tries=40)
    return res, free

KIND = [None, None]
def make_control(idx, slots, L):
    passages = json.load(open("q4p8_passages.json")); rnd = random.Random(9000 + idx)
    p = list(passages[idx % len(passages)])
    for i, ch in CRIBS: p[i] = ch
    p = "".join(p); want = len({CT[i] for i, _ in CRIBS}); target = dims(CT, slots)[1]
    for _ in range(5000):
        pa = list(range(26)); rnd.shuffle(pa); ca = list(AZ); rnd.shuffle(ca); key = [rnd.randrange(26) for _ in range(L)]
        if KIND[0] in ("cia", "cio"):
            out = []; cur = 0; X = AZ[KIND[1]]
            for i, ch in enumerate(p):
                if KIND[0] == "cio":
                    # буква шифра зависит от слота, а слот - от того, равна ли она X: пробуем «без сброса», затем «со сбросом»
                    cc = ca[(pa[AZ.index(ch)] + key[cur % L]) % 26]
                    if cc == X:
                        cc0 = ca[(pa[AZ.index(ch)] + key[0]) % 26]
                        if cc0 != X: break
                        cur = 0; cc = cc0
                    else:
                        cc0 = ca[(pa[AZ.index(ch)] + key[0]) % 26]
                        if cc0 == X: break          # двусмысленность при расшифровке - такой контроль не берём
                    out.append(cc); cur += 1
                else:
                    cc = ca[(pa[AZ.index(ch)] + key[cur % L]) % 26]; out.append(cc); cur += 1
                    if cc == X: cur = 0
            if len(out) < len(p): continue
            c = "".join(out); sl = layout(KIND[0], KIND[1], 0, L, ct=c)
            if len({c[i] for i, _ in CRIBS}) == want and dims(c, sl)[1] == target: return p, c, sl
            continue
        c = "".join(ca[(pa[AZ.index(ch)] + key[slots[i]]) % 26] for i, ch in enumerate(p))
        if len({c[i] for i, _ in CRIBS}) == want and dims(c, slots)[1] == target: return p, c, slots
    raise RuntimeError("не удалось подобрать контроль")

def run(job, tag):
    jf, rf = f"q4slots_job_{tag}.json", f"q4slots_res_{tag}.json"
    json.dump(job, open(jf, "w"))
    with open(f"q4slots_log_{tag}.txt", "w", encoding="utf-8") as lg:
        subprocess.run(["node", "--max-old-space-size=6000", "q4p8_enum.js", jf, rf], check=True, stdout=lg, stderr=subprocess.DEVNULL)
    return json.load(open(rf))

if __name__ == "__main__":
    mode = sys.argv[1]; a = sys.argv[2:]
    if mode == "control": idx = int(a[0]); a = a[1:]
    kind, W, off, L = a[0], int(a[1]), int(a[2]), int(a[3]); beamW = int(a[4]) if len(a) > 4 else 0
    KIND[0], KIND[1] = kind, W
    slots = layout(kind, W, off, L); tag = f"{kind}{W}_{off}_L{L}" + (f"_w{beamW}" if beamW else "")
    base = {"L": L, "d": 0, "K1": 200000, "K2": 3000, "slots": slots, "cribs": CRIBS, "beamW": beamW}
    if mode == "k4":
        res = run(dict(base, name="K4 " + tag, ct=CT), "k4_" + tag); top = res["top"]
        if not top: print(f"K4 {tag}: решений нет"); sys.exit()
        for t in top: t["w"] = D.wordscore(t["text"])
        b2 = max(top, key=lambda t: t["s2"]); b3 = max(top, key=lambda t: t["s3"]); bw = max(top, key=lambda t: t["w"])
        ws = sorted(t["w"] for t in top)
        print(f"K4 {tag}: решений {int(res['leaves'])}, {res['sec']:.0f} с | этап 2: {b2['s2']:.1f} | четырёхбуквенная: {b3['s3']:.1f} | слова: лучшая {bw['w']:.1f}, медиана {ws[len(ws)//2]:.1f}")
        print("   лучший по этапу 2:        ", b2["text"]); print("   лучший по четырёхбуквенной:", b3["text"]); print("   лучший по словам:         ", bw["text"])
    else:
        p, c, slots = make_control(idx, slots, L); base["slots"] = slots
        res = run(dict(base, name=f"контроль {idx} " + tag, ct=c, truth=p), f"ctl{idx}_" + tag); top = res["top"]
        tr = max(top, key=lambda t: t["match"]) if top else None
        r3 = 1 + sum(1 for t in top if t["s3"] > tr["s3"]) if tr else 0
        fake = [t for t in top if t["match"] < 45]
        print(f"контроль {idx} {tag}: решений {int(res['leaves'])}, {res['sec']:.0f} с | этап 1: истина {res['truthScore1']:.1f}, лучше неё {int(res['better1'])} | " +
              (f"ближайший к истине: {tr['match']}/97, место на этапе 2: {tr['r2'] + 1}, по четырёхбуквенной: {r3}, оценки {tr['s2']:.1f} / {tr['s3']:.1f}" if tr else "решений нет") +
              (f" | потолок ложных: {max(t['s2'] for t in fake):.1f} / {max(t['s3'] for t in fake):.1f}" if fake else ""))
