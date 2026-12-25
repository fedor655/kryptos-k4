"""Quagmire IV with ANY pair of dictionary-keyword mixed alphabets (plaintext alphabet from one keyword, cipher alphabet
from another) and ANY periodic key of length p: exhaustive via hash-join on crib difference signatures."""
import numpy as np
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
for w in words + ["KRYPTOS", "PALIMPSEST", "ABSCISSA"]:
    for rev in (False, True): alphs.setdefault(mixed(w, rev), w + ("~" if rev else ""))
alphs.setdefault(STD, "(standard)")
alist = list(alphs); n = len(alist)
INV = np.array([[ord(c) - 65 for c in a] for a in alist], dtype=np.int8)
IDX = np.argsort(INV, axis=1).astype(np.int64)
POS = sorted(KNOWN)
Pl = {i: ord(KNOWN[i]) - 65 for i in POS}; Cl = {i: ord(K4[i]) - 65 for i in POS}
MOD = (1 << 61) - 1
def sig(idx, letters, pairs, sign=1):
    h = np.zeros(n, dtype=np.uint64)
    for a, b in pairs:
        d = (sign * (idx[:, letters[b]] - idx[:, letters[a]])) % 26
        h = (h * np.uint64(1000003) + d.astype(np.uint64) + np.uint64(1)) % np.uint64(MOD)
    return h
total_hits = 0
for p in range(1, 17):
    ref = {}; pairs = []
    for i in POS:
        r = i % p
        if r in ref: pairs.append((ref[r], i))
        else: ref[r] = i
    if len(pairs) < 9: 
        print(f"period {p}: only {len(pairs)} constraints, skipped"); continue
    hp = sig(IDX, Pl, pairs)
    for sign, nm in ((1, "vig-type"), (-1, "beaufort-type")):
        hc = sig(IDX, Cl, pairs, sign)
        common = np.intersect1d(hp, hc)
        hits = 0
        if len(common):
            pset = {}
            for i in np.where(np.isin(hp, common))[0]: pset.setdefault(int(hp[i]), []).append(int(i))
            for j in np.where(np.isin(hc, common))[0]:
                for i in pset.get(int(hc[j]), []):
                    # exact verification
                    ok = all(((sign * (IDX[j, Cl[b]] - IDX[j, Cl[a]])) - (IDX[i, Pl[b]] - IDX[i, Pl[a]])) % 26 == 0 for a, b in pairs)
                    if ok:
                        hits += 1
                        if hits <= 5: print(f"   HIT period {p} {nm}: plain-alphabet kw={alphs[alist[i]]} cipher-alphabet kw={alphs[alist[j]]}")
        total_hits += hits
        print(f"period {p:2d} {nm:13s}: constraints {len(pairs):2d}, keyword-alphabet pairs tested {n}x{n}, hits {hits}")
print("total hits", total_hits)
