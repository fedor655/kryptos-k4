# -*- coding: utf-8 -*-
"""'Surface' clues of the sculpture, tested simply and exactly.
 1. HILL down the right column of the tableau (extra L on line 15) -> Hill cipher, blocks 2-4, every block
    alignment, letter numbering AZ or KA (plain/cipher independently), linear or affine. Exact mod 2 & mod 13.
 2. Tableau COLUMNS (incl. the HILL column) as running keys: 12 standard tableaux + one arbitrary alphabet."""
import itertools
import math
import string

from kryptos_text import K4, TABLEAU
from k4_q12_arbitrary import consistent, edges_for

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
CRIB = {21 + i: ch for i, ch in enumerate("EASTNORTHEAST")}
CRIB.update({63 + i: ch for i, ch in enumerate("BERLINCLOCK")})
POS = sorted(CRIB)


def solvable_mod_prime(rows, rhs, q):
    rows = [[x % q for x in r] + [b % q] for r, b in zip(rows, rhs)]
    m = len(rows[0]) - 1
    piv_row = 0
    for col in range(m):
        piv = next((r for r in range(piv_row, len(rows)) if rows[r][col]), None)
        if piv is None:
            continue
        rows[piv_row], rows[piv] = rows[piv], rows[piv_row]
        inv = pow(rows[piv_row][col], -1, q)
        rows[piv_row] = [x * inv % q for x in rows[piv_row]]
        for r in range(len(rows)):
            if r != piv_row and rows[r][col]:
                f = rows[r][col]
                rows[r] = [(x - f * y) % q for x, y in zip(rows[r], rows[piv_row])]
        piv_row += 1
    return all(any(r[:-1]) or r[-1] == 0 for r in rows)


def hill_tests():
    results = []
    for n in (2, 3, 4):
        for align in range(n):
            blocks = [s for s in range(align, 97 - n + 1, n) if all(s + j in CRIB for j in range(n))]
            for (pn, Np), (cn, Nc) in itertools.product((("AZ", AZ), ("KA", KA)), repeat=2):
                for affine in (False, True):
                    unknowns = n + affine
                    if len(blocks) <= unknowns:
                        continue
                    ok = True
                    for r in range(n):          # decryption row r: p[s+r] = sum_j D[r][j] c[s+j] (+ e_r)
                        rows = [[Nc.index(K4[s + j]) for j in range(n)] + ([1] if affine else []) for s in blocks]
                        rhs = [Np.index(CRIB[s + r]) for s in blocks]
                        if not (solvable_mod_prime(rows, rhs, 2) and solvable_mod_prime(rows, rhs, 13)):
                            ok = False
                            break
                    results.append((n, align, pn, cn, affine, len(blocks), ok))
    return results


def tableau_columns():
    width = max(len(l) for l in TABLEAU)
    cols = {}
    for c in range(width):
        col = "".join(l[c] for l in TABLEAU if len(l) > c)
        cols[f"col{c + 1}"] = col
    cols["right edge"] = "".join(l[-1] for l in TABLEAU)
    cols["all columns"] = "".join(cols[f"col{c + 1}"] for c in range(width))
    return cols


def running_key_tests(sources):
    q = 1 / 26
    tables = {"AZ": (AZ, AZ), "KA": (KA, KA), "KA>AZ": (KA, AZ), "AZ>KA": (AZ, KA)}
    forms = {"Vig": lambda c, p: (c - p) % 26, "Beau": lambda c, p: (c + p) % 26, "VBeau": lambda c, p: (p - c) % 26}
    best, trials, arb_hits, arb_trials = (0,), 0, [], 0
    for sn, S in sources.items():
        for rev in (False, True):
            S2 = (S[::-1] if rev else S)
            S2 = S2 * (97 // len(S2) + 3)
            for off in range(len(S)):
                for tn, (PA, CA) in tables.items():
                    for fn, g in forms.items():
                        ks = [g(CA.index(K4[i]), PA.index(CRIB[i])) for i in POS]
                        for N in {AZ, KA}:
                            sc = sum(N.index(S2[off + i]) == k for i, k in zip(POS, ks))
                            trials += 1
                            if sc > best[0]:
                                best = (sc, sn, rev, off, tn, fn, "AZ" if N == AZ else "KA")
                for nn, N in (("AZ", AZ), ("KA", KA)):
                    kk = {i: N.index(S2[off + i]) for i in POS}
                    for sgn in (1, -1):
                        for tn, T in (("AZ", AZ), ("KA", KA)):
                            for side in ("Q1", "Q2"):
                                E, lt = edges_for(K4, side, T, lambda i: ("G", sgn * kk[i]))
                                arb_trials += 1
                                if consistent(E, lt):
                                    arb_hits.append((sn, rev, off, nn, sgn, tn, side))
    p_ge = sum(math.comb(24, j) * q ** j * (1 - q) ** (24 - j) for j in range(best[0], 25))
    return best, trials, trials * p_ge, arb_hits, arb_trials


if __name__ == "__main__":
    hr = hill_tests()
    alive = [r for r in hr if r[-1]]
    print(f"Hill (n=2..4, all alignments, AZ/KA numbering, linear/affine): {len(hr)} settings with surplus equations;"
          f" consistent: {alive if alive else 'NONE'}")
    cols = tableau_columns()
    print("right edge of tableau:", cols["right edge"])
    best, trials, exp, arb, arbt = running_key_tests(cols)
    print(f"tableau columns as running key, 12 standard tableaux: best {best[0]}/24 {best[1:]} "
          f"of {trials:,} (expected >= that by chance: {exp:.1f})")
    print(f"tableau columns + one arbitrary alphabet: {arbt:,} settings, consistent: {arb[:5] if arb else 'NONE'}")
