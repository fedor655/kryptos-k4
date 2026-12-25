# -*- coding: utf-8 -*-
"""Kryptos K4 - hand-style mask generators, tested exactly.

A. Per-slot progressive key: k_i = c_r + d_r * floor((i+o)/p), r = (i+o) mod p  (each keyword
   slot has its own step, e.g. 'add the keyword again on every pass'), p <= 11, any offset o.
B. Ciphertext feedback (CFB-like): k_i -/+ f(c_(i-L)) is periodic with period q (q = 1..26), L = 1..60.
C. Plaintext feedback: same with p_(i-L) (only where i-L is a crib position).
"""
import itertools
import string

import k4_lfsr as LF

AZ, KA = LF.AZ, LF.KA
K4, CRIB, POS, VARIANTS = LF.K4, LF.CRIB, LF.POS, LF.VARIANTS

# ---------------------------------------------------------------- A
hits, n = [], 0
for p in range(2, 12):
    for o in range(p):
        for vn, ks in VARIANTS:
            n += 1
            ok, checks = True, 0
            for r in range(p):
                idx = [j for j, i in enumerate(POS) if (i + o) % p == r]
                if len(idx) < 3:
                    continue
                rows = [[1, (POS[j] + o) // p] for j in idx]
                rhs = [ks[j] for j in idx]
                c2, r2 = LF.solve_mod(rows, rhs, 2)
                c13, r13 = LF.solve_mod(rows, rhs, 13)
                checks += len(idx) - max(r2, r13)
                if not (c2 and c13):
                    ok = False
                    break
            if ok and checks >= 4:
                hits.append((p, o, vn, checks))
print(f"A. per-slot progressive keys: {n:,} systems; consistent with >= 4 checks: {hits or 'NONE'}")

# ---------------------------------------------------------------- B, C
def periodic_ok(entries, q):
    seen, checks = {}, 0
    for pos, v in entries:
        if (pos % q) in seen:
            checks += 1
            if seen[pos % q] != v:
                return False, checks
        else:
            seen[pos % q] = v
    return True, checks


for name, src in (("B. ciphertext feedback", lambda j: K4[j] if 0 <= j < 97 else None),
                  ("C. plaintext feedback", lambda j: CRIB.get(j))):
    hits, n = [], 0
    for L in range(1, 61):
        for vn, ks in VARIANTS:
            for N in (AZ, KA):
                for sign in (1, -1):
                    ent = []
                    for j, i in enumerate(POS):
                        f = src(i - L)
                        if f is not None:
                            ent.append((i, (ks[j] - sign * N.index(f)) % 26))
                    for q in range(1, 27):
                        n += 1
                        ok, checks = periodic_ok(ent, q)
                        if ok and checks >= 5:
                            hits.append((L, vn, N[:2], sign, q, checks))
    print(f"{name}: {n:,} tests; consistent with >= 5 checks: {hits or 'NONE'}")
