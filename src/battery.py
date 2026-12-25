"""Cheap decisive tests on position-preserving models, all 12 tableau conventions."""
import itertools
import numpy as np
from baseline import *

P1 = {i: None for i in POS}


def consistent_classes(vals_by_pos, cls_of):
    seen = {}
    n = 0
    for i in POS:
        r = cls_of(i)
        if r in seen:
            n += 1
            if seen[r] != vals_by_pos[i]:
                return False, n
        else:
            seen[r] = vals_by_pos[i]
    return True, n


print("=== A. progressive key: k_i = a[(i+o)%p] + s*((i+o)//p)  and  k_i = a[i%p] + s*i ===")
for name, sh in MODELS.items():
    hits = []
    for p in range(1, 27):
        for o in range(p):
            for s in range(26):
                adj = {i: (sh[i] - s * ((i + o) // p)) % 26 for i in POS}
                ok, n = consistent_classes(adj, lambda i: (i + o) % p)
                if ok and n >= 4:
                    hits.append(("blk", p, o, s, n))
        for s in range(26):
            adj = {i: (sh[i] - s * i) % 26 for i in POS}
            ok, n = consistent_classes(adj, lambda i: i % p)
            if ok and n >= 4:
                hits.append(("lin", p, s, n))
    print(f"{name:22s} hits(with >=4 collisions tested): {hits}")

print("\n=== B1. ciphertext-autokey  k_i = s*idx(C[i-d]) + const ===")
for name, sh in MODELS.items():
    hits = []
    for an, al in ALPHAS.items():
        for d in range(1, 64):
            for s in (1, -1):
                vals = set()
                for i in POS:
                    if i - d < 0:
                        vals = None
                        break
                    vals.add((sh[i] - s * al.index(K4[i - d])) % 26)
                if vals is not None and len(vals) == 1:
                    hits.append((an, d, s))
    print(f"{name:22s} {hits}")

print("\n=== B2. generic feedback: k_i = a*k_{i-L} + b*p_{i-L} + c*c_{i-L} + e (mod 26), L=1..4 ===")
grid = np.arange(26, dtype=np.int16)
A, B, Cc, E = np.meshgrid(grid, grid, grid, grid, indexing="ij")
for name, sh in MODELS.items():
    pn = name.split("P=")[1].split(",")[0]
    cn = name.split("C=")[1]
    pa, ca = ALPHAS[pn], ALPHAS[cn]
    hits = []
    for L in range(1, 5):
        ok = np.ones(A.shape, dtype=bool)
        cnt = 0
        for i in POS:
            j = i - L
            if j in KNOWN:
                cnt += 1
                pred = (A * sh[j] + B * pa.index(KNOWN[j]) + Cc * ca.index(K4[j]) + E) % 26
                ok &= (pred == sh[i])
        sols = np.argwhere(ok)
        if len(sols):
            hits.append((L, cnt, len(sols), sols[:3].tolist()))
    print(f"{name:22s} {hits}")

print("\n=== C. unknown mono 'mask' + periodic additive key (difference-constraint test) ===")


def mask_periodic(side, ca_or_pa, variant_sign, p):
    """side='plain': C_idx - a[r] = sigma(P)  (mask on plaintext, cipher alphabet known)
       side='cipher': tau(C) = P_idx + a[r]   (mask on cipher side, plaintext alphabet known)
       returns True if consistent."""
    # group positions by the masked-side letter; within group known-side idx - sgn*a[r] must be equal
    # across groups must differ (injective)
    # solve difference constraints with union-find with offsets mod 26
    parent = list(range(p))
    off = [0] * p  # a[x] = a[root] + off[x]

    def find(x):
        o = 0
        while parent[x] != x:
            o = (o + off[x]) % 26
            x = parent[x]
        return x, o

    groups = {}
    for i in POS:
        if side == "plain":
            groups.setdefault(KNOWN[i], []).append((i % p, ca_or_pa.index(K4[i])))
        else:
            groups.setdefault(K4[i], []).append((i % p, ca_or_pa.index(KNOWN[i])))
    neq = 0
    for g in groups.values():
        r0, v0 = g[0]
        for r, v in g[1:]:
            # v0 - s*a[r0] == v - s*a[r]  => a[r] - a[r0] = s*(v - v0)
            dlt = (variant_sign * (v - v0)) % 26
            ra, oa = find(r0)
            rb, ob = find(r)
            neq += 1
            if ra == rb:
                if (ob - oa) % 26 != dlt:
                    return False, neq
            else:
                # a[r] = a[r0] + dlt ; a[r]=a[rb]+ob ; a[r0]=a[ra]+oa  => a[rb] = a[ra] + oa + dlt - ob
                parent[rb] = ra
                off[rb] = (oa + dlt - ob) % 26
    return True, neq


for side in ("plain", "cipher"):
    for an, al in ALPHAS.items():
        for sgn in (1, -1):
            ok_p = []
            for p in range(1, 27):
                ok, n = mask_periodic(side, al, sgn, p)
                if ok:
                    ok_p.append(p)
            print(f"mask on {side:6s} side, known alphabet {an:3s}, sign {sgn:+d}: consistent periods<=26: {ok_p}")

print("\n=== D. Hill cipher n=2,3,4 (row-wise exhaustive), numbering STD/KA, both directions, all block phases ===")


def hill_rows(n, pa, ca, phase, direction):
    # blocks start at indices ≡ phase mod n; need full known blocks
    blocks = []
    for b in range(-1, 97 // n + 1):
        idx = [b * n + phase + t for t in range(n)]
        if all(0 <= i < 97 and i in KNOWN for i in idx):
            blocks.append(idx)
    if len(blocks) < n:
        return None, len(blocks)
    X = np.array([[pa.index(KNOWN[i]) for i in blk] for blk in blocks])
    Y = np.array([[ca.index(K4[i]) for i in blk] for blk in blocks])
    if direction == "dec":
        X, Y = Y, X
    # each row r of matrix M: X @ M[r] = Y[:, r]
    rng = np.arange(26)
    cand = np.array(list(itertools.product(rng, repeat=n)))  # 26^n rows
    res = (cand @ X.T) % 26  # (26^n, nblocks)
    rows = []
    for r in range(n):
        m = np.all(res == Y[:, r], axis=1)
        rows.append(cand[m])
    return rows, len(blocks)


for n in (2, 3, 4):
    for (pn, pa), (cn, ca) in itertools.product(ALPHAS.items(), ALPHAS.items()):
        for phase in range(n):
            for direction in ("enc", "dec"):
                rows, nb = hill_rows(n, pa, ca, phase, direction)
                if rows is None:
                    continue
                counts = [len(r) for r in rows]
                if all(counts):
                    print(f"Hill n={n} P={pn} C={cn} phase={phase} {direction}: blocks={nb} row-solution counts={counts}  <-- CANDIDATE")
print("Hill done (only candidates printed).")
