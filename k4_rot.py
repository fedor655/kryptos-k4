# -*- coding: utf-8 -*-
"""K3-style rotational transposition (single and double grid rotation, every width 2..48)
combined with periodic Vigenere/Beaufort/VarBeaufort (AZ/KA), period 1..12, both orders.

usage: python k4_rot.py           # search K4
       python k4_rot.py control   # planted-key positive controls
"""
import random
import sys

import numpy as np

K4 = ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSS"
      "EKZZWATJKLUDIAWINFBNYPVTTMZFPKWGDKZXTJCDIGKU"
      "HUAUEKCAR")
N = len(K4)
AZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
ALPHAS = {"AZ": AZ, "KA": KA}
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
CRIB = {s + i: ch for s, w in CRIBS for i, ch in enumerate(w)}
POS = np.array(sorted(CRIB))
NC = len(POS)
IU0, IU1 = np.triu_indices(NC, 1)
PERIODS = range(1, 13)


def rot_src(n, w, cw):
    rows = -(-n // w)
    out = []
    cols = range(w) if cw else range(w - 1, -1, -1)
    for c in cols:
        rr = range(rows - 1, -1, -1) if cw else range(rows)
        out.extend(r * w + c for r in rr if r * w + c < n)
    return np.array(out)


singles = [((w, cw), rot_src(N, w, cw)) for w in range(2, 49) for cw in (True, False)]
perms = [(("single",) + s, src) for s, src in singles]
for s1, src1 in singles:
    for s2, src2 in singles:
        perms.append((("double",) + s1 + s2, src1[src2]))
names = [p[0] for p in perms]
SRC = np.stack([p[1] for p in perms])
INV = np.argsort(SRC, axis=1)
assert all(sorted(r) == list(range(N)) for r in SRC)

PAIRS_A = {}
for per in PERIODS:
    first, a_idx, b_idx = {}, [], []
    for k, pos in enumerate(POS):
        r = int(pos) % per
        if r in first:
            a_idx.append(first[r]); b_idx.append(k)
        else:
            first[r] = k
    PAIRS_A[per] = (np.array(a_idx), np.array(b_idx))
PTn = {an: np.array([A.index(CRIB[i]) for i in POS]) for an, A in ALPHAS.items()}


def search(ct):
    CTn = {an: np.array([A.index(ch) for ch in ct]) for an, A in ALPHAS.items()}
    hits, n_cfg = [], 0
    for dname, J in (("T", INV[:, POS]), ("T^-1", SRC[:, POS])):
        for an in ALPHAS:
            c, p = CTn[an][J], PTn[an][None, :]
            for m, S in (("Vigenere", (c - p) % 26), ("Beaufort", (c + p) % 26),
                         ("VarBeaufort", (p - c) % 26)):
                for per in PERIODS:
                    a_idx, b_idx = PAIRS_A[per]
                    Rm = J % per
                    okA = np.all(S[:, a_idx] == S[:, b_idx], axis=1)
                    okB = ~np.any((Rm[:, IU0] == Rm[:, IU1]) & (S[:, IU0] != S[:, IU1]), axis=1)
                    n_cfg += 2 * len(J)
                    for case, ok in (("C=T(Sub(P))", okA), ("C=Sub(T(P))", okB)):
                        hits += [(names[r], dname, case, an, m, per) for r in np.nonzero(ok)[0]]
    return hits, n_cfg


def substitute(text, key, an, m):
    A = ALPHAS[an]
    out = []
    for i, ch in enumerate(text):
        p, k = A.index(ch), A.index(key[i % len(key)])
        out.append(A[{"Vigenere": p + k, "Beaufort": k - p, "VarBeaufort": p - k}[m] % 26])
    return "".join(out)


def apply(text, idx, dname):
    if dname == "T":                       # out[j] = in[src[j]]
        return "".join(text[i] for i in SRC[idx])
    out = [None] * N                       # inverse
    for j, i in enumerate(SRC[idx]):
        out[i] = text[j]
    return "".join(out)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "control":
        rnd = random.Random(7)
        filler = ("PLANTEDCONTROLTEXTTHATSHOULDBEFOUNDBYTHESEARCHIFTHECODEISCORRECT"
                  "ANDTHENEGATIVERESULTISMEANINGFULATALL")
        pt = list(filler[:N])
        for s, wd in CRIBS:
            pt[s:s + len(wd)] = wd
        pt = "".join(pt)
        for case, dname, an, m, key in (("C=Sub(T(P))", "T", "KA", "Vigenere", "KRYPTOS"),
                                        ("C=T(Sub(P))", "T^-1", "AZ", "Beaufort", "ABSCISSA")):
            idx = rnd.randrange(len(SRC))
            if case == "C=Sub(T(P))":
                ct = substitute(apply(pt, idx, dname), key, an, m)
            else:
                ct = apply(substitute(pt, key, an, m), idx, dname)
            hits, _ = search(ct)
            target = (names[idx], dname, case, an, m, len(key))
            print(f"planted {target} -> found: {target in hits}  ({len(hits)} consistent)")
    else:
        hits, n_cfg = search(K4)
        print(f"rotation transpositions: {len(perms):,} (single + double, widths 2..48, CW/CCW)")
        print(f"configurations tested: {n_cfg:,}")
        print("consistent with all 24 crib letters:", hits[:20] if hits else "NONE")
