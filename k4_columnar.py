# -*- coding: utf-8 -*-
"""Exhaustive columnar transposition x periodic substitution search for Kryptos K4.

usage:  python k4_columnar.py control          # positive controls (must find planted keys)
        python k4_columnar.py search WMIN WMAX # real search on K4
"""
import itertools
import random
import sys
import time

import numpy as np

K4 = ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSS"
      "EKZZWATJKLUDIAWINFBNYPVTTMZFPKWGDKZXTJCDIGKU"
      "HUAUEKCAR")
N = len(K4)
AZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
ALPHAS = {"AZ": AZ, "KA": KA}
MODELS = ("Vigenere", "Beaufort", "VarBeaufort")
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
CRIB = {s + i: ch for s, w in CRIBS for i, ch in enumerate(w)}
POS = np.array(sorted(CRIB))
NC = len(POS)
PTn = {an: np.array([A.index(CRIB[i]) for i in POS], dtype=np.int16) for an, A in ALPHAS.items()}
PERIODS = range(1, 13)
IU0, IU1 = np.triu_indices(NC, 1)

# Case A (C = T(Sub(P))): key indexed by plaintext position -> fixed pairs per period
PAIRS_A = {}
for per in PERIODS:
    first, a_idx, b_idx = {}, [], []
    for k, pos in enumerate(POS):
        r = int(pos) % per
        if r in first:
            a_idx.append(first[r]); b_idx.append(k)
        else:
            first[r] = k
    PAIRS_A[per] = (np.array(a_idx), np.array(b_idx))


def col_lengths(n, w):
    q, r = divmod(n, w)
    return np.array([q + 1 if c < r else q for c in range(w)], dtype=np.int32)


def crib_positions(P, n, w, pos):
    """P: (R, w) column read orders. Text written row-wise into w columns, read
    column by column in order P  (= transposition T).
    Returns J_T  : ciphertext index of each plaintext crib index under T
            J_Ti : the same under the inverse transposition T^-1."""
    R = P.shape[0]
    Lord = col_lengths(n, w)[P]
    offs = np.zeros((R, w + 1), dtype=np.int32)
    np.cumsum(Lord, axis=1, out=offs[:, 1:])
    rank = np.argsort(P, axis=1)
    c, t = pos % w, pos // w
    J_T = offs[np.arange(R)[:, None], rank[:, c]] + t[None, :]
    J_Ti = np.empty((R, len(pos)), dtype=np.int32)
    for kk in range(w):
        lo = offs[:, kk][:, None]
        hi = offs[:, kk + 1][:, None]
        m = (pos[None, :] >= lo) & (pos[None, :] < hi)
        val = P[:, kk][:, None].astype(np.int32) + w * (pos[None, :] - lo)
        J_Ti[m] = val[m]
    return J_T, J_Ti


def search(ct, wmin, wmax, chunk=150_000, verbose=True):
    CTn = {an: np.array([A.index(ch) for ch in ct], dtype=np.int16) for an, A in ALPHAS.items()}
    hits, n_cfg, t0 = [], 0, time.time()
    for w in range(wmin, wmax + 1):
        it = itertools.permutations(range(w))
        n_perm = 0
        while True:
            block = list(itertools.islice(it, chunk))
            if not block:
                break
            P = np.array(block, dtype=np.int32)
            n_perm += len(block)
            J_T, J_Ti = crib_positions(P, N, w, POS)
            for dname, J in (("T", J_T), ("T^-1", J_Ti)):
                S_all = {}
                for an in ALPHAS:
                    c = CTn[an][J]
                    p = PTn[an][None, :]
                    S_all[(an, "Vigenere")] = (c - p) % 26
                    S_all[(an, "Beaufort")] = (c + p) % 26
                    S_all[(an, "VarBeaufort")] = (p - c) % 26
                for per in PERIODS:
                    Rm = J % per
                    same = Rm[:, IU0] == Rm[:, IU1]
                    a_idx, b_idx = PAIRS_A[per]
                    for (an, m), S in S_all.items():
                        okA = np.all(S[:, a_idx] == S[:, b_idx], axis=1)
                        okB = ~np.any(same & (S[:, IU0] != S[:, IU1]), axis=1)
                        n_cfg += 2 * len(block)
                        for case, ok in (("C=T(Sub(P))", okA), ("C=Sub(T(P))", okB)):
                            for r in np.nonzero(ok)[0]:
                                hits.append((w, tuple(int(x) for x in block[r]), dname, case, an, m, per))
        if verbose:
            print(f"  width {w:2d}: {n_perm:9,d} column orders   cumulative configs {n_cfg:14,d}"
                  f"   ({time.time() - t0:6.1f}s)", flush=True)
    return hits, n_cfg


# ----------------------------------------------------------------- controls
def transpose(text, w, order, direction):
    cols = [list(range(c, len(text), w)) for c in range(w)]
    src = [i for c in order for i in cols[c]]          # T: out[j] = in[src[j]]
    if direction == "T":
        return "".join(text[i] for i in src)
    out = [None] * len(text)                            # T^-1
    for j, i in enumerate(src):
        out[i] = text[j]
    return "".join(out)


def substitute(text, key, alpha, model):
    A = ALPHAS[alpha]
    out = []
    for i, ch in enumerate(text):
        p, k = A.index(ch), A.index(key[i % len(key)])
        c = {"Vigenere": p + k, "Beaufort": k - p, "VarBeaufort": p - k}[model] % 26
        out.append(A[c])
    return "".join(out)


def control():
    rnd = random.Random(1)
    filler = ("WEHAVEPLANTEDAFAKEMESSAGEHERETOPROVETHATTHESEARCHREALLYFINDSAKEYWHENONE"
              "EXISTSANDTHENEGATIVERESULTONKFOURMEANSSOMETHING")
    pt = list(filler[:N])
    for s, wd in CRIBS:
        pt[s:s + len(wd)] = wd
    pt = "".join(pt)
    planted = [
        (7, "T", "C=Sub(T(P))", "KA", "Vigenere", "KRYPTOS"),
        (8, "T^-1", "C=T(Sub(P))", "AZ", "Beaufort", "ABSCISSA"),
        (6, "T^-1", "C=Sub(T(P))", "KA", "VarBeaufort", "PALIMPSEST"),
    ]
    for w, dname, case, an, m, key in planted:
        order = tuple(rnd.sample(range(w), w))
        if case == "C=Sub(T(P))":
            ct = substitute(transpose(pt, w, order, dname), key, an, m)
        else:
            ct = transpose(substitute(pt, key, an, m), w, order, dname)
        hits, n_cfg = search(ct, 2, 8, verbose=False)
        target = (w, order, dname, case, an, m, len(key))
        print(f"planted {target}\n   -> {len(hits)} consistent configs, planted one found: {target in hits}")


if __name__ == "__main__":
    if sys.argv[1] == "control":
        control()
    else:
        wmin, wmax = int(sys.argv[2]), int(sys.argv[3])
        hits, n_cfg = search(K4, wmin, wmax)
        print(f"TOTAL configurations tested: {n_cfg:,}")
        print("Consistent with all 24 crib letters:", hits[:20] if hits else "NONE")
