# -*- coding: utf-8 -*-
"""Kryptos K4: structural exclusions + Hill (affine) + progressive-key tests."""
import itertools
import numpy as np

CT = ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSS"
      "EKZZWATJKLUDIAWINFBNYPVTTMZFPKWGDKZXTJCDIGKU"
      "HUAUEKCAR")
N = len(CT)
AZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
ALPHAS = {"AZ": AZ, "KA": KA}
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
CRIB = {s + i: ch for s, w in CRIBS for i, ch in enumerate(w)}
POS = sorted(CRIB)
MODELS = {
    "Vigenere": lambda c, p: (c - p) % 26,
    "Beaufort": lambda c, p: (c + p) % 26,
    "VarBeaufort": lambda c, p: (p - c) % 26,
}


def hdr(t):
    print("\n" + "=" * 74 + "\n" + t + "\n" + "=" * 74)


def n_checks(positions, p):
    return len(positions) - len({x % p for x in positions})


# ---------------------------------------------------------------------------
hdr("8. Structural facts")
print("Length 97 is prime -> no complete rectangle for grid transpositions / block ciphers")
print("Distinct letters:", len(set(CT)), "-> all 26 used: rules out plain 5x5 systems "
      "(Playfair, Two/Four-square, 5x5 Bifid, Polybius)")
dbl = [(i, CT[i:i + 2]) for i in range(N - 1) if CT[i] == CT[i + 1]]
print("Doubled letters (0-based start):", dbl)
for a in (0, 1):
    bad = [d for d in dbl if d[0] % 2 == a]
    print(f"  digraph alignment {a}: doubled pair inside a digraph -> {bad}  "
          f"(impossible for Playfair-type ciphers)")

# ---------------------------------------------------------------------------
hdr("9. Hill cipher (affine, C = M*P + b mod 26), block 2 and 3, every alignment")
for an, A in ALPHAS.items():
    Cn = [A.index(ch) for ch in CT]
    for n in (2, 3):
        grid = np.array(list(itertools.product(range(26), repeat=n + 1)), dtype=np.int32)
        for a in range(n):
            blocks = []
            for start in range(a, N - n + 1, n):
                idx = range(start, start + n)
                if all(i in CRIB for i in idx):
                    blocks.append(([A.index(CRIB[i]) for i in idx], [Cn[i] for i in idx]))
            Pm = np.array([b[0] for b in blocks])
            Cm = np.array([b[1] for b in blocks])
            sols = []
            for r in range(n):
                vals = (grid[:, :n] @ Pm.T + grid[:, n:n + 1]) % 26
                sols.append(int(np.all(vals == Cm[:, r][None, :], axis=1).sum()))
            verdict = "POSSIBLE" if all(sols) else "excluded"
            print(f"  numbering {an}  block {n}  alignment {a}: {len(blocks)} known blocks, "
                  f"matrix-row solutions {sols} -> {verdict}")

# ---------------------------------------------------------------------------
hdr("10. Progressive / linear keys: shift_i = k[i mod p] + d*floor(i/p)  or  + d*i")
hits, tests = [], 0
for an, A in ALPHAS.items():
    for m, f in MODELS.items():
        ks = {i: f(A.index(CT[i]), A.index(CRIB[i])) for i in POS}
        for p in range(1, 27):
            if n_checks(POS, p) < 6:
                continue
            for d in range(1, 26):
                for kind, g in (("block-progressive", lambda i: d * (i // p)),
                                ("linear", lambda i: d * i)):
                    tests += 1
                    seen, ok = {}, True
                    for i in POS:
                        v = (ks[i] - g(i)) % 26
                        r = i % p
                        if seen.setdefault(r, v) != v:
                            ok = False
                            break
                    if ok:
                        hits.append((an, m, kind, p, d))
print(f"{tests} tests; consistent: {hits or 'NONE'}")
