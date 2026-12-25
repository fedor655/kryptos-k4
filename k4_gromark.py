# -*- coding: utf-8 -*-
"""Kryptos K4 - Gromark family (ACA classic hand cipher, 1969+).

Key digits: primer d_0..d_{L-1}, then chain addition d_n = (d_{n-L} + d_{n-L+1}) mod 10.
Encryption: c = CA[(PA.index(p) + d)]  (also Beaufort/variant forms).  CA may be an
UNKNOWN mixed alphabet: then the crib letters must map consistently (bijection test).
All primers of length 2..6 (1,111,100 primers) are tested exactly.
"""
import itertools
import string

import numpy as np

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
K4 = ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSS"
      "EKZZWATJKLUDIAWINFBNYPVTTMZFPKWGDKZXTJCDIGKU"
      "HUAUEKCAR")
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
CRIB = {s + i: ch for s, w in CRIBS for i, ch in enumerate(w)}
POS = np.array(sorted(CRIB))
CT = [K4[i] for i in POS]
PT = [CRIB[i] for i in POS]


def keystreams(L):
    primers = np.array(list(itertools.product(range(10), repeat=L)), dtype=np.int16)
    d = np.zeros((len(primers), 97), dtype=np.int16)
    d[:, :L] = primers
    for n in range(L, 97):
        d[:, n] = (d[:, n - L] + d[:, n - L + 1]) % 10
    return d[:, POS]


def bij_pairs(letters):
    same = [(a, b) for a, b in itertools.combinations(range(24), 2) if letters[a] == letters[b]]
    diff = [(a, b) for a, b in itertools.combinations(range(24), 2) if letters[a] != letters[b]]
    f = lambda pr: (np.array([x for x, _ in pr]), np.array([y for _, y in pr]))
    return f(same), f(diff)


(cs_a, cs_b), (cd_a, cd_b) = bij_pairs(CT)
(ps_a, ps_b), (pd_a, pd_b) = bij_pairs(PT)
hits, n = [], 0
for L in range(2, 7):
    D = keystreams(L)
    for kn, KN in (("AZ", AZ), ("KA", KA)):
        p_idx = np.array([KN.index(x) for x in PT])
        c_idx = np.array([KN.index(x) for x in CT])
        for form, V, unknown in (
                ("c=CA[p+d] (CA unknown)", (p_idx[None, :] + D) % 26, "cipher"),
                ("c=CA[p-d] (CA unknown)", (p_idx[None, :] - D) % 26, "cipher"),
                ("c=CA[d-p] (CA unknown)", (D - p_idx[None, :]) % 26, "cipher"),
                ("p=PA[c-d] (PA unknown)", (c_idx[None, :] - D) % 26, "plain"),
                ("p=PA[c+d] (PA unknown)", (c_idx[None, :] + D) % 26, "plain"),
                ("p=PA[d-c] (PA unknown)", (D - c_idx[None, :]) % 26, "plain")):
            if unknown == "cipher":
                ok = np.all(V[:, cs_a] == V[:, cs_b], axis=1) & np.all(V[:, cd_a] != V[:, cd_b], axis=1)
            else:
                ok = np.all(V[:, ps_a] == V[:, ps_b], axis=1) & np.all(V[:, pd_a] != V[:, pd_b], axis=1)
            n += len(ok)
            hits += [(L, kn, form, "".join(map(str, D[r, :0]))) for r in np.nonzero(ok)[0][:5]]
        # both alphabets known: shift must equal the digit exactly
        for m, sh in (("Vig", (c_idx - p_idx) % 26), ("Beau", (c_idx + p_idx) % 26), ("VBeau", (p_idx - c_idx) % 26)):
            ok = np.all(D == sh[None, :], axis=1)
            n += len(ok)
            hits += [(L, kn, m, "known alphabets") for r in np.nonzero(ok)[0][:5]]
    print(f"primer length {L}: {10 ** L:,} primers done", flush=True)
print(f"\n{n:,} (primer, alphabet, form) configurations; consistent: {hits or 'NONE'}")
