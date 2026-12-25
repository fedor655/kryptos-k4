# -*- coding: utf-8 -*-
"""Kryptos K4 - substitution with a running key, THEN the text cut into strips and rearranged
(Sanborn's 1990 'scrambled plaintext' strips).  Each crib word then has its own unknown key
offset, so each crib block is matched against every offset of every source independently.
A true running key gives 13/13 on EASTNORTHEAST and 11/11 on BERLINCLOCK."""
import math
import string

from kryptos_text import LEFT, TABLEAU, MORSE, K4
import k4_panel_overlay as PO

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
BLOCKS = {"EASTNORTHEAST": (21, "EASTNORTHEAST"), "BERLINCLOCK": (63, "BERLINCLOCK"),
          "EAST": (21, "EAST"), "NORTHEAST": (25, "NORTHEAST"), "BERLIN": (63, "BERLIN"), "CLOCK": (69, "CLOCK")}
KEYF = {"Vig": lambda c, p: (c - p) % 26, "Beau": lambda c, p: (c + p) % 26, "VBeau": lambda c, p: (p - c) % 26}
LAYOUTS = {"AZ": (AZ, AZ), "KA": (KA, KA), "KA>AZ": (KA, AZ), "AZ>KA": (AZ, KA)}
K2 = PO.k2p.replace("?", "")
SOURCES = {"K1": PO.K1, "K2": K2, "K3": PO.K3, "sculpture cipher": "".join(LEFT).replace("?", ""),
           "tableau": "".join(TABLEAU), "morse": MORSE}
SOURCES.update({k + " rev": v[::-1] for k, v in list(SOURCES.items())})

for bname in ("EASTNORTHEAST", "BERLINCLOCK"):
    s, w = BLOCKS[bname]
    best, trials = (0,), 0
    for ln, (PA, CA) in LAYOUTS.items():
        for m, g in KEYF.items():
            ks = [g(CA.index(K4[s + t]), PA.index(w[t])) for t in range(len(w))]
            for sn, S in SOURCES.items():
                for N in {AZ, PA, CA}:
                    Sidx = [N.index(ch) for ch in S]
                    L = len(S)
                    for o in range(L):
                        sc = sum(Sidx[(o + t) % L] == ks[t] for t in range(len(w)))
                        trials += 1
                        if sc > best[0]:
                            best = (sc, sn, o, ln, m, N[:2])
    n = len(w)
    q = 1 / 26
    p_ge = sum(math.comb(n, j) * q ** j * (1 - q) ** (n - j) for j in range(best[0], n + 1))
    print(f"{bname:14s}: {trials:,} trials, best {best[0]}/{n} {best[1:]}, chance expectation of >= {best[0]}: "
          f"{trials * p_ge:.2f}")
