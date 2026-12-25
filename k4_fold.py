# -*- coding: utf-8 -*-
"""'Fold' models.  The two cribs are almost mirror images about the middle of K4:
positions 23..33 (STNORTHEAST) reflect onto 73..63 (KCOLCNILREB) under i -> 96 - i.
A key folded like a paper strip would tie them together, so test, for every centre s (pairs i <-> s - i):
 (1) palindromic key  k[i] = +-k[s-i] + d          (12 standard tableaux, any constant d)
 (2) mirror self-key  k[i] = +-N(c[s-i]) + d       (N = AZ or KA index, s any, wrap mod 97 allowed;
                                                    ONE arbitrary alphabet allowed -> covers the 12 tableaux)
 (3) mirror plain-key k[i] = +-N(p[s-i]) + d       (only where p[s-i] is known)
A real fold would pass every available check; random keys pass a check with probability 1/26."""
import io
import string
from contextlib import redirect_stdout
from itertools import combinations

import numpy as np

from kryptos_text import K4

with redirect_stdout(io.StringIO()):
    src = open("k4_routes.py", encoding="utf-8").read().split("panels = {")[0]
    ns = {}
    exec(src, ns)
check = ns["check"]

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
CRIB = {s + i: ch for s, w in CRIBS for i, ch in enumerate(w)}
POS = sorted(CRIB)
KEY = {"Vig": lambda c, p: (c - p) % 26, "Beau": lambda c, p: (c + p) % 26, "VBeau": lambda c, p: (p - c) % 26}
LAYOUTS = {"AZ": (AZ, AZ), "KA": (KA, KA), "KA>AZ": (KA, AZ), "AZ>KA": (AZ, KA)}
VARIANTS = [(f"{ln}-{m}", {i: g(CA.index(K4[i]), PA.index(CRIB[i])) for i in POS})
            for ln, (PA, CA) in LAYOUTS.items() for m, g in KEY.items()]

print("=" * 78)
print("(1) palindromic key k[i] = sign*k[s-i] + d, all centres; report every centre with >= 3 pairs that all agree")
best = []
for s in range(0, 2 * 96 + 1):
    pairs = [(i, s - i) for i in POS if i < s - i and (s - i) in CRIB]
    if len(pairs) < 3:
        continue
    for vn, ks in VARIANTS:
        for sign in (1, -1):
            ds = {(ks[a] - sign * ks[b]) % 26 for a, b in pairs}
            if len(ds) == 1:
                best.append((len(pairs), s, vn, sign, ds.pop()))
best.sort(reverse=True)
n_tests = sum(1 for s in range(193) if len([i for i in POS if i < s - i and (s - i) in CRIB]) >= 3) * 24
print(f"  centres with >= 3 pairs: {n_tests // 24}; consistent hits: {len(best)} (out of {n_tests} variant/sign tests)")
for h in best[:10]:
    print(f"  pairs={h[0]:2d} centre s={h[1]:3d} ({h[1] / 2:.1f}) {h[2]:10s} sign={h[3]:+d} d={h[4]}")

print("=" * 78)
print("(2) mirror self-key k[i] = sign*N(c[(s-i) mod 97]) + d, one arbitrary alphabet allowed")
for nm, A in (("AZ", AZ), ("KA", KA)):
    for sign in (1, -1):
        K = np.array([[(sign * A.index(K4[(s - i) % 97])) % 26 for i in POS] for s in range(97)])
        ok = check(K)
        hits = [int(x) for x in np.nonzero(ok)[0]]
        print(f"  N={nm} sign={sign:+d}: centres passing all 24 letters: {hits or 'NONE'}")
# also stepping through the text backwards with a multiplier: k[i] = N(c[(s - m*i) mod 97])
cnt = 0
hits = []
for nm, A in (("AZ", AZ), ("KA", KA)):
    for sign in (1, -1):
        rows = []
        tags = []
        for m in range(1, 97):
            for s in range(97):
                rows.append([(sign * A.index(K4[(s - m * i) % 97])) % 26 for i in POS])
                tags.append((nm, sign, m, s))
        ok = check(np.array(rows))
        cnt += len(rows)
        hits += [tags[int(x)] for x in np.nonzero(ok)[0]]
print(f"  generalised k[i] = N(c[(s - m*i) mod 97]), m = 1..96: {cnt} keys, passing: {hits or 'NONE'}")

print("=" * 78)
print("(3) mirror plain-key k[i] = sign*N(p[s-i]) + d where p[s-i] is known (12 tableaux, N = AZ/KA)")
res = []
for s in range(0, 2 * 96 + 1):
    avail = [i for i in POS if (s - i) in CRIB and s - i != i]
    if len(avail) < 4:
        continue
    for vn, ks in VARIANTS:
        for nm, A in (("AZ", AZ), ("KA", KA)):
            for sign in (1, -1):
                ds = {(ks[i] - sign * A.index(CRIB[s - i])) % 26 for i in avail}
                if len(ds) == 1:
                    res.append((len(avail), s, vn, nm, sign))
res.sort(reverse=True)
print(f"  consistent: {len(res)}; best: {res[:8] or 'NONE'}")
print("\nExpected by chance for (1): a centre with n pairs passes one variant/sign with prob 26^-(n-1).")
