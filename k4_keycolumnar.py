# -*- coding: utf-8 -*-
"""Periodic keyword laid out through a KEYED COLUMNAR transposition (width 2..8, every column order, plus the
inverse): key at position i = K[j(i) mod L].  Equivalent to: transpose, periodic Vigenere, transpose back
(crib positions preserved).  12 standard tableaux, L = 1..30.  Exact; report with >= 6 checks."""
import itertools
import string

import numpy as np

from kryptos_text import K4

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
CRIB = {21 + i: ch for i, ch in enumerate("EASTNORTHEAST")}
CRIB.update({63 + i: ch for i, ch in enumerate("BERLINCLOCK")})
POS = np.array(sorted(CRIB))
N = 97
TABLES = {"AZ": (AZ, AZ), "KA": (KA, KA), "KA>AZ": (KA, AZ), "AZ>KA": (AZ, KA)}
FORMS = {"Vig": lambda c, p: (c - p) % 26, "Beau": lambda c, p: (c + p) % 26, "VBeau": lambda c, p: (p - c) % 26}
KEYS = {(tn, fn): np.array([g(CA.index(K4[i]), PA.index(CRIB[i])) for i in POS])
        for (tn, (PA, CA)), (fn, g) in itertools.product(TABLES.items(), FORMS.items())}

layouts = []
for w in range(2, 9):
    H = -(-N // w)
    for order in itertools.permutations(range(w)):
        seq = [r * w + c for c in order for r in range(H) if r * w + c < N]
        j = np.empty(N, dtype=np.int64); j[np.array(seq)] = np.arange(N)       # j[i] = new index of i
        layouts.append(j[POS])
        inv = np.array(seq, dtype=np.int64)                                      # inverse layout
        layouts.append(inv[POS])
J = np.array(layouts)                      # (M, 24)
print(f"layouts: {len(J):,}", flush=True)
iu = np.triu_indices(24, 1)
hits = []
for L in range(1, 31):
    S = J % L                              # slots (M, 24)
    same = S[:, iu[0]] == S[:, iu[1]]      # (M, 276) pairs sharing a slot
    checks = 24 - np.array([len(np.unique(row)) for row in S[:2000]]).min()  # just for info
    nchk = same.sum(axis=1)                # rough number of equal-slot pairs
    for v, k in KEYS.items():
        diff = k[iu[0]] != k[iu[1]]        # pairs that must NOT share a slot
        bad = (same & diff[None, :]).any(axis=1)
        good = np.nonzero(~bad & (nchk >= 6))[0]
        for g in good[:3]:
            hits.append((L, v, int(g), int(nchk[g])))
print("consistent (>= 6 equal-slot pairs):", hits[:10] if hits else "NONE", f"({len(hits)})")
