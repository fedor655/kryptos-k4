# -*- coding: utf-8 -*-
"""Keyword-keyed columnar transposition (single and DOUBLE, any width) x periodic
Vigenere/Beaufort/VarBeaufort (AZ/KA), period 1..12, both orders, both directions.

usage: python k4_keyed.py [control]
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

KEYWORDS = """KRYPTOS PALIMPSEST ABSCISSA BERLIN CLOCK BERLINCLOCK EAST NORTHEAST
EASTNORTHEAST SANBORN SCHEIDT LANGLEY WEBSTER SHADOW LUCID IQLUSION ILLUSION UNDERGRUUND
DESPARATLY LAYERTWO URANIA WELTZEITUHR MENGENLEHREUHR ALEXANDERPLATZ CHECKPOINTCHARLIE
BERLINWALL EGYPT CARTER TUTANKHAMUN HOWARDCARTER COMPASS LODESTONE MAGNETIC DIGETAL
INTERPRETATIT VIRTUALLY INVISIBLE POSITION MASK MASKING ENIGMA ANTIPODES OBELISK QUARTZ
PETRIFIED WHIRLPOOL MORSE WORLDCLOCK SUNDIAL LATITUDE LONGITUDE SECRET MESSAGE PYRAMID
CIA KGB STASI""".split()


def dedupe(w):
    out = ""
    for ch in w:
        if ch not in out:
            out += ch
    return out


def keyed_src(n, kw, alpha):
    w = len(kw)
    order = sorted(range(w), key=lambda i: (alpha.index(kw[i]), i))
    return np.array([r * w + c for c in order for r in range(-(-n // w)) if r * w + c < n])


singles = {}
for kw in KEYWORDS:
    for k in {kw, dedupe(kw)}:
        if len(k) < 2:
            continue
        for an, A in ALPHAS.items():
            src = keyed_src(N, k, A)
            singles.setdefault(tuple(src), (k, an))
single_list = [(v, np.array(s)) for s, v in singles.items()]
perms = [(("single",) + v, s) for v, s in single_list]
for v1, s1 in single_list:
    for v2, s2 in single_list:
        perms.append((("double",) + v1 + v2, s1[s2]))
names = [p[0] for p in perms]
SRC = np.stack([p[1] for p in perms])
INV = np.argsort(SRC, axis=1)
assert all(sorted(r) == list(range(N)) for r in SRC[:: max(1, len(SRC) // 500)])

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
    return "".join(A[{"Vigenere": A.index(ch) + A.index(key[i % len(key)]),
                      "Beaufort": A.index(key[i % len(key)]) - A.index(ch),
                      "VarBeaufort": A.index(ch) - A.index(key[i % len(key)])}[m] % 26]
                   for i, ch in enumerate(text))


def apply(text, idx, dname):
    if dname == "T":
        return "".join(text[i] for i in SRC[idx])
    out = [None] * N
    for j, i in enumerate(SRC[idx]):
        out[i] = text[j]
    return "".join(out)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "control":
        rnd = random.Random(3)
        pt = list(("ANOTHERPLANTEDCONTROLMESSAGEUSEDONLYTOVERIFYTHATTHEDOUBLETRANSPOSITION"
                   "SEARCHWORKSASINTENDEDOKAY" * 2)[:N])
        for s, wd in CRIBS:
            pt[s:s + len(wd)] = wd
        pt = "".join(pt)
        for case, dname, an, m, key in (("C=Sub(T(P))", "T", "KA", "Vigenere", "ABSCISSA"),
                                        ("C=T(Sub(P))", "T^-1", "AZ", "VarBeaufort", "KRYPTOS")):
            idx = rnd.randrange(len(single_list), len(SRC))      # a double transposition
            ct = (substitute(apply(pt, idx, dname), key, an, m) if case == "C=Sub(T(P))"
                  else apply(substitute(pt, key, an, m), idx, dname))
            hits, _ = search(ct)
            target = (names[idx], dname, case, an, m, len(key))
            print(f"planted {target} -> found: {target in hits}  ({len(hits)} consistent)")
    else:
        hits, n_cfg = search(K4)
        print(f"keyed transpositions: {len(single_list)} single + {len(single_list) ** 2:,} double")
        print(f"configurations tested: {n_cfg:,}")
        print("consistent with all 24 crib letters:", hits[:20] if hits else "NONE")
