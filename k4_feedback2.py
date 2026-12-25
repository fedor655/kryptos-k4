# -*- coding: utf-8 -*-
"""'The key is the algorithm': key letter = linear combination of TWO earlier letters (ciphertext and/or plaintext,
lags 1..15) + optional position term + constant, mod 26.  12 standard tableaux; letters numbered in AZ or KA.
Exact: linear system mod 2 and mod 13; only systems with >= 4 surplus equations are informative."""
import itertools
import string

from kryptos_text import K4
from k4_surface import solvable_mod_prime

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
CRIB = {21 + i: ch for i, ch in enumerate("EASTNORTHEAST")}
CRIB.update({63 + i: ch for i, ch in enumerate("BERLINCLOCK")})
POS = sorted(CRIB)
TABLES = {"AZ": (AZ, AZ), "KA": (KA, KA), "KA>AZ": (KA, AZ), "AZ>KA": (AZ, KA)}
FORMS = {"Vig": lambda c, p: (c - p) % 26, "Beau": lambda c, p: (c + p) % 26, "VBeau": lambda c, p: (p - c) % 26}
TERMS = [(src, l) for src in ("c", "p") for l in range(1, 16)]

tested = informative = 0
hits = []
for (tn, (PA, CA)), (fn, g) in itertools.product(TABLES.items(), FORMS.items()):
    keys = {i: g(CA.index(K4[i]), PA.index(CRIB[i])) for i in POS}
    for X, xn in ((AZ, "AZ"), (KA, "KA")):
        for t1, t2 in itertools.combinations(TERMS, 2):
            for with_pos in (False, True):
                rows, rhs = [], []
                for i in POS:
                    vals = []
                    for src, l in (t1, t2):
                        j = i - l
                        if src == "c":
                            vals.append(X.index(K4[j]) if j >= 0 else None)
                        else:
                            vals.append(X.index(CRIB[j]) if j in CRIB else None)
                    if None in vals:
                        continue
                    rows.append(vals + ([i] if with_pos else []) + [1])
                    rhs.append(keys[i])
                unknowns = 3 + with_pos
                tested += 1
                if len(rows) - unknowns < 4:
                    continue
                informative += 1
                if solvable_mod_prime(rows, rhs, 2) and solvable_mod_prime(rows, rhs, 13):
                    hits.append((len(rows) - unknowns, tn, fn, xn, t1, t2, with_pos))
hits.sort(reverse=True)
print(f"systems: {tested:,}, informative (>= 4 surplus equations): {informative:,}")
print("consistent:", hits[:10] if hits else "NONE")
