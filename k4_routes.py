# -*- coding: utf-8 -*-
"""Key read OFF THE SCULPTURE along a direction ("EAST NORTHEAST", "T IS YOUR POSITION"):
 (B) 2-D routes on a panel (cipher panel, tableau, both side by side), any start cell, steps dx,dy in -6..6,
     wrapping around rows/columns;   (A) flat reading with stride d (+-1..+-60) from any start.
Test: one ARBITRARY alphabet on one side (Quagmire I/II) + key = route letters (AZ or KA index, +/-) --
exact and vectorised (11 equalities + distinctness); this also covers the 12 standard tableaux."""
import string

import numpy as np

from kryptos_text import K4, LEFT, TABLEAU

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
CRIB = {21 + i: ch for i, ch in enumerate("EASTNORTHEAST")}
CRIB.update({63 + i: ch for i, ch in enumerate("BERLINCLOCK")})
POS = np.array(sorted(CRIB))
P_L = [CRIB[i] for i in POS]
C_L = [K4[i] for i in POS]


def groups(letters):
    first, eq, reps = {}, [], []
    for j, ch in enumerate(letters):
        if ch in first:
            eq.append((first[ch], j))
        else:
            first[ch] = j; reps.append(j)
    return np.array(eq), np.array(reps)


EQ1, REP1 = groups(P_L)        # Q1: same plaintext letter -> equal u
EQ2, REP2 = groups(C_L)        # Q2: same cipher letter -> equal v


def check(K):
    """K: (R, 24) key values. Returns boolean mask of routes consistent with any Q1/Q2 combo."""
    ok = np.zeros(K.shape[0], dtype=bool)
    for T in (AZ, KA):
        Tc = np.array([T.index(c) for c in C_L]); Tp = np.array([T.index(p) for p in P_L])
        for sgn in (1, -1):
            for base, EQ, REP in (((Tc[None, :] - sgn * K) % 26, EQ1, REP1), ((Tp[None, :] + sgn * K) % 26, EQ2, REP2)):
                m = np.all(base[:, EQ[:, 0]] == base[:, EQ[:, 1]], axis=1)
                if m.any():
                    sub = np.sort(base[m][:, REP], axis=1)
                    distinct = np.all(sub[:, 1:] != sub[:, :-1], axis=1)
                    idx = np.nonzero(m)[0][distinct]
                    ok[idx] = True
    return ok


def panel_grid(rows):
    return [r for r in rows]


panels = {
    "cipher panel (with ?)": [r for r in LEFT],
    "cipher panel (no ?)": [r.replace("?", "") for r in LEFT],
    "tableau": [r for r in TABLEAU],
    "both side by side": [a + b for a, b in zip(LEFT, TABLEAU)],
}
total, hits = 0, []
for pname, rows in panels.items():
    R = len(rows)
    for N, nname in ((AZ, "AZ"), (KA, "KA")):
        # (B) 2-D toroidal routes
        for dy in range(-6, 7):
            for dx in range(-6, 7):
                if dx == 0 and dy == 0:
                    continue
                starts = [(r, c) for r in range(R) for c in range(len(rows[r]))]
                K = np.zeros((len(starts), 24), dtype=np.int64); valid = np.ones(len(starts), dtype=bool)
                for si, (r0, c0) in enumerate(starts):
                    for j, i in enumerate(POS):
                        r = (r0 + i * dy) % R
                        row = rows[r]
                        ch = row[(c0 + i * dx) % len(row)]
                        if ch not in N:
                            valid[si] = False; break
                        K[si, j] = N.index(ch)
                ok = check(K) & valid
                total += len(starts)
                for si in np.nonzero(ok)[0]:
                    hits.append((pname, nname, "2D", dx, dy, starts[si]))
        # (A) flat stride reading
        S = "".join(rows)
        S = "".join(ch for ch in S if ch in N)
        n = len(S)
        arr = np.array([N.index(ch) for ch in S])
        for d in list(range(1, 61)) + list(range(-60, 0)):
            idx = (np.arange(n)[:, None] + POS[None, :] * d) % n
            K = arr[idx]
            ok = check(K)
            total += n
            for s0 in np.nonzero(ok)[0]:
                hits.append((pname, nname, "flat", d, int(s0)))
print(f"routes tested: {total:,} (x 8 alphabet/sign combinations)")
print("consistent routes:", hits[:20] if hits else "NONE")
