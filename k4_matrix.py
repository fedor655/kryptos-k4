# -*- coding: utf-8 -*-
"""Kryptos K4 - Sanborn's 'matrix system' + 'all the possible shifts':
key of each letter = row shift + column shift in a matrix, k = R[row] + C[col] (mod 26).
(a) the matrix is the sculpture's own line layout; (b) any grid width 2..48 and any start column.
Linear in R and C, solved exactly mod 2 and mod 13."""
import k4_lfsr as LF
from kryptos_text import LEFT

K4, POS, VARIANTS = LF.K4, LF.POS, LF.VARIANTS
rowcol = {}
idx = 0
for ln in range(24, 28):
    start = LEFT[24].index("?OBKR") + 1 if ln == 24 else 0
    for col in range(start, len(LEFT[ln])):
        rowcol[idx] = (ln, col)
        idx += 1


def test(rc, label):
    rows = sorted({rc[i][0] for i in POS})
    cols = sorted({rc[i][1] for i in POS})
    nvar = len(rows) + len(cols)
    out = []
    for vn, ks in VARIANTS:
        M = []
        for i in POS:
            v = [0] * nvar
            v[rows.index(rc[i][0])] = 1
            v[len(rows) + cols.index(rc[i][1])] = 1
            M.append(v)
        c2, r2 = LF.solve_mod(M, ks, 2)
        c13, r13 = LF.solve_mod(M, ks, 13)
        surplus = 24 - max(r2, r13)
        if c2 and c13 and surplus >= 3:
            out.append((label, vn, f"surplus {surplus}"))
    return out


hits = test(rowcol, "sculpture layout")
print("(a) sculpture line layout:", hits or "NONE")
hits = []
for w in range(2, 49):
    for s in range(w):
        rc = {i: ((i + s) // w, (i + s) % w) for i in range(97)}
        hits += test(rc, f"width {w} start {s}")
print("(b) any grid width 2..48, any start:", hits or "NONE")
