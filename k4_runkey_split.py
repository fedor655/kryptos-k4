# -*- coding: utf-8 -*-
"""Running key from sculpture texts, each crib with its OWN offset (robust to a dropped/extra letter between the
cribs, like the S omitted in K2).  Standard tableaux: exact letter equality over the crib (13 or 11 letters);
one arbitrary alphabet (Q1/Q2): the repeated-letter equalities inside the crib (+ distinctness)."""
import itertools
import string

import numpy as np

import k4_panel_overlay as PO
from kryptos_text import K4, LEFT, TABLEAU, MORSE

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
CRIBS = {"EASTNORTHEAST": 21, "BERLINCLOCK": 63}
TABLES = {"AZ": (AZ, AZ), "KA": (KA, KA), "KA>AZ": (KA, AZ), "AZ>KA": (AZ, KA)}
FORMS = {"Vig": lambda c, p: (c - p) % 26, "Beau": lambda c, p: (c + p) % 26, "VBeau": lambda c, p: (p - c) % 26}
srcs = {"K1": PO.K1, "K2": PO.k2p.replace("?", ""), "K3": PO.K3, "sculptureCT": "".join(LEFT).replace("?", ""),
        "tableau": "".join(TABLEAU), "morse": "".join(ch for ch in "".join(MORSE) if ch.isalpha()), "K4": K4}


def groups(letters):
    first, eq, reps = {}, [], []
    for j, ch in enumerate(letters):
        if ch in first:
            eq.append((first[ch], j))
        else:
            first[ch] = j; reps.append(j)
    return np.array(eq), np.array(reps)


hits_std, hits_arb, tested = [], [], 0
for word, start in CRIBS.items():
    pos = list(range(start, start + len(word)))
    P_L = list(word); C_L = [K4[i] for i in pos]
    EQ1, REP1 = groups(P_L); EQ2, REP2 = groups(C_L)
    std = {(tn, fn): np.array([g(CA.index(c), PA.index(p)) for p, c in zip(P_L, C_L)])
           for (tn, (PA, CA)), (fn, g) in itertools.product(TABLES.items(), FORMS.items())}
    for (sn, S), rev, (N, nn) in itertools.product(srcs.items(), (False, True), ((AZ, "AZ"), (KA, "KA"))):
        S2 = (S[::-1] if rev else S); S2 = S2 * (60 // len(S2) + 2)
        n = len(S)
        arr = np.array([N.index(ch) for ch in S2])
        K = arr[np.arange(n)[:, None] + np.arange(len(word))[None, :]]       # (offsets, len)
        tested += n
        for v, k in std.items():
            m = np.all(K == k[None, :], axis=1)
            for off in np.nonzero(m)[0]:
                hits_std.append((word, sn, rev, nn, v, int(off)))
        for T in (AZ, KA):
            Tc = np.array([T.index(c) for c in C_L]); Tp = np.array([T.index(p) for p in P_L])
            for sgn in (1, -1):
                for base, EQ, REP, side in (((Tc[None, :] - sgn * K) % 26, EQ1, REP1, "Q1"),
                                            ((Tp[None, :] + sgn * K) % 26, EQ2, REP2, "Q2")):
                    if len(EQ) == 0:
                        continue
                    m = np.all(base[:, EQ[:, 0]] == base[:, EQ[:, 1]], axis=1)
                    if m.any():
                        sub = np.sort(base[m][:, REP], axis=1)
                        good = np.nonzero(m)[0][np.all(sub[:, 1:] != sub[:, :-1], axis=1)]
                        for off in good:
                            hits_arb.append((word, sn, rev, nn, side, T[:2], sgn, int(off), len(EQ)))
print(f"offsets tested per crib: {tested:,}")
print("standard tableaux, exact match of a whole crib:", hits_std or "NONE")
print(f"one arbitrary alphabet (repeated-letter equalities): {len(hits_arb)} hits")
for h in hits_arb[:10]:
    print("  ", h)
