# -*- coding: utf-8 -*-
"""K4 = P + T(P): the key at position i is the PLAINTEXT letter at position pi(i), pi a transposition
(K3-style grid rotations with all widths/shifts, columnar w 2..8 all column orders + their inverses,
decimation i -> a*i+b mod 97, rail fence 2..12).  Only positions i with pi(i) also in a crib are checkable.
12 standard tableaux x indicator AZ/KA; settings with >= 4 checks all matching are reported, with the
chance expectation sum(26^-checks)."""
import itertools
import string

import numpy as np

from kryptos_text import K4

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
CRIB = {21 + i: ch for i, ch in enumerate("EASTNORTHEAST")}
CRIB.update({63 + i: ch for i, ch in enumerate("BERLINCLOCK")})
POS = sorted(CRIB)
N = 97
TABLES = {"AZ": (AZ, AZ), "KA": (KA, KA), "KA>AZ": (KA, AZ), "AZ>KA": (AZ, KA)}
FORMS = {"Vig": lambda c, p: (c - p) % 26, "Beau": lambda c, p: (c + p) % 26, "VBeau": lambda c, p: (p - c) % 26}
KEYS = {(tn, fn): {i: g(CA.index(K4[i]), PA.index(CRIB[i])) for i in POS}
        for (tn, (PA, CA)), (fn, g) in itertools.product(TABLES.items(), FORMS.items())}


def rot(n, w, cw):
    rows = -(-n // w)
    cols = range(w) if cw else range(w - 1, -1, -1)
    return [r * w + c for c in cols for r in (range(rows - 1, -1, -1) if cw else range(rows)) if r * w + c < n]


def inverse(p):
    q = [0] * len(p)
    for i, v in enumerate(p):
        q[v] = i
    return q


perms = {}
for w1 in range(2, 49):
    for cw in (True, False):
        perms[f"rot w{w1} {cw}"] = rot(N, w1, cw)
for w1, w2 in itertools.product(range(2, 25), range(2, 49)):
    a, b = rot(N, w1, True), rot(N, w2, True)
    comp = [a[i] for i in b]
    for sh in range(0, N, 1):
        perms[f"K3recipe w{w1}/{w2} s{sh}"] = [comp[(j + sh) % N] for j in range(N)]
for w in range(2, 9):
    H = -(-N // w)
    for order in itertools.permutations(range(w)):
        seq = [r * w + c for c in order for r in range(H) if r * w + c < N]
        perms[f"col w{w} {order}"] = seq
for a in range(1, N):
    for b in range(N):
        perms[f"dec a{a} b{b}"] = [(a * i + b) % N for i in range(N)]
for rails in range(2, 13):
    cyc = list(range(rails)) + list(range(rails - 2, 0, -1))
    seq = sorted(range(N), key=lambda i: (cyc[i % len(cyc)], i))
    perms[f"rail {rails}"] = seq
allp = {}
for k, p in perms.items():
    allp[k] = p
    allp[k + " ^-1"] = inverse(p)
print(f"permutations: {len(allp):,}", flush=True)

hits, expected = [], 0.0
for name, pi in allp.items():
    pairs = [(i, pi[i]) for i in POS if pi[i] in CRIB and pi[i] != i]
    if len(pairs) < 4:
        continue
    for v, ks in KEYS.items():
        for X, xn in ((AZ, "AZ"), (KA, "KA")):
            expected += 26.0 ** -len(pairs)
            if all(ks[i] == X.index(CRIB[j]) for i, j in pairs):
                hits.append((len(pairs), name, v, xn))
hits.sort(reverse=True)
print(f"chance expectation of full matches: {expected:.2f}")
print("K4 = P + T(P) consistent settings:", hits[:10] if hits else "NONE")
