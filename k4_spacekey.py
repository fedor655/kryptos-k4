# -*- coding: utf-8 -*-
"""Periodic key that also advanced on SPACES (spaces enciphered, then dropped from the carved text).
Key index of letter i = i + (number of dropped separators before it).  Word boundaries inside the cribs:
EAST|NORTH|EAST (after positions 24 and 29), BERLIN|CLOCK (after 68); any number of separators between the cribs
(free offset D mod L).  12 standard tableaux, periods 1..40.  Exact; chance level from the number of checks."""
import itertools
import string

from kryptos_text import K4

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
CRIB = {21 + i: ch for i, ch in enumerate("EASTNORTHEAST")}
CRIB.update({63 + i: ch for i, ch in enumerate("BERLINCLOCK")})
TABLES = {"AZ": (AZ, AZ), "KA": (KA, KA), "KA>AZ": (KA, AZ), "AZ>KA": (AZ, KA)}
FORMS = {"Vig": lambda c, p: (c - p) % 26, "Beau": lambda c, p: (c + p) % 26, "VBeau": lambda c, p: (p - c) % 26}
SEG1 = {"EASTNORTHEAST": [], "EAST|NORTHEAST": [24], "EASTNORTH|EAST": [29], "EAST|NORTH|EAST": [24, 29]}
SEG2 = {"BERLINCLOCK": [], "BERLIN|CLOCK": [68]}

results, tested = [], 0
for (tn, (PA, CA)), (fn, g) in itertools.product(TABLES.items(), FORMS.items()):
    k = {i: g(CA.index(K4[i]), PA.index(ch)) for i, ch in CRIB.items()}
    for (s1n, b1), (s2n, b2) in itertools.product(SEG1.items(), SEG2.items()):
        for L in range(1, 41):
            for D in range(L):
                idx = {}
                for i in CRIB:
                    if i < 40:
                        idx[i] = i + sum(1 for b in b1 if i > b)
                    else:
                        idx[i] = i + D + sum(1 for b in b2 if i > b)
                slots, ok, checks = {}, True, 0
                for i in sorted(CRIB):
                    s = idx[i] % L
                    if s in slots:
                        checks += 1
                        if slots[s] != k[i]:
                            ok = False
                            break
                    else:
                        slots[s] = k[i]
                tested += 1
                if ok and checks >= 3:
                    results.append((checks, tn, fn, s1n, s2n, L, D))
results.sort(reverse=True)
exp = {}
print(f"settings tested: {tested:,}")
print("consistent settings with >= 3 checks (chance per setting = 26^-checks):")
for r in results[:15]:
    print("  ", r)
print("total consistent with >=3 checks:", len(results))
