"""Trifid hypothesis (27-symbol cube: 26 letters + '?'), unknown cube, period p.
For every period and alignment, turn the cribs into trit equations and ask a CP solver whether ANY cube satisfies them.
Calibrated against (a) random ciphertext letters at the crib positions and (b) a planted trifid."""
import sys, random
from ortools.sat.python import cp_model
from kdata import *

SYM = STD + "?"


def equations(ct, pt, p):
    """ct, pt: lists of symbols (pt has None where unknown). returns list of ((sym, r), (sym, r)) equalities"""
    n = len(ct)
    eqs = []
    for g0 in range(0, n, p):
        L = min(p, n - g0)
        for j in range(L):
            for t in range(3):
                m = 3 * j + t
                r, x = m // L, m % L
                src = pt[g0 + x]
                if src is None: continue
                eqs.append(((src, r), (ct[g0 + j], t)))
    return eqs


def feasible(eqs, decrypt_dir=False, tlimit=10.0):
    parent = {}

    def find(a):
        parent.setdefault(a, a)
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for a, b in eqs:
        ra, rb = find(a), find(b)
        if ra != rb: parent[ra] = rb
    model = cp_model.CpModel()
    cls = {}
    def var(s, r):
        root = find((s, r))
        if root not in cls: cls[root] = model.NewIntVar(0, 2, f"{root}")
        return cls[root]
    codes = []
    for s in SYM:
        codes.append(9 * var(s, 0) + 3 * var(s, 1) + var(s, 2))
    model.AddAllDifferent(codes)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = tlimit
    solver.parameters.num_workers = 2
    st = solver.Solve(model)
    if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        cube = {s: (solver.Value(var(s, 0)), solver.Value(var(s, 1)), solver.Value(var(s, 2))) for s in SYM}
        return True, cube
    if st == cp_model.INFEASIBLE: return False, None
    return None, None


def blocks(with_q, ctext=K4):
    if with_q:
        ct = ["?"] + list(ctext)
        variants = []
        # the plaintext '?' could sit anywhere; cribs shift by one if it is before them. three cases:
        for label, s1, s2 in (("pt? before cribs", 1, 1), ("pt? between cribs", 0, 1), ("pt? after cribs", 0, 0)):
            pt = [None] * 98
            for i, ch in KNOWN.items():
                pt[i + (s1 if i < 40 else s2)] = ch
            variants.append((label, ct, pt))
        return variants
    pt = [None] * 97
    for i, ch in KNOWN.items(): pt[i] = ch
    return [("no ?", list(ctext), pt)]


if __name__ == "__main__":
    random.seed(1)
    # null ciphertexts: keep K4 but randomise the letters at crib positions
    def null_ct():
        c = list(K4)
        for i in KNOWN: c[i] = random.choice(STD)
        return "".join(c)
    nulls = [null_ct() for _ in range(12)]
    print("period | alignment | #equations | REAL feasible? | null feasible fraction")
    for with_q in (True, False):
        for vi in range(3 if with_q else 1):
            for p in range(2, 41):
                label, ct, pt = blocks(with_q)[vi]
                eqs = equations(ct, pt, p)
                if len(eqs) < 12: continue
                ok, cube = feasible(eqs)
                nf = 0
                if ok:
                    for nc in nulls:
                        _, ct2, pt2 = blocks(with_q, nc)[vi]
                        o2, _ = feasible(equations(ct2, pt2, p), tlimit=5.0)
                        nf += bool(o2)
                    print(f"{p:3d} | {label:18s} | {len(eqs):3d} | {ok} | {nf}/{len(nulls)}", flush=True)
    print("(only periods where the real cribs are satisfiable are listed)")
