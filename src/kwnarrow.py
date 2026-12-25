"""Is there a keyword-mixed alphabet under which the implied key at the 24 crib positions falls in a narrow
window (i.e. 'fixed mixed table + small number')?  Statistic: max count of the 24 shifts inside any window of W consecutive values."""
import numpy as np, itertools
from kdata import *
words = open("work/words.txt").read().split()
def mixed(w, rev=False):
    seen = []
    for ch in w:
        if ch not in seen: seen.append(ch)
    rest = [c for c in STD if c not in seen]
    if rev: rest = rest[::-1]
    return "".join(seen + rest)
alphs = {}
for w in words:
    for rev in (False, True): alphs.setdefault(mixed(w, rev), w + ("~" if rev else ""))
alphs.setdefault(STD, "(standard)")
alist = list(alphs); n = len(alist)
INV = np.array([[ord(c) - 65 for c in a] for a in alist], dtype=np.int8)
IDX = np.argsort(INV, axis=1).astype(np.int16)
POS = sorted(KNOWN); Pl = np.array([ord(KNOWN[i]) - 65 for i in POS])
fixed = {"STD": np.arange(26), "KA": np.array([KA.index(ch) for ch in STD])}
def scan(Cl, W=5):
    res = []
    for pa, ca in (("kw", "STD"), ("STD", "kw"), ("kw", "kw"), ("kw", "KA"), ("KA", "kw")):
        p = IDX[:, Pl] if pa == "kw" else np.broadcast_to(fixed[pa][Pl], (n, 24))
        c = IDX[:, Cl] if ca == "kw" else np.broadcast_to(fixed[ca][Cl], (n, 24))
        for v, s in (("vig", (c - p) % 26), ("beau", (c + p) % 26)):
            hist = np.zeros((n, 26), dtype=np.int16)
            for k in range(24): np.add.at(hist, (np.arange(n), s[:, k]), 1)
            win = sum(np.roll(hist, -j, axis=1) for j in range(W))      # count in window starting at each value
            best = win.max(axis=1)
            i = int(best.argmax())
            res.append((int(best[i]), pa, ca, v, alphs[alist[i]], alist[i], int(win[i].argmax())))
    res.sort(reverse=True)
    return res
real = scan(np.array([ord(K4[i]) - 65 for i in POS]))
print("REAL: best alphabets (count of 24 shifts inside a 5-wide window):")
for r in real[:6]: print(r)
rng = np.random.default_rng(5)
nulls = [scan(rng.integers(0, 26, 24))[0][0] for _ in range(6)]
print("null maxima (random cipher letters):", nulls)
