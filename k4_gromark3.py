# -*- coding: utf-8 -*-
"""Two-alphabet Gromark filter, extended: more bases, longer primers, Vimark (base 26) and
generalised expansion rules d_n = d_(n-L) +/- d_(n-L+t) (mod B), t = 1..L-1."""
import itertools
import sys
import time

from k4_gromark2 import consistent


def expand(primer, base, t, sign, n=97):
    d = list(primer)
    L = len(primer)
    while len(d) < n:
        k = len(d)
        d.append((d[k - L] + sign * d[k - L + t]) % base)
    return d


CONFIGS = []
for base in (6, 7, 9, 11, 13, 16):
    for L in (4, 5):
        CONFIGS.append((base, L, 1, +1))
CONFIGS.append((10, 6, 1, +1))
CONFIGS.append((26, 3, 1, +1))
CONFIGS.append((26, 4, 1, +1))
for base in (8, 10, 12):
    for L in (4, 5):
        for t in range(1, L):
            for sign in (+1, -1):
                if (t, sign) != (1, +1):
                    CONFIGS.append((base, L, t, sign))

if __name__ == "__main__":
    t0 = time.time()
    total = 0
    for base, L, t, sign in CONFIGS:
        if base ** L > 1_100_000:
            continue
        surv = []
        for primer in itertools.product(range(base), repeat=L):
            if any(primer) and consistent(expand(primer, base, t, sign)):
                surv.append(",".join(map(str, primer)))
        total += len(surv)
        tag = f"b{base}_l{L}_t{t}_{'p' if sign > 0 else 'm'}"
        with open(f"gromark3_surv_{tag}.txt", "w") as f:
            f.write("\n".join(surv))
        print(f"base {base:2d} L {L} rule d[n-{L}] {'+' if sign > 0 else '-'} d[n-{L - t}]: "
              f"{base ** L - 1:9,d} primers -> {len(surv):5d} survive  ({time.time() - t0:.0f}s)", flush=True)
    print(f"TOTAL survivors: {total}")
