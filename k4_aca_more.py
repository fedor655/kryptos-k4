# -*- coding: utf-8 -*-
"""Two more ACA systems.
 (1) Ragbaby-26: shift of letter j (1-based) of word w = w + j (or variants: j only, w only), arbitrary mixed
     alphabet A on both sides (c = A[A^-1(p) + s]) or one side arbitrary + AZ/KA (Q1/Q2).  Word splits of the
     cribs: EAST|NORTH|EAST, EAST|NORTHEAST, EASTNORTHEAST; BERLIN|CLOCK, BERLINCLOCK; unknown word numbers.
 (2) Periodic Gromark: key = Gromark digit stream (base 10, primer length 5, chain addition) + periodic keyword
     shift (period 1..20), 12 standard tableaux.  Exact."""
import itertools
import string

import numpy as np

import k4_q12_arbitrary as Q12
from kryptos_text import K4

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
CRIB = Q12.CRIB
POS = sorted(CRIB)

# ---------- (1) Ragbaby-like ----------
SPLIT1 = {"EAST|NORTH|EAST": [4, 5, 4], "EAST|NORTHEAST": [4, 9], "EASTNORTHEAST": [13]}
SPLIT2 = {"BERLIN|CLOCK": [6, 5], "BERLINCLOCK": [11]}


def word_index(lengths, start):
    out, pos, w = {}, start, 0
    for L in lengths:
        for j in range(L):
            out[pos] = (w, j + 1); pos += 1
        w += 1
    return out


def q3_consistent(shifts):
    """same arbitrary alphabet both sides: A^-1(c) - A^-1(p) = s  -> union-find over letters"""
    E = [(("L", K4[i]), ("L", CRIB[i]), s % 26) for i, s in shifts.items()]
    letters = {u for u, _, _ in E} | {v for _, v, _ in E}
    return Q12.consistent(E, letters)


hits = []
for (n1, s1), (n2, s2) in itertools.product(SPLIT1.items(), SPLIT2.items()):
    w1, w2 = word_index(s1, 21), word_index(s2, 63)
    for rule in ("w+j", "j", "w", "w-j"):
        for W1 in range(0, 26):            # word number of the first crib word (mod 26)
            for W2 in range(0, 26):
                shifts = {}
                for i in POS:
                    w, j = (w1[i] if i in w1 else w2[i])
                    W = (W1 if i in w1 else W2) + w
                    shifts[i] = {"w+j": W + j, "j": j, "w": W, "w-j": W - j}[rule]
                if q3_consistent(shifts):
                    hits.append(("Q3-arbitrary", n1, n2, rule, W1, W2))
                for tn, T in (("AZ", AZ), ("KA", KA)):
                    for side in ("Q1", "Q2"):
                        E, lt = Q12.edges_for(K4, side, T, lambda i: ("G", shifts[i]))
                        if Q12.consistent(E, lt):
                            hits.append((side, tn, n1, n2, rule, W1, W2))
print("(1) Ragbaby-like word/letter shifts with arbitrary alphabet(s):", hits[:10] if hits else "NONE",
      f"({len(hits)} consistent)")

# ---------- (2) Periodic Gromark ----------
prim = np.array(list(itertools.product(range(10), repeat=5)), dtype=np.int64)
G = np.zeros((len(prim), 97), dtype=np.int64)
G[:, :5] = prim
for i in range(5, 97):
    G[:, i] = (G[:, i - 5] + G[:, i - 4]) % 10
TABLES = {"AZ": (AZ, AZ), "KA": (KA, KA), "KA>AZ": (KA, AZ), "AZ>KA": (AZ, KA)}
FORMS = {"Vig": lambda c, p: (c - p) % 26, "Beau": lambda c, p: (c + p) % 26, "VBeau": lambda c, p: (p - c) % 26}
P = np.array(POS)
found = []
for (tn, (PA, CA)), (fn, g) in itertools.product(TABLES.items(), FORMS.items()):
    k = np.array([g(CA.index(K4[i]), PA.index(CRIB[i])) for i in POS])
    for sign in (1, -1):
        R = (k[None, :] - sign * G[:, P]) % 26            # residual must be periodic
        for L in range(1, 21):
            ok = np.ones(len(prim), dtype=bool)
            first = {}
            for j, i in enumerate(POS):
                s = i % L
                if s in first:
                    ok &= R[:, j] == R[:, first[s]]
                else:
                    first[s] = j
            checks = len(POS) - len(first)
            if checks >= 4 and ok.any():
                for pi in np.nonzero(ok)[0][:3]:
                    found.append((tn, fn, sign, L, checks, "".join(map(str, prim[pi]))))
print("(2) Periodic Gromark (base 10, primer 5) + periodic shift 1..20, 12 tableaux:",
      found[:10] if found else "NONE", f"({len(found)} with >= 4 checks)")
