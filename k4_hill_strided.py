# -*- coding: utf-8 -*-
"""Hill cipher on COLUMNS of a matrix ("matrix system").  K4 written in rows of width w; a Hill block of size n
takes n letters spaced w apart (j, j+w, ..., j+(n-1)w) from rows grouped n at a time.  Note the two cribs are
exactly 42 apart: positions 21..31 (EASTNORTHEA) sit right above 63..73 (BERLINCLOCK) when w = 42, giving
11 fully known vertical pairs.  Every row of the Hill matrix is solved independently by brute force
(linear: 26^n options, affine: 26^(n+1)), letters numbered A-Z or KRYPTOS order.  A real Hill key must fit every
fully known block AND have an invertible matrix mod 26."""
import itertools
import string

import numpy as np

from kryptos_text import K4

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
CRIB = {s + i: ch for s, w in CRIBS for i, ch in enumerate(w)}


def blocks(n, w, start=0):
    """positions grouped into vertical Hill blocks; rows (of width w) taken n at a time, from row offset start"""
    out = []
    nrows = (97 + w - 1) // w
    for r0 in range(start, nrows, n):
        for c in range(w):
            b = [c + (r0 + t) * w for t in range(n)]
            if all(x < 97 for x in b):
                out.append(b)
    return out


def det_mod(M):
    return int(round(np.linalg.det(np.array(M, dtype=float)))) % 26


def gcd(a, b):
    while b:
        a, b = b, a % b
    return a


results = []
tested = 0
for n in (2, 3):
    for w in range(1, 97 // n + 1):
        for start in range(n):           # which row the grouping starts on (rows before it are left alone)
            bl = blocks(n, w, start)
            known = [b for b in bl if all(x in CRIB for x in b)]
            for nm, A in (("AZ", AZ), ("KA", KA)):
                P = np.array([[A.index(CRIB[x]) for x in b] for b in known]) if known else None
                C = np.array([[A.index(K4[x]) for x in b] for b in known]) if known else None
                for affine in (False, True):
                    need = n + (1 if affine else 0) + 1          # at least one equation beyond the unknowns per row
                    if len(known) < need:
                        continue
                    tested += 1
                    # all candidate rows (coefficients m_1..m_n [, b])
                    k = n + (1 if affine else 0)
                    cand = np.array(list(itertools.product(range(26), repeat=k)), dtype=np.int64)
                    X = P.T if not affine else np.vstack([P.T, np.ones((1, len(known)), dtype=np.int64)])
                    vals = (cand @ X) % 26                          # (options, nknown)
                    rows_ok = []
                    for r in range(n):
                        ok = np.all(vals == C[:, r][None, :], axis=1)
                        rows_ok.append(cand[ok])
                    if all(len(x) for x in rows_ok):
                        # any invertible combination?
                        found = None
                        for combo in itertools.product(*[x[:, :n] for x in rows_ok]):
                            if gcd(det_mod(combo), 26) == 1:
                                found = combo
                                break
                        results.append((n, w, start, nm, affine, len(known), [len(x) for x in rows_ok],
                                        found is not None))

print(f"configurations tested (n, w, row start, numbering, affine): {tested}")
hits = [r for r in results if r[-1]]
print(f"fitting with an invertible matrix: {len(hits)}")
for r in sorted(hits, key=lambda r: -r[5])[:20]:
    print(f"  n={r[0]} w={r[1]} start={r[2]} {r[3]} affine={r[4]} known blocks={r[5]} row options={r[6]}")
w42 = [r for r in results if r[1] in (40, 41, 42) and r[0] == 2]
print("w=40..42, n=2 (11 known vertical pairs):", w42 or "no matrix fits")
