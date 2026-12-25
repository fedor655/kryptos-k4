# -*- coding: utf-8 -*-
"""Kryptos K4 - generalised autokey at ANY lag: key_i = f(c_{i+L}) or f(p_{i+L}) for an
arbitrary function f (any tableau naming), L = -60..60; and c_i = g(p_i, c_{i-1}) for an
arbitrary table g.  A hypothesis survives only if equal arguments always give equal keys."""
from k4_breadth3 import VARIANTS, POS, CRIB, K4

hits = []
for L in range(-60, 61):
    if L == 0:
        continue
    for what, src in (("cipher", lambda j: K4[j] if 0 <= j < 97 else None),
                      ("plain", lambda j: CRIB.get(j))):
        for vn, ks, _ in VARIANTS:
            seen, checks, ok = {}, 0, True
            for i in POS:
                f = src(i + L)
                if f is None:
                    continue
                if f in seen:
                    checks += 1
                    if seen[f] != ks[i]:
                        ok = False
                        break
                else:
                    seen[f] = ks[i]
            if ok and checks >= 4:
                hits.append((what, L, vn, checks))
print("key = f(letter at lag L), L = -60..60, >= 4 checks:", hits or "NONE")

# c_i = g(p_i, c_{i-1}) with an arbitrary table g: equal (p, c_prev) -> equal c
seen, checks, ok = {}, 0, True
for i in POS:
    k = (CRIB[i], K4[i - 1])
    if k in seen:
        checks += 1
        ok &= seen[k] == K4[i]
    seen[k] = K4[i]
print(f"c_i = g(p_i, c_(i-1)), arbitrary table: {checks} checks, consistent={ok} "
      f"({'untestable' if checks == 0 else ''})")
