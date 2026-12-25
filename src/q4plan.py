"""Derive the crib-constraint structure for Quagmire IV with period p: free shifts, shift constraints, components."""
import sys, random
from kdata import STD
def plan(CT, cribs, p):
    known = {}
    for s0, w in cribs.items():
        for j, ch in enumerate(w): known[s0 + j] = ch
    pos = sorted(known)
    # nodes: ('b', cipher letter) and ('a', plain letter); value forms: vector over shifts s_1..s_{p-1} plus const
    parent = {}; off = {}
    def zero(): return [0] * p        # index 0 = constant, 1..p-1 = shift coefficients
    def add(u, v, k=1): return [(x + k * y) % 26 for x, y in zip(u, v)]
    def find(x):
        if x not in parent: parent[x] = x; off[x] = zero()
        o = zero(); 
        while parent[x] != x:
            o = add(o, off[x]); x = parent[x]
        return x, o          # value(x_orig) = value(root) + o
    cons = []
    for i in pos:
        r = i % p
        bn, an = ("b", CT[i]), ("a", known[i])
        # b - a = s_r   ->  value(b) = value(a) + s_r
        sr = zero()
        if r > 0: sr[r] = 1
        rb, ob = find(bn); ra, oa = find(an)
        if rb == ra:
            # ob - oa - sr == 0
            c = add(add(ob, oa, -1), sr, -1)
            if any(c): cons.append(c)
        else:
            # value(rb) + ob = value(ra) + oa + sr  -> value(rb) = value(ra) + (oa + sr - ob)
            parent[rb] = ra; off[rb] = add(add(oa, sr), ob, -1)
    nodes = sorted(parent)
    comp = {}; forms = {}
    for x in nodes:
        r, o = find(x); comp[x] = r; forms[x] = o
    roots = sorted(set(comp.values()))
    return dict(known=known, pos=pos, nodes=nodes, comp=comp, forms=forms, roots=roots, cons=cons)
if __name__ == "__main__":
    from kdata import K4, CRIBS
    P = plan(K4, CRIBS, 8)
    print("components:", len(P["roots"]), "shift constraints:", P["cons"])
    for x in P["nodes"]: print(x, "root", P["comp"][x], "form", P["forms"][x])
    # sample pass rate of injectivity
    random.seed(0); ok = 0; N = 200000
    for _ in range(N):
        s = [1] + [random.randrange(26) for _ in range(7)]
        if any(sum(c[k] * s[k] for k in range(8)) % 26 for c in P["cons"]): continue
        ro = {r: random.randrange(26) for r in P["roots"]}
        vals = {x: (ro[P["comp"][x]] + sum(P["forms"][x][k] * s[k] for k in range(8))) % 26 for x in P["nodes"]}
        b = [v for (t, _), v in vals.items() if t == "b"]; a = [v for (t, _), v in vals.items() if t == "a"]
        ok += len(set(b)) == len(b) and len(set(a)) == len(a)
    print("random-parameter pass rate incl. shift constraints:", ok / N)
