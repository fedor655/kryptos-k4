# -*- coding: utf-8 -*-
"""K4 as two separately enciphered messages (key restarts / different keys per part).
A crib then fixes p key letters for period p >= crib length: EASTNORTHEAST (13) fixes a period-13 key completely,
BERLINCLOCK (11) a period-11 key.  Decrypt every position whose key slot is known and score the NON-crib letters
with English quadgrams against random keys with the same slot pattern."""
import random
import string

import numpy as np

import ngram_big
from kryptos_text import K4

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
Q = ngram_big.load()
CRIBS = {"EASTNORTHEAST@21": (21, "EASTNORTHEAST"), "BERLINCLOCK@63": (63, "BERLINCLOCK")}
TABLES = {"AZ": (AZ, AZ), "KA": (KA, KA), "KA>AZ": (KA, AZ), "AZ>KA": (AZ, KA)}
# (key from c,p) and (plain from c,k)
FORMS = {"Vig": (lambda c, p: (c - p) % 26, lambda c, k: (c - k) % 26),
         "Beau": (lambda c, p: (c + p) % 26, lambda c, k: (k - c) % 26),
         "VBeau": (lambda c, p: (p - c) % 26, lambda c, k: (c + k) % 26)}


def score_runs(text, skip):
    s, n = 0.0, 0
    for j in range(len(text) - 3):
        w = text[j:j + 4]
        if "." in w or any(j + t in skip for t in range(4)):
            continue
        s += Q[((AZ.index(w[0]) * 26 + AZ.index(w[1])) * 26 + AZ.index(w[2])) * 26 + AZ.index(w[3])]
        n += 1
    return (s / n if n else float("nan")), n


rnd = random.Random(3)
rows = []
for cn, (start, word) in CRIBS.items():
    cpos = set(range(start, start + len(word)))
    for p in range(len(word), 27):
        for tn, (PA, CA) in TABLES.items():
            for fn, (kf, df) in FORMS.items():
                key = {}
                for t, ch in enumerate(word):
                    i = start + t
                    key[i % p] = kf(CA.index(K4[i]), PA.index(ch))
                pt = "".join(PA[df(CA.index(K4[j]), key[j % p])] if j % p in key else "." for j in range(97))
                sc, n = score_runs(pt, cpos)
                null = []
                for _ in range(200):
                    rk = {s: rnd.randrange(26) for s in key}
                    rp = "".join(PA[df(CA.index(K4[j]), rk[j % p])] if j % p in rk else "." for j in range(97))
                    null.append(score_runs(rp, cpos)[0])
                z = (sc - np.mean(null)) / np.std(null)
                rows.append((z, sc, n, cn, p, tn, fn, pt))
rows.sort(key=lambda r: -r[0])
print("English-likeness of non-crib letters (z vs random keys of the same pattern); top 12 of", len(rows))
for z, sc, n, cn, p, tn, fn, pt in rows[:12]:
    print(f"  z={z:+.2f}  {cn} period {p:2d} {tn:5s} {fn:5s} ({n} quadgrams): {pt}")
print("full decryptions for the exactly-determined periods (13 from EASTNORTHEAST, 11 from BERLINCLOCK):")
for z, sc, n, cn, p, tn, fn, pt in sorted(rows, key=lambda r: (r[3], r[5], r[6])):
    if p == len(CRIBS[cn][1]):
        print(f"  z={z:+.2f} {cn} {tn:5s} {fn:5s}: {pt}")
