# -*- coding: utf-8 -*-
"""English running key, complete over constant offsets: key letters at the cribs (13 + 11) under 12 tableaux x
indicator AZ/KA, shifted by s = 0..25 (a different 'zero row' of the table), read forwards or backwards,
scored with quadgrams; best K4 score vs the best over random ciphertexts with the same procedure."""
import itertools
import random
import string

import numpy as np

import ngram_big
from kryptos_text import K4

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
Q = ngram_big.load()
CRIB = {21 + i: ch for i, ch in enumerate("EASTNORTHEAST")}
CRIB.update({63 + i: ch for i, ch in enumerate("BERLINCLOCK")})
POS = sorted(CRIB)
TABLES = {"AZ": (AZ, AZ), "KA": (KA, KA), "KA>AZ": (KA, AZ), "AZ>KA": (AZ, KA)}
FORMS = {"Vig": lambda c, p: (c - p) % 26, "Beau": lambda c, p: (c + p) % 26, "VBeau": lambda c, p: (p - c) % 26}


def frag_score(letters):
    s = 0.0
    for fr in (letters[:13], letters[13:]):
        idx = np.array(fr)
        s += float(Q[((idx[:-3] * 26 + idx[1:-2]) * 26 + idx[2:-1]) * 26 + idx[3:]].sum())
    return s


def best(ct):
    out = (-1e9,)
    for (tn, (PA, CA)), (fn, g) in itertools.product(TABLES.items(), FORMS.items()):
        ks = [g(CA.index(ct[i]), PA.index(CRIB[i])) for i in POS]
        for N, nn in ((AZ, "AZ"), (KA, "KA")):
            for s in range(26):
                letters = [AZ.index(N[(k + s) % 26]) for k in ks]
                for rev in (False, True):
                    L = letters[:13][::-1] + letters[13:][::-1] if rev else letters
                    sc = frag_score(L)
                    if sc > out[0]:
                        out = (sc, tn, fn, nn, s, rev, "".join(AZ[x] for x in L))
    return out


b = best(K4)
print("K4 best:", b)
rnd = random.Random(8)
nulls = []
for _ in range(60):
    fake = "".join(rnd.choice(AZ) if i in CRIB else K4[i] for i in range(97))
    nulls.append(best(fake)[0])
eng = frag_score([AZ.index(c) for c in "THEWALLWASOPENANDTHECLOCK"[:24]])
print(f"random ciphertexts: best-of-procedure mean {np.mean(nulls):.1f} +- {np.std(nulls):.1f}, max {max(nulls):.1f}; "
      f"K4 {b[0]:.1f} (z {(b[0] - np.mean(nulls)) / np.std(nulls):+.2f}); real English fragments about {eng:.1f}")
