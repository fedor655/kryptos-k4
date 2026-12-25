# -*- coding: utf-8 -*-
"""'Change the language base': letters -> base-3 digit triples (27-cell Trifid cube: 26 letters + 1 blank),
key added DIGIT-WISE mod 3 (group Z3^3, not Z26).  Cube order AZ or KA (+ blank at 26), forms c=p+k, c=k-p, c=p-k.
Tests: periodic key (exact, L 1..60), progressive key t_i = t0 + i*d (digitwise), English running key (key cells
read as letters, quadgram score of the two fragments vs random).  Also: is XOR of 5-bit codes plausible at all?"""
import itertools
import math
import string

import numpy as np

import ngram_big
from kryptos_text import K4

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
CRIB = {21 + i: ch for i, ch in enumerate("EASTNORTHEAST")}
CRIB.update({63 + i: ch for i, ch in enumerate("BERLINCLOCK")})
POS = sorted(CRIB)
Q = ngram_big.load()


def tri(n):
    return (n // 9, (n // 3) % 3, n % 3)


def untri(t):
    return t[0] * 9 + t[1] * 3 + t[2]


results = []
for cn, CUBE in (("AZ", AZ + "+"), ("KA", KA + "+")):
    phi = {ch: tri(i) for i, ch in enumerate(CUBE)}
    for form in ("c=p+k", "c=k-p", "c=p-k"):
        def key(c, p):
            a, b = phi[c], phi[p]
            if form == "c=p+k":
                return tuple((x - y) % 3 for x, y in zip(a, b))
            if form == "c=k-p":
                return tuple((x + y) % 3 for x, y in zip(a, b))
            return tuple((y - x) % 3 for x, y in zip(a, b))
        ks = {i: key(K4[i], CRIB[i]) for i in POS}
        # periodic
        alive = []
        for L in range(1, 61):
            slot, ok, ch = {}, True, 0
            for i in POS:
                s = i % L
                if s in slot:
                    ch += 1
                    ok &= slot[s] == ks[i]
                else:
                    slot[s] = ks[i]
            if ok and ch >= 3:
                alive.append((L, ch))
        # progressive (digitwise arithmetic progression): t_i = t0 + i*d
        prog = []
        for d in itertools.product(range(3), repeat=3):
            t0s = {tuple((ks[i][j] - i * d[j]) % 3 for j in range(3)) for i in POS}
            if len(t0s) == 1:
                prog.append(d)
        # running key: key cell as letter
        frag = "".join(CUBE[untri(ks[i])] for i in POS)
        f1, f2 = frag[:13], frag[13:]
        def qs(s):
            s = s.replace("+", "")
            idx = np.array([AZ.index(ch) for ch in s])
            return float(Q[((idx[:-3] * 26 + idx[1:-2]) * 26 + idx[2:-1]) * 26 + idx[3:]].sum()) / max(1, len(s) - 3)
        results.append((cn, form, alive, prog, f1, f2, round(qs(f1), 2), round(qs(f2), 2)))
for r in results:
    print(f"cube {r[0]} {r[1]}: periodic alive (L, checks>=3): {r[2] or 'none'}; progressive: {r[3] or 'none'}; "
          f"key fragments {r[4]} / {r[5]} (quadgram/letter {r[6]}, {r[7]}; English about -4.5, random about -8)")

# XOR of 5-bit codes: fraction of letter-code pairs whose XOR is again a letter code (AZ index 0..25)
pairs = sum(1 for a in range(26) for b in range(26) if (a ^ b) < 26) / 676
print(f"XOR (A=0..Z=25, 5 bits): only {pairs:.0%} of XORs of two letters are letters -> all 97 cipher letters "
      f"being letters by chance with a letter key: {pairs ** 97:.1e}")
