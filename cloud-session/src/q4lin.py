"""Export a fully linear parametrisation of the crib-consistent Quagmire IV solutions (any period) for the annealer.
usage: q4lin.py OUT CIPHERTEXT PERIOD pos:WORD ..."""
import sys
from q4plan import plan
from kdata import STD
def export(out, CT, p, cribs):
    P = plan(CT, cribs, p)
    # eliminate shift constraints (unit pivots)
    cons = [c[:] for c in P["cons"]]
    expr = {}                      # shift k -> linear form over other shifts
    for c in cons:
        # substitute already eliminated shifts
        changed = True
        while changed:
            changed = False
            for k, e in expr.items():
                if c[k] % 26:
                    f = c[k]; c[k] = 0
                    c = [(x + f * y) % 26 for x, y in zip(c, e)]; changed = True
        piv = next((k for k in range(1, p) if c[k] % 2 == 1 and c[k] % 13 != 0), None)
        if piv is None:
            if any(c): raise SystemExit("constraint without unit pivot: " + str(c))
            continue
        inv = pow(c[piv], -1, 26)
        e = [(-inv * x) % 26 for x in c]; e[piv] = 0
        for k2 in list(expr):
            if expr[k2][piv] % 26:
                f = expr[k2][piv]; expr[k2][piv] = 0
                expr[k2] = [(x + f * y) % 26 for x, y in zip(expr[k2], e)]
        expr[piv] = e
    free = [k for k in range(1, p) if k not in expr]
    roots = P["roots"]
    size = {r: sum(1 for x in P["nodes"] if P["comp"][x] == r) for r in roots}
    order = sorted(roots, key=lambda r: -size[r]); cid = {r: k for k, r in enumerate(order)}
    L = len(free) + len(roots) - 1
    def shiftform(k):              # [const] + coefs over params
        v = [0] * (L + 1)
        if k == 0: return v
        if k in expr:
            e = expr[k]; v[0] = e[0]
            for j, fk in enumerate(free): v[1 + j] = e[fk] % 26
        else: v[1 + free.index(k)] = 1
        return v
    sf = [shiftform(k) for k in range(p)]
    def nodeform(x):
        f = P["forms"][x]; v = [0] * (L + 1); v[0] = f[0]
        for k in range(1, p):
            if f[k] % 26: v = [(a + f[k] * b) % 26 for a, b in zip(v, sf[k])]
        c = cid[P["comp"][x]]
        if c > 0: v[1 + len(free) + c - 1] = (v[1 + len(free) + c - 1] + 1) % 26
        return v
    bn = [x for x in P["nodes"] if x[0] == "b"]; an = [x for x in P["nodes"] if x[0] == "a"]
    rest = sorted([c for c in STD if c not in [x[1] for x in bn]], key=lambda c: -CT.count(c))
    with open(out, "w") as f:
        f.write(f"{len(CT)} {p} {L}\n{CT}\n{len(bn)} {len(an)}\n")
        for x in bn + an: f.write(x[1] + " " + " ".join(map(str, nodeform(x))) + "\n")
        for k in range(p): f.write(" ".join(map(str, sf[k])) + "\n")
        f.write("".join(rest) + "\n")
    return L, len(bn)
if __name__ == "__main__":
    cribs = {int(a.split(":")[0]): a.split(":")[1] for a in sys.argv[4:]}
    print("linear parameters, crib cipher letters:", export(sys.argv[1], sys.argv[2], int(sys.argv[3]), cribs))
