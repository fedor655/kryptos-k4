# -*- coding: utf-8 -*-
"""Periodic Gromark with an ARBITRARY cipher alphabet (ACA style: plain AZ, mixed cipher alphabet):
   b(c_i) = AZ(p_i) + g_i + K[i mod L]   (g = Gromark digits from a 5-digit primer, chain addition mod 10)
Union-find over cipher letters and key slots (k4_q12_arbitrary.consistent).  All 100,000 primers, L = 1..13,
digits added or subtracted."""
import itertools
import string
import time

import numpy as np

import k4_q12_arbitrary as Q12
from kryptos_text import K4

AZ = string.ascii_uppercase
POS = Q12.POS
prim = np.array(list(itertools.product(range(10), repeat=5)), dtype=np.int64)
G = np.zeros((len(prim), 97), dtype=np.int64); G[:, :5] = prim
for i in range(5, 97):
    G[:, i] = (G[:, i - 5] + G[:, i - 4]) % 10
t0, hits, n = time.time(), [], 0
for sgn in (1, -1):
    for L in range(1, 14):
        for pi in range(len(prim)):
            g = G[pi]
            E, lt = Q12.edges_for(K4, "Q2", AZ, lambda i: (("S", i % L), -sgn * int(g[i])))
            n += 1
            if Q12.consistent(E, lt):
                ch = Q12.checks(E, lt)
                if ch >= 3:
                    hits.append((sgn, L, "".join(map(str, prim[pi])), ch))
        print(f"sign {sgn:+d} L={L:2d}: {len(hits)} consistent so far ({time.time() - t0:.0f}s)", flush=True)
print(f"tested {n:,}; consistent with >= 3 cycle checks: {hits[:10] if hits else 'NONE'}")
