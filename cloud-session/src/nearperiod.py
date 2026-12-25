"""Near-periodicity: is the implied key 'periodic up to a small wobble' for some period?"""
from baseline import *
import random
def circ_span(vals):
    # smallest arc covering all values on Z26
    vs = sorted(set(vals))
    if len(vs) == 1: return 0
    gaps = [(vs[(i + 1) % len(vs)] - vs[i]) % 26 for i in range(len(vs))]
    return 26 - max(gaps)
def score(sh, p):
    cls = {}
    for i in POS: cls.setdefault(i % p, []).append(sh[i])
    multi = [v for v in cls.values() if len(v) > 1]
    return sum(circ_span(v) for v in multi), len(multi), max((circ_span(v) for v in multi), default=0)
random.seed(2)
print("model, period: total span over classes with >=2 members / #classes / max span   (only notable ones shown)")
for name in ("vig:P=STD,C=STD", "beau:P=STD,C=STD", "vig:P=KA,C=KA", "beau:P=KA,C=KA", "vig:P=STD,C=KA", "vig:P=KA,C=STD", "beau:P=STD,C=KA", "beau:P=KA,C=STD"):
    sh = MODELS[name]
    rows = []
    for p in range(2, 53):
        tot, n, mx = score(sh, p)
        if n < 6: continue
        # null: random shifts
        null = sorted(score({i: random.randrange(26) for i in POS}, p)[0] for _ in range(3000))
        pv = sum(1 for x in null if x <= tot) / len(null)
        rows.append((pv, p, tot, n, mx))
    rows.sort()
    print(name, [(f"p={p}", f"span={tot}", f"classes={n}", f"max={mx}", f"pval={pv:.4f}") for pv, p, tot, n, mx in rows[:4]])
