# -*- coding: utf-8 -*-
"""Запуск полного перебора Quagmire IV (q4p8_enum.js) на K4 и на контрольных шифровках.
Контроль: настоящий английский отрывок (text8) с теми же подсказками на тех же местах, две случайные замены, случайный ключ;
берём только шифровки, у которых на местах подсказок столько же разных букв шифра, сколько у K4 (14), чтобы перебор был того же размера.
  python q4p8_driver.py k4 [период] [сдвиг фазы] [K1]
  python q4p8_driver.py control номер [период] [сдвиг фазы] [K1]"""
import json, random, subprocess, sys
from k4_polyphonic import CT, POS, PT

AZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
CRIBS = [[i, PT[i]] for i in sorted(POS)]

def slot(i, L, d): return (i + (d if i >= 63 else 0)) % L

def make_control(idx, L, d, want=None):
    if want is None: want = len({CT[i] for i, _ in CRIBS})
    passages = json.load(open("q4p8_passages.json")); rnd = random.Random(1000 + idx)
    p = list(passages[idx % len(passages)])
    for i, ch in CRIBS: p[i] = ch
    p = "".join(p)
    for _ in range(5000):
        pa = list(range(26)); rnd.shuffle(pa); ca = list(AZ); rnd.shuffle(ca); key = [rnd.randrange(26) for _ in range(L)]
        c = "".join(ca[(pa[AZ.index(ch)] + key[slot(i, L, d)]) % 26] for i, ch in enumerate(p))
        if len({c[i] for i, _ in CRIBS}) == want and nparams(c, L, d) == nparams(CT, L, d): return p, c
    raise RuntimeError("не удалось подобрать контроль")

def nparams(c, L, d):
    """Число свободных параметров перебора (как в q4p8_enum.js): жадное замыкание по уравнениям y = x + k."""
    eqs = [(("y", c[i]), ("x", ch), ("k", slot(i, L, d))) for i, ch in CRIBS]
    det = {eqs[0][1], eqs[0][2]}
    def close(s):
        ch = True
        while ch:
            ch = False
            for e in eqs:
                if sum(v in s for v in e) == 2: s.update(e); ch = True
        return s
    close(det); allv = {v for e in eqs for v in e}; nb = 0
    while det != allv:
        cand = [v for v in allv - det if nb or v[0] == "x"]
        best = max(cand, key=lambda v: (len(close(det | {v})), v))
        det = close(det | {best}); nb += 1
    return nb

def run(job, tag):
    jf, rf = f"q4p8_job_{tag}.json", f"q4p8_res_{tag}.json"
    json.dump(job, open(jf, "w"))
    subprocess.run(["node", "--max-old-space-size=6000", "q4p8_enum.js", jf, rf], check=True)
    return json.load(open(rf))

WORDS = None
def wordscore(text):
    """Лучшее разбиение на слова (десятичный логарифм вероятности); буква вне слов стоит -5."""
    global WORDS
    if WORDS is None:
        w = json.load(open("words_text8.json")); tot = w["total"]
        import math
        WORDS = {k: math.log10(v / tot) for k, v in w["words"].items()}
    n = len(text); best = [0.0] + [-1e9] * n
    for i in range(1, n + 1):
        best[i] = best[i - 1] - 5.0
        for j in range(max(0, i - 20), i):
            lp = WORDS.get(text[j:i])
            if lp is not None and best[j] + lp > best[i]: best[i] = best[j] + lp
    return best[n]

def report(r, truth=None, show=6):
    top = r["top"]
    for t in top: t["w"] = wordscore(t["text"])
    byw = sorted(top, key=lambda t: -t["w"])
    if truth:
        tr = max(top, key=lambda t: t["match"]); rank_w = 1 + sum(1 for t in top if t["w"] > tr["w"]); rank_q = 1 + sum(1 for t in top if t["s3"] > tr["s3"])
        print(f"   этап 1: истина {r['truthScore1']:.1f}, лучше неё {int(r['better1'])} из {int(r['leaves'])} | слова: истина {wordscore(truth):.1f}")
        print(f"   ближайший к истине кандидат: {tr['match']}/97 букв, место на этапе 2: {tr['r2'] + 1}, по четырёхбуквенной модели: {rank_q}, по словам: {rank_w} (оценка {tr['w']:.1f})")
        print(f"   победитель по словам: {byw[0]['w']:.1f}, верных букв {byw[0]['match']}/97: {byw[0]['text']}")
    else:
        for t in byw[:show]: print("   слова %.1f | четырёхбуквенная %.1f | этап 2: %.1f (место %d) | этап 1: место %d | %s" % (t["w"], t["s3"], t["s2"], t["r2"] + 1, t["r1"] + 1, t["text"]))
        ws = sorted(t["w"] for t in top)
        print("   оценки по словам у %d кандидатов: лучшая %.1f, вторая %.1f, медиана %.1f" % (len(ws), ws[-1], ws[-2], ws[len(ws) // 2]))

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "k4":
        L = int(sys.argv[2]) if len(sys.argv) > 2 else 8; d = int(sys.argv[3]) if len(sys.argv) > 3 else 0; K1 = int(sys.argv[4]) if len(sys.argv) > 4 else 200000
        W = int(sys.argv[5]) if len(sys.argv) > 5 else 0
        r = run({"name": f"K4 L={L} d={d}", "ct": CT, "cribs": CRIBS, "L": L, "d": d, "K1": K1, "reuse": True, "beamW": W}, f"k4_{L}_{d}" + (f"_w{W}" if W else ""))
        print(f"K4, период {L}, сдвиг фазы {d}: параметров {r['nb']}, листьев {int(r['leaves'])}, {r['sec']:.0f} с")
        report(r)
    else:
        idx = int(sys.argv[2]); L = int(sys.argv[3]) if len(sys.argv) > 3 else 8; d = int(sys.argv[4]) if len(sys.argv) > 4 else 0; K1 = int(sys.argv[5]) if len(sys.argv) > 5 else 200000
        p, c = make_control(idx, L, d)
        W = int(sys.argv[6]) if len(sys.argv) > 6 else 0
        r = run({"name": f"контроль {idx} L={L} d={d}", "ct": c, "cribs": CRIBS, "L": L, "d": d, "K1": K1, "truth": p, "reuse": True, "beamW": W}, f"ctl{idx}_{L}_{d}" + (f"_w{W}" if W else ""))
        print(f"контроль {idx} (четырёхбуквенная оценка истины {r['truthQ']:.1f}): параметров {r['nb']}, {r['sec']:.0f} с")
        print("   истина:  ", p)
        report(r, p)
