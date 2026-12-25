# -*- coding: utf-8 -*-
"""Two-alphabet Gromark filter for the 'clock' bases: base 5 (Berlin set-theory clock blocks) with
primers of length 6-8 and every rule d[n-L] +/- d[n-L+t]; base 12 with primers of length 6 (standard
rule).  Survivors are written for the annealing stage."""
import itertools
import sys
import time

from k4_gromark2 import consistent
from k4_gromark3 import expand

t0 = time.time()
out = open("gromark_clock_surv.txt", "w")
total = 0
jobs = [(5, L, t, s) for L in (6, 7, 8) for t in range(1, L) for s in (1, -1)] + [(12, 6, 1, 1)]
for base, L, t, s in jobs:
    cnt = 0
    for primer in itertools.product(range(base), repeat=L):
        if any(primer) and consistent(expand(primer, base, t, s)):
            cnt += 1
            out.write(f"{base};{L};{t};{s};{','.join(map(str, primer))}\n")
    total += cnt
    out.flush()
    print(f"base {base:2d} L {L} rule d[n-{L}] {'+' if s > 0 else '-'} d[n-{L - t}]: {base ** L:>9,} primers -> {cnt:4d}"
          f"  ({time.time() - t0:.0f}s)", flush=True)
print(f"TOTAL {total}")
