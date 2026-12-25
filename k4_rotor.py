# -*- coding: utf-8 -*-
"""Hebern-style single rotor (a mixed alphabet on a sliding strip): c = W(p + s_i) - s_i (mod 26), W arbitrary,
s_i = d * floor(i / m) (step d per m letters).  Letters numbered by AZ or KA.  Exact: the cribs must define a
partial PERMUTATION x -> y with x = p + s_i, y = c + s_i.  Also: rotor + fixed outer alphabets (entry/exit
permutations arbitrary) is a Quagmire-like generalisation -> tested as: W(p + s) - s with the plain side in KA
and cipher side in AZ etc.  Null: random ciphertexts."""
import itertools
import random
import string

from kryptos_text import K4

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
CRIB = {21 + i: ch for i, ch in enumerate("EASTNORTHEAST")}
CRIB.update({63 + i: ch for i, ch in enumerate("BERLINCLOCK")})
POS = sorted(CRIB)


def ok_rotor(ct, d, m, PN, CN):
    f, g, checks = {}, {}, 0
    for i in POS:
        s = d * (i // m)
        x = (PN.index(CRIB[i]) + s) % 26
        y = (CN.index(ct[i]) + s) % 26
        if x in f or y in g:
            checks += 1
            if f.get(x, y) != y or g.get(y, x) != x:
                return False, checks
        f[x] = y; g[y] = x
    return True, checks


def survey(ct):
    out = []
    for d in range(1, 26):
        for m in range(1, 8):
            for (pn, PN), (cn, CN) in itertools.product((("AZ", AZ), ("KA", KA)), repeat=2):
                for sign in (1, -1):
                    good, ch = ok_rotor(ct, sign * d, m, PN, CN)
                    if good and ch >= 3:
                        out.append((ch, sign * d, m, pn, cn))
    return out


res = survey(K4)
print("K4 single-rotor settings consistent with >= 3 checks:", sorted(res, reverse=True)[:10] or "NONE", f"({len(res)})")
rnd = random.Random(4)
null = [len(survey("".join(rnd.choice(AZ) if i in CRIB else K4[i] for i in range(97)))) for _ in range(40)]
print(f"random ciphertexts: consistent settings per text: mean {sum(null) / len(null):.2f}, max {max(null)}")
