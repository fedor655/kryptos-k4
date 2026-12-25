# -*- coding: utf-8 -*-
"""Kryptos K4 - simple periodic system + a few CARVING/ENCRYPTION MISTAKES.

Scheidt: 'since he's the one who had the chisel... there could be some changes'.  Sanborn made
errors in K1/K2.  For each tableau variant and period p, the minimum number of crib letters that
must be wrong for a periodic key to fit = sum over key slots of (letters in slot - most common
key value).  Compared with the same statistic for random ciphertexts (null distribution).
Also: periodic substitution with ANY alphabets (minimum number of letters to drop so that
equal plain <=> equal cipher within every slot)."""
import itertools
import random
import string
from collections import Counter

import k4_lfsr as LF

AZ, KA = LF.AZ, LF.KA
K4, CRIB, POS = LF.K4, LF.CRIB, LF.POS
KEYF = {"Vig": lambda c, p: (c - p) % 26, "Beau": lambda c, p: (c + p) % 26, "VBeau": lambda c, p: (p - c) % 26}
LAYOUTS = {"AZ": (AZ, AZ), "KA": (KA, KA), "KA>AZ": (KA, AZ), "AZ>KA": (AZ, KA)}


def min_errors(ct_at_pos, p):
    out = {}
    for ln, (PA, CA) in LAYOUTS.items():
        for m, g in KEYF.items():
            slots = {}
            for c, i in zip(ct_at_pos, POS):
                slots.setdefault(i % p, []).append(g(CA.index(c), PA.index(CRIB[i])))
            out[f"{ln}-{m}"] = sum(len(v) - Counter(v).most_common(1)[0][1] for v in slots.values())
    return out


def checks(p):
    return 24 - len({i % p for i in POS})


if __name__ == "__main__":
    real = [K4[i] for i in POS]
    R = random.Random(1)
    print(f"{'p':>3} {'checks':>6} {'K4 best (variant)':>26} {'null: mean best':>16} {'null 1% quantile':>17}")
    flagged = []
    for p in range(1, 31):
        ch = checks(p)
        if ch < 6:
            continue
        me = min_errors(real, p)
        best_v = min(me, key=me.get)
        null = []
        for _ in range(400):
            rnd_ct = [R.choice(AZ) for _ in POS]
            null.append(min(min_errors(rnd_ct, p).values()))
        null.sort()
        q01 = null[len(null) // 100]
        mean = sum(null) / len(null)
        mark = "  <-- below null 1%" if me[best_v] < q01 else ""
        if mark:
            flagged.append((p, best_v, me[best_v]))
        print(f"{p:>3} {ch:>6} {me[best_v]:>4} errors ({best_v:>10}) {mean:>12.1f} {q01:>12}{mark}")
    print("\nperiods where K4 needs fewer errors than 99% of random ciphertexts:", flagged or "NONE")
