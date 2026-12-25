# -*- coding: utf-8 -*-
"""Kryptos K4 - the 'closeness' lead: Quagmire III (one unknown mixed alphabet A, Vigenere form)
with a SMALL, position-varying key k_i in [-K, K]  (c = A[A^-1(p) + k]).

Step 1 (feasibility): every crib pair (p, c) must sit within cyclic distance K in A.
That is a cyclic-bandwidth problem on 26 letters; solved by annealing (0 violations = feasible).
"""
import math
import random
import string

AZ = string.ascii_uppercase
K4 = ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSS"
      "EKZZWATJKLUDIAWINFBNYPVTTMZFPKWGDKZXTJCDIGKU"
      "HUAUEKCAR")
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
CRIB = {s + i: ch for s, w in CRIBS for i, ch in enumerate(w)}
EDGES = sorted({tuple(sorted((CRIB[i], K4[i]))) for i in CRIB if CRIB[i] != K4[i]})


def violations(pos, K, edges=EDGES):
    v = 0
    for a, b in edges:
        d = abs(pos[a] - pos[b]) % 26
        d = min(d, 26 - d)
        if d > K:
            v += d - K
    return v


def feasible(K, tries=20, steps=60000, seed=0):
    R = random.Random(seed)
    best = None
    for t in range(tries):
        order = list(AZ)
        R.shuffle(order)
        pos = {ch: i for i, ch in enumerate(order)}
        cur = violations(pos, K)
        T0 = 3.0
        for s in range(steps):
            if cur == 0:
                break
            T = T0 * (0.01 / T0) ** (s / steps)
            a, b = R.sample(AZ, 2)
            pos[a], pos[b] = pos[b], pos[a]
            nv = violations(pos, K)
            if nv <= cur or R.random() < math.exp((cur - nv) / T):
                cur = nv
            else:
                pos[a], pos[b] = pos[b], pos[a]
        if best is None or cur < best[0]:
            best = (cur, "".join(sorted(AZ, key=lambda ch: pos[ch])))
        if cur == 0:
            break
    return best


if __name__ == "__main__":
    print(f"crib letter pairs (edges): {len(EDGES)}: {' '.join(a + b for a, b in EDGES)}")
    for K in (2, 3, 4, 5, 6):
        v, alpha = feasible(K)
        print(f"K = {K}: min violations {v}  {'FEASIBLE' if v == 0 else 'infeasible (best found)'}  alphabet {alpha}")
