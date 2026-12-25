# -*- coding: utf-8 -*-
"""Hebern-style rotor WITH a fixed wiring on one side (both permutations arbitrary):
   exit wiring:  c = E( W(p + s_i) - s_i )      ->  E^-1(c) + s_i = W(p + s_i)
   entry wiring: c = W( E(p) + s_i ) - s_i      ->  W^-1(c + s_i) = E(p) + s_i
Union-find with potentials over {wiring nodes} U {rotor-contact nodes}; injectivity separately in each group.
s_i = d * floor(i/m), d = +-1..25, m = 1..7, letters numbered AZ or KA.  Null: random ciphertexts."""
import itertools
import random
import string

from kryptos_text import K4

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
CRIB = {21 + i: ch for i, ch in enumerate("EASTNORTHEAST")}
CRIB.update({63 + i: ch for i, ch in enumerate("BERLINCLOCK")})
POS = sorted(CRIB)


def consistent(edges, groups):
    par, pot = {}, {}

    def find(x):
        if x not in par:
            par[x] = x; pot[x] = 0
        off = 0
        while par[x] != x:
            off += pot[x]; x = par[x]
        return x, off % 26
    for u, v, d in edges:                       # val(u) - val(v) = d
        ru, ou = find(u); rv, ov = find(v)
        if ru == rv:
            if (ou - ov - d) % 26:
                return False
        else:
            par[ru] = rv; pot[ru] = (d - ou + ov) % 26
    for grp in groups:                          # injectivity inside each group (same component -> distinct)
        seen = {}
        for x in grp:
            r, o = find(x)
            if (r, o) in seen:
                return False
            seen[(r, o)] = x
    return True


def survey(ct):
    out = []
    for d, m, (pn, PN), (cn, CN), side in itertools.product(range(-25, 26), range(1, 8), (("AZ", AZ), ("KA", KA)),
                                                         (("AZ", AZ), ("KA", KA)), ("exit", "entry")):
        if d == 0:
            continue
        E, g1, g2 = [], set(), set()
        for i in POS:
            s = d * (i // m)
            p, c = PN.index(CRIB[i]), CN.index(ct[i])
            if side == "exit":      # u_c - W_x = -s,  x = p + s
                u, w = ("E", c), ("W", (p + s) % 26)
                E.append((u, w, (-s) % 26))
            else:                   # Winv_y - e_p = s,  y = c + s
                u, w = ("W", (c + s) % 26), ("E", p)
                E.append((u, w, s % 26))
            g1.add(u); g2.add(w)
        if consistent(E, [g1, g2]):
            out.append((d, m, pn, cn, side))
    return out


res = survey(K4)
rnd = random.Random(6)
null = [len(survey("".join(rnd.choice(AZ) if i in CRIB else K4[i] for i in range(97)))) for _ in range(20)]
print(f"K4: {len(res)} consistent rotor+wiring settings (of {50 * 7 * 4 * 2}); random ciphertexts: "
      f"mean {sum(null) / len(null):.1f}, min {min(null)}, max {max(null)}")
print("examples:", res[:8])
