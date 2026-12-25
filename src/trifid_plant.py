import random
from trifid import *
random.seed(4)
def tri_encrypt(pt, cube, p):
    inv = {v: k for k, v in cube.items()}
    out = []
    for g0 in range(0, len(pt), p):
        grp = pt[g0:g0 + p]; L = len(grp)
        flat = [cube[s][r] for r in range(3) for s in grp]
        for j in range(L): out.append(inv[tuple(flat[3 * j:3 * j + 3])])
    return out
triples = [(a, b, c) for a in range(3) for b in range(3) for c in range(3)]
base = list("THEQUICKBROWNFOXJUMPSOVERTHELAZYDOGANDTHENRUNSAWAYFROMTHEHUNTERSINTHEFORESTWHILEITRAINSHEAVILYNOW")[:97]
for i, ch in KNOWN.items(): base[i] = ch
for p in (5, 7, 10, 14):
    random.shuffle(triples); cube = dict(zip(SYM, triples))
    ct = tri_encrypt(base, cube, p)
    pt = [None] * 97
    for i, ch in KNOWN.items(): pt[i] = ch
    res = []
    for q in range(2, 21):
        ok, _ = feasible(equations(ct, pt, q))
        if ok: res.append(q)
    print(f"planted trifid period {p}: periods found feasible from the 24 known letters only: {res}")
