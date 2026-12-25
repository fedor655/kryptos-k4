# -*- coding: utf-8 -*-
"""Robustness to 1-2 miscarved letters inside the crib zone: drop any 1 or 2 of the 24 crib positions and
re-run the exact periodic tests (12 standard tableaux, L 1..40) and Quagmire I/II with one arbitrary alphabet.
Reports settings that become consistent with many remaining checks, against the chance expectation."""
import itertools
import string

import k4_q12_arbitrary as Q12
from kryptos_text import K4

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
CRIB = Q12.CRIB
ALL = sorted(CRIB)
TABLES = {"AZ": (AZ, AZ), "KA": (KA, KA), "KA>AZ": (KA, AZ), "AZ>KA": (AZ, KA)}
FORMS = {"Vig": lambda c, p: (c - p) % 26, "Beau": lambda c, p: (c + p) % 26, "VBeau": lambda c, p: (p - c) % 26}
KEYS = {(tn, fn): {i: g(CA.index(K4[i]), PA.index(CRIB[i])) for i in ALL}
        for (tn, (PA, CA)), (fn, g) in itertools.product(TABLES.items(), FORMS.items())}

for ndrop in (1, 2):
    hits, expected, n = [], 0.0, 0
    for drop in itertools.combinations(ALL, ndrop):
        pos = [i for i in ALL if i not in drop]
        for L in range(1, 41):
            slots = {}
            for i in pos:
                slots.setdefault(i % L, []).append(i)
            ch = sum(len(v) - 1 for v in slots.values())
            for v, keys in KEYS.items():
                n += 1; expected += 26.0 ** -ch
                if ch >= 4 and all(len({keys[i] for i in grp}) == 1 for grp in slots.values()):
                    hits.append((ch, L, v, drop))
    hits.sort(reverse=True)
    print(f"periodic, {ndrop} miscarved crib letter(s): {n:,} settings, chance expectation {expected:.1f} "
          f"(mostly 0-check settings); consistent with >=4 checks: {hits[:6] if hits else 'NONE'}")

hits = []
for drop in ALL:
    Q12.POS = [i for i in ALL if i != drop]
    for tn, T in (("AZ", AZ), ("KA", KA)):
        for side in ("Q1", "Q2"):
            for L in range(1, 41):
                E, lt = Q12.edges_for(K4, side, T, lambda i, L=L: (("S", i % L), 0))
                if Q12.consistent(E, lt):
                    chk = Q12.checks(E, lt)
                    if chk >= 2:
                        hits.append((chk, L, tn, side, drop))
Q12.POS = ALL
hits.sort(reverse=True)
print(f"Quagmire I/II one arbitrary alphabet, 1 miscarved crib letter: consistent with >=2 cycle checks: "
      f"{hits[:8] if hits else 'NONE'}")
