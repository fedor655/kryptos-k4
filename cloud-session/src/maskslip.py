"""Unknown plaintext-side mono table + periodic additive key on a known cipher alphabet (STD or KA),
allowing ONE crib position to be wrong (dropped).  Reports consistent (period, dropped position)."""
from kdata import *
POS = sorted(KNOWN)
def consistent(alpha, sgn, p, drop, side="plain"):
    parent = list(range(p)); off = [0]*p
    def find(x):
        o = 0
        while parent[x] != x:
            o = (o + off[x]) % 26; x = parent[x]
        return x, o
    groups = {}
    for i in POS:
        if i in drop: continue
        if side == "plain": groups.setdefault(KNOWN[i], []).append((i % p, alpha.index(K4[i])))
        else: groups.setdefault(K4[i], []).append((i % p, alpha.index(KNOWN[i])))
    red = 0
    for g in groups.values():
        r0, v0 = g[0]
        for r, v in g[1:]:
            d = (sgn * (v - v0)) % 26
            ra, oa = find(r0); rb, ob = find(r)
            if ra == rb:
                red += 1
                if (ob - oa) % 26 != d: return False, red
            else:
                parent[rb] = ra; off[rb] = (oa + d - ob) % 26
    return True, red
for side in ("plain", "cipher"):
    for an, al in (("STD", STD), ("KA", KA)):
        res = []
        for p in range(1, 13):
            for drop in [()] + [(i,) for i in POS]:
                ok, red = consistent(al, 1, p, set(drop), side)
                if ok and red >= 3: res.append((p, drop, red))
        print(f"mask on {side} side, other alphabet {an}: consistent (period, dropped, redundant checks passed): {res}")
