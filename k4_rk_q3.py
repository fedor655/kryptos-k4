# -*- coding: utf-8 -*-
"""Running English key + Quagmire III table with an UNKNOWN (arbitrary) mixed alphabet A:
   Vig:  A^-1(c) = A^-1(p) + A^-1(k)        Beau: A^-1(c) = A^-1(k) - A^-1(p)
For a given A, the key letter is a function of (p, c), so plaintext AND key are decoded jointly and exactly by a
trigram Viterbi over states (p_{i-2}, p_{i-1}) (cribs forced).  Simulated annealing over A maximises that score.
usage: python k4_rk_q3.py control|k4 [form] [iters] [restarts] [seed]"""
import random
import string
import sys
import time

import numpy as np

import ngram_big

AZ = string.ascii_uppercase
import os
letters = open("wiki_letters.txt", encoding="ascii").read() if os.environ.get("RKQ3_WIKI") else ngram_big.corpus()
idx = np.frombuffer(letters.encode("ascii"), dtype=np.uint8).astype(np.int64) - 65
c3 = np.bincount((idx[:-2] * 26 + idx[1:-1]) * 26 + idx[2:], minlength=26 ** 3).astype(np.float64).reshape(26, 26, 26)
c2 = c3.sum(axis=2)
LM3 = np.log10((c3 + 0.05) / (c2[:, :, None] + 1.3))                       # log P(z | x y)
u1 = np.bincount(idx, minlength=26).astype(np.float64); LM1 = np.log10(u1 / u1.sum())
CRIB = {21 + i: AZ.index(ch) for i, ch in enumerate("EASTNORTHEAST")}
CRIB.update({63 + i: AZ.index(ch) for i, ch in enumerate("BERLINCLOCK")})


def viterbi(ct, Ainv, A, form):
    n = len(ct)
    # K[i][p] = key letter at position i if plaintext letter is p
    cA = Ainv[ct]                                                         # (n,)
    pA = Ainv[np.arange(26)]                                              # (26,)
    if form == "Vig":
        K = A[(cA[:, None] - pA[None, :]) % 26]
    else:
        K = A[(cA[:, None] + pA[None, :]) % 26]
    allowed = np.full((n, 26), -1e9)
    for i in range(n):
        if i in CRIB:
            allowed[i, CRIB[i]] = 0.0
        else:
            allowed[i, :] = 0.0
    # first two positions: unigram scores
    V = (LM1[None, :] + LM1[K[0]][None, :] * 0 + allowed[0][:, None] * 0)
    V = (LM1 + LM1[K[0]] + allowed[0])[:, None] + (LM1 + LM1[K[1]] + allowed[1])[None, :]   # (x, y)
    for i in range(2, n):
        kx, ky, kz = K[i - 2], K[i - 1], K[i]
        lp = LM3                                                          # [x, y, z]
        lk = LM3[kx[:, None, None], ky[None, :, None], kz[None, None, :]]
        tot = V[:, :, None] + lp + lk + allowed[i][None, None, :]
        V = tot.max(axis=0)                                               # (y, z)
    return float(V.max())


def decode_text(ct, Ainv, A, form):
    n = len(ct)
    cA = Ainv[ct]; pA = Ainv[np.arange(26)]
    K = A[(cA[:, None] - pA[None, :]) % 26] if form == "Vig" else A[(cA[:, None] + pA[None, :]) % 26]
    allowed = np.full((n, 26), -1e9)
    for i in range(n):
        if i in CRIB:
            allowed[i, CRIB[i]] = 0.0
        else:
            allowed[i, :] = 0.0
    V = (LM1 + LM1[K[0]] + allowed[0])[:, None] + (LM1 + LM1[K[1]] + allowed[1])[None, :]
    back = []
    for i in range(2, n):
        kx, ky, kz = K[i - 2], K[i - 1], K[i]
        tot = V[:, :, None] + LM3 + LM3[kx[:, None, None], ky[None, :, None], kz[None, None, :]] + allowed[i][None, None, :]
        back.append(tot.argmax(axis=0)); V = tot.max(axis=0)
    y, z = np.unravel_index(V.argmax(), V.shape)
    seq = [z, y]
    for i in range(n - 1, 1, -1):
        x = back[i - 2][seq[-1], seq[-2]]
        seq.append(x)
    seq = seq[::-1]
    p = "".join(AZ[s] for s in seq)
    k = "".join(AZ[K[i][seq[i]]] for i in range(n))
    return p, k


def anneal(ct, form, iters, seed):
    rnd = random.Random(seed)
    A = np.arange(26); rnd.shuffle(A); A = np.array(A)
    Ainv = np.argsort(A)
    cur = viterbi(ct, Ainv, A, form); best = (cur, A.copy())
    T0, T1 = 4.0, 0.05
    for it in range(iters):
        T = T0 * (T1 / T0) ** (it / iters)
        a, b = rnd.sample(range(26), 2)
        A[a], A[b] = A[b], A[a]; Ainv = np.argsort(A)
        sc = viterbi(ct, Ainv, A, form)
        if sc >= cur or rnd.random() < 10 ** ((sc - cur) / T):
            cur = sc
            if cur > best[0]:
                best = (cur, A.copy())
        else:
            A[a], A[b] = A[b], A[a]
    return best


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "control"
    form = sys.argv[2] if len(sys.argv) > 2 else "Vig"
    iters = int(sys.argv[3]) if len(sys.argv) > 3 else 6000
    restarts = int(sys.argv[4]) if len(sys.argv) > 4 else 3
    seed = int(sys.argv[5]) if len(sys.argv) > 5 else 1
    if mode == "control":
        pt = "THEDEADDROPLIESJUSTTOEASTNORTHEASTOFTHESQUAREANDSOUTHOFTHEGREATBERLINCLOCKWHEREALLTHECROWDSGATHER"
        key = ("ITWASTHEBESTOFTIMESITWASTHEWORSTOFTIMESITWASTHEAGEOFWISDOMITWASTHEAGEOFFOOLISHNESSITWASTHEEPOCHOFBELIEF")[:97]
        r = random.Random(seed + 100); At = list(range(26)); r.shuffle(At); At = np.array(At); Atinv = np.argsort(At)
        c = [At[(Atinv[AZ.index(p)] + Atinv[AZ.index(k)]) % 26] if form == "Vig" else At[(Atinv[AZ.index(k)] - Atinv[AZ.index(p)]) % 26]
             for p, k in zip(pt, key)]
        ct = np.array(c)
        print("true alphabet score:", round(viterbi(ct, Atinv, At, form), 1))
    else:
        from kryptos_text import K4
        ct = np.array([AZ.index(ch) for ch in K4]); pt = None
    t0 = time.time()
    for r in range(restarts):
        sc, A = anneal(ct, form, iters, seed * 1000 + r)
        p, k = decode_text(ct, np.argsort(A), A, form)
        extra = f"  correct {sum(a == b for a, b in zip(p, pt))}/97" if pt else ""
        print(f"[{form}] restart {r}: score {sc:.1f}{extra}  ({time.time() - t0:.0f}s)\n   P: {p}\n   K: {k}", flush=True)
