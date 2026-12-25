"""Keyword-mixed alphabets + (English) running key: derive the 24 key letters implied by the cribs for every
keyword alphabet / role assignment / cipher type and score them as English."""
import numpy as np, itertools, sys
from kdata import *
Q = np.load("work/quad.npy")
words = open("work/words.txt").read().split()
def mixed(w, rev=False):
    seen = []; 
    for ch in w:
        if ch not in seen: seen.append(ch)
    rest = [c for c in STD if c not in seen]
    if rev: rest = rest[::-1]
    return "".join(seen + rest)
alphs = {}
for w in words:
    for rev in (False, True):
        a = mixed(w, rev)
        alphs.setdefault(a, w + ("~" if rev else ""))
alist = list(alphs)
print("distinct alphabets:", len(alist))
INV = np.array([[ord(c) - 65 for c in a] for a in alist], dtype=np.int8)        # position -> letter
IDX = np.argsort(INV, axis=1).astype(np.int8)                                   # letter -> position
POS = sorted(KNOWN)
def run(ctl, ptl, label, topn=12):
    Pl = np.array([ord(c) - 65 for c in ptl]); Cl = np.array([ord(c) - 65 for c in ctl])
    n = len(alist); best = []
    std_p = np.broadcast_to(Pl, (n, 24)); std_c = np.broadcast_to(Cl, (n, 24))
    for pa, ca, ki in itertools.product((0, 1), repeat=3):
        if pa + ca + ki == 0: continue
        p = IDX[:, Pl].astype(np.int16) if pa else std_p
        c = IDX[:, Cl].astype(np.int16) if ca else std_c
        for v, s in (("vig", (c - p) % 26), ("beau", (c + p) % 26), ("var", (p - c) % 26)):
            k = np.take_along_axis(INV, s.astype(np.int64), axis=1).astype(np.int64) if ki else s.astype(np.int64)
            sc = np.zeros(n)
            for a, b in ((0, 13), (13, 24)):
                f = k[:, a:b]
                q = f[:, :-3] * 17576 + f[:, 1:-2] * 676 + f[:, 2:-1] * 26 + f[:, 3:]
                sc += Q[q].sum(axis=1)
            sc /= 18
            for i in np.argsort(-sc)[:topn]:
                best.append((float(sc[i]), f"{v} PA={'kw' if pa else 'std'} CA={'kw' if ca else 'std'} KI={'kw' if ki else 'std'}", alphs[alist[i]],
                             "".join(chr(65 + x) for x in k[i, :13]) + " | " + "".join(chr(65 + x) for x in k[i, 13:])))
    best.sort(reverse=True)
    print(f"--- {label}: top scores (English text ~ -4.3, random ~ -7.5)")
    for b in best[:topn]: print(f"{b[0]:.3f}  {b[1]:28s} kw={b[2]:18s} key: {b[3]}")
    return best[0][0]
ct = "".join(K4[i] for i in POS); pt = "".join(KNOWN[i] for i in POS)
obs = run(ct, pt, "REAL K4 cribs")
rng = np.random.default_rng(1)
nulls = []
for t in range(6):
    fake = "".join(rng.choice(list(STD), 24))
    nulls.append(run(fake, pt, f"null {t} (random ciphertext letters)", topn=1))
print("observed best", round(obs, 3), "null bests", [round(x, 3) for x in nulls])
