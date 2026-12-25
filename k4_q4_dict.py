# -*- coding: utf-8 -*-
"""Kryptos K4 - Quagmire IV with ANY PAIR of keyword-mixed alphabets (60k-word vocabulary,
plus KA and AZ), ANY period 1..26, Vigenere and Beaufort forms - exact and fast.

Within one key slot, C(c_i) - P(p_i) is constant, so for crib pairs (i, j) in the same slot:
  Vigenere form:  C(c_i) - C(c_j) = P(p_i) - P(p_j)
  Beaufort form:  C(c_i) - C(c_j) = P(p_j) - P(p_i)
Each alphabet gets a signature (the differences over the slot pairs) in its P role and C role;
consistent (P, C) pairs are found by hashing signatures - no N^2 loop.
"""
import os
import string
from collections import defaultdict

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
K4 = ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSS"
      "EKZZWATJKLUDIAWINFBNYPVTTMZFPKWGDKZXTJCDIGKU"
      "HUAUEKCAR")
CRIB = {21 + i: ch for i, ch in enumerate("EASTNORTHEAST")}
CRIB.update({63 + i: ch for i, ch in enumerate("BERLINCLOCK")})
POS = sorted(CRIB)


def keyed(w):
    out = ""
    for ch in w + AZ:
        if ch not in out:
            out += ch
    return out


def vocabulary():
    words = []
    vf = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vocab.txt")
    for ln in open(vf, encoding="utf-8"):
        w = ln.split("\t")[0]
        if len(w) >= 3 and w.isalpha():
            words.append(w)
    extra = """KRYPTOS PALIMPSEST ABSCISSA BERLIN CLOCK BERLINCLOCK EASTNORTHEAST SANBORN SCHEIDT LANGLEY
    WEBSTER SHADOW LUCID IQLUSION UNDERGRUUND DESPARATLY LAYERTWO WELTZEITUHR URANIA EGYPT CARTER
    COMPASS LODESTONE MAGNETIC DIGETAL VIRTUALLY INVISIBLE POSITION MASKING ENIGMA ANTIPODES MESSAGE
    DELIVERY ALEXANDERPLATZ CHECKPOINT CHARLIE WALL FREEDOM KOMITET""".split()
    return list(dict.fromkeys(extra + words))


if __name__ == "__main__":
    words = vocabulary()
    alphas = {}
    for w in words:
        alphas.setdefault(keyed(w), w)
    alphas.setdefault(KA, "KA")
    alphas.setdefault(AZ, "AZ")
    alist = list(alphas.items())
    print(f"distinct keyword alphabets: {len(alist):,}")
    idx = [{ch: i for i, ch in enumerate(a)} for a, _ in alist]
    hits = []
    for p in range(1, 27):
        first, pairs = {}, []
        for k, i in enumerate(POS):
            r = i % p
            if r in first:
                pairs.append((first[r], k))
            else:
                first[r] = k
        if len(pairs) < 6:
            continue
        pc = [(POS[a], POS[b]) for a, b in pairs]
        for form in ("Vig", "Beau"):
            table = defaultdict(list)
            for n, ix in enumerate(idx):          # P-role signatures
                sig = tuple(((ix[CRIB[i]] - ix[CRIB[j]]) * (1 if form == "Vig" else -1)) % 26 for i, j in pc)
                table[sig].append(n)
            for n, ix in enumerate(idx):          # C-role signatures
                sig = tuple((ix[K4[i]] - ix[K4[j]]) % 26 for i, j in pc)
                for m in table.get(sig, ()):
                    hits.append((p, form, len(pairs), alist[m][1], alist[n][1]))
        print(f"period {p:2d} ({len(pairs)} checks): cumulative consistent pairs {len(hits)}", flush=True)
    print("\nconsistent (P-keyword, C-keyword) pairs:", hits[:30] if hits else "NONE")
