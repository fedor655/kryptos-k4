# -*- coding: utf-8 -*-
"""Kryptos K4 - thematic numbers as key material: Gronsfeld digits repeated, and as Gromark
primers (chain addition with lag = primer length), with known (AZ/KA) or unknown alphabets."""
import itertools
import string

import numpy as np

import k4_gromark as G

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
NUMBERS = {
    "K2 coordinates": "38576577844", "K2 coords (6.5 as 65)": "385765077844",
    "Berlin Wall fall 9.11.1989": "09111989", "1989-11-09": "19891109", "11/09/1989": "11091989",
    "Kryptos dedication 3.11.1990": "03111990", "1990-11-03": "19901103", "11/03/1990": "11031990",
    "Tut tomb opened 26.11.1922": "26111922", "1922-11-26": "19221126", "11/26/1922": "11261922",
    "Egypt 1986": "1986", "Berlin Wall 1961-1989": "19611989", "Wall built 13.8.1961": "13081961",
    "CIA founded 18.9.1947": "18091947", "Weltzeituhr 30.9.1969": "30091969",
    "John 8:32": "832", "pi": "31415926535", "97 letters": "97",
}
POS = G.POS
CT = G.CT
PT = G.PT
(cs_a, cs_b), (cd_a, cd_b) = G.bij_pairs(CT)
(ps_a, ps_b), (pd_a, pd_b) = G.bij_pairs(PT)


def streams(num):
    digits = [int(x) for x in num]
    rep = [digits[i % len(digits)] for i in range(97)]                 # Gronsfeld, repeated
    L = len(digits)
    ch = digits[:]
    for n in range(L, 97):
        ch.append((ch[n - L] + ch[n - L + 1]) % 10)                    # Gromark chain addition
    return {"repeated": np.array(rep)[POS], "chain": np.array(ch[:97])[POS]}


hits = []
for name, num in NUMBERS.items():
    for kind, d in streams(num).items():
        for kn, KN in (("AZ", AZ), ("KA", KA)):
            p = np.array([KN.index(x) for x in PT])
            c = np.array([KN.index(x) for x in CT])
            for form, V, side in (("CA[p+d]", (p + d) % 26, "c"), ("CA[p-d]", (p - d) % 26, "c"),
                                  ("CA[d-p]", (d - p) % 26, "c"), ("PA[c-d]", (c - d) % 26, "p"),
                                  ("PA[c+d]", (c + d) % 26, "p"), ("PA[d-c]", (d - c) % 26, "p")):
                if side == "c":
                    ok = np.all(V[cs_a] == V[cs_b]) and np.all(V[cd_a] != V[cd_b])
                else:
                    ok = np.all(V[ps_a] == V[ps_b]) and np.all(V[pd_a] != V[pd_b])
                if ok:
                    hits.append((name, kind, kn, form))
            for m, sh in (("Vig", (c - p) % 26), ("Beau", (c + p) % 26), ("VBeau", (p - c) % 26)):
                if np.all(sh == d):
                    hits.append((name, kind, kn, m, "known alphabets"))
print(f"{len(NUMBERS)} thematic numbers x (repeated | chain addition) x alphabets x forms: consistent: {hits or 'NONE'}")
