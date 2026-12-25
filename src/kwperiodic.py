"""Quagmire I/II/III/IV-lite: any dictionary-keyword mixed alphabet (as plaintext alphabet, cipher alphabet or both)
with ANY periodic key of period 1..14 (also the same with one known keyword alphabet = KRYPTOS on the other side)."""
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
alist = list(alphs)
INV = np.array([[ord(c) - 65 for c in a] for a in alist], dtype=np.int8)
IDX = np.argsort(INV, axis=1).astype(np.int16)
POS = sorted(KNOWN); Pl = np.array([ord(KNOWN[i]) - 65 for i in POS]); Cl = np.array([ord(K4[i]) - 65 for i in POS])
n = len(alist)
fixed = {"STD": np.arange(26), "KA": np.array([KA.index(ch) for ch in STD])}
hits = []
configs = []
for pa in ("kw", "STD", "KA"):
    for ca in ("kw", "STD", "KA"):
        if pa != "kw" and ca != "kw": continue
        configs.append((pa, ca))
for pa, ca in configs:
    p = IDX[:, Pl] if pa == "kw" else np.broadcast_to(fixed[pa][Pl], (n, 24))
    c = IDX[:, Cl] if ca == "kw" else np.broadcast_to(fixed[ca][Cl], (n, 24))
    for v, s in (("vig", (c - p) % 26), ("beau", (c + p) % 26)):   # variant beaufort = negated vig: same periodicity
        for per in range(1, 15):
            ok = np.ones(n, dtype=bool); ncol = 0
            first = {}
            for k, i in enumerate(POS):
                r = i % per
                if r in first:
                    ok &= (s[:, k] == s[:, first[r]]); ncol += 1
                else: first[r] = k
            if ncol >= 6:
                for a in np.where(ok)[0]:
                    hits.append((pa, ca, v, per, alphs[alist[a]], alist[a]))
print("alphabets:", n, "configs:", configs)
print("hits:", len(hits))
for h in hits[:30]: print(h)
