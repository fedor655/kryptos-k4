# -*- coding: utf-8 -*-
"""Kryptos K4 - 'closeness' model, step 2: Quagmire III with unknown alphabet A and a small
key k_i in [-3, 3] at every position.  For a given A each cipher letter has 7 plaintext
candidates; an exact Viterbi picks the most English plaintext (cribs forced).  Annealing
over A maximises that score.  Compared against a planted control and shuffled-K4 nulls."""
import math
import random
import string
import sys
import time

import numpy as np

import ngram_big
from k4_smallkey import AZ, K4, CRIB, EDGES, violations, feasible

KMAX = 3
QG = ngram_big.load().reshape(26, 26, 26, 26)
CRIB_IDX = {i: AZ.index(ch) for i, ch in CRIB.items()}


def decode(alpha_order, ct):
    pos = {ch: i for i, ch in enumerate(alpha_order)}
    cands = []
    for i, c in enumerate(ct):
        opts = [AZ.index(alpha_order[(pos[c] - k) % 26]) for k in range(-KMAX, KMAX + 1)]
        if i in CRIB_IDX:
            opts = [CRIB_IDX[i]] if CRIB_IDX[i] in opts else [CRIB_IDX[i]]
        cands.append(np.array(sorted(set(opts))))
    V = np.zeros((len(cands[0]), len(cands[1]), len(cands[2])), dtype=np.float32)
    back = []
    for i in range(3, len(ct)):
        q = QG[np.ix_(cands[i - 3], cands[i - 2], cands[i - 1], cands[i])]
        tot = V[..., None] + q
        arg = tot.argmax(axis=0)
        V = np.take_along_axis(tot, arg[None], axis=0)[0]
        back.append(arg)
    b, c, d = np.unravel_index(V.argmax(), V.shape)
    seq = [d, c, b]
    for i in range(len(ct) - 1, 2, -1):
        a = back[i - 3][b, c, d]
        seq.append(a)
        b, c, d = a, b, c
    idx = seq[::-1]
    text = "".join(AZ[cands[i][j]] for i, j in enumerate(idx))
    return float(V.max()), text


def anneal(ct, edges, steps=6000, seed=0):
    R = random.Random(seed)
    _, start = feasible(KMAX, tries=5, steps=30000, seed=seed)
    order = list(start)
    pos = {ch: i for i, ch in enumerate(order)}
    def score(o):
        p = {ch: i for i, ch in enumerate(o)}
        v = violations(p, KMAX, edges)
        s, txt = decode("".join(o), ct)
        return s - 50.0 * v, txt, v
    cur, txt, v = score(order)
    best = (cur, txt, v, "".join(order))
    for s in range(steps):
        T = 8.0 * (0.2 / 8.0) ** (s / steps)
        a, b = R.sample(range(26), 2)
        order[a], order[b] = order[b], order[a]
        nxt, ntxt, nv = score(order)
        if nxt >= cur or R.random() < math.exp((nxt - cur) / T):
            cur, txt, v = nxt, ntxt, nv
            if cur > best[0]:
                best = (cur, txt, v, "".join(order))
        else:
            order[a], order[b] = order[b], order[a]
    return best


def control_ct(seed=11):
    R = random.Random(seed)
    pt = "THEDEADDROPLIESJUSTTOEASTNORTHEASTOFTHESQUAREANDSOUTHOFTHEGREATBERLINCLOCKWHEREALLTHECROWDSGATHER"
    order = list(AZ)
    R.shuffle(order)
    pos = {ch: i for i, ch in enumerate(order)}
    ct = "".join(order[(pos[p] + R.randint(-KMAX, KMAX)) % 26] for p in pt)
    edges = sorted({tuple(sorted((pt[i], ct[i]))) for i in CRIB if pt[i] != ct[i]})
    return pt, ct, edges


if __name__ == "__main__":
    steps = int(sys.argv[1]) if len(sys.argv) > 1 else 6000
    t0 = time.time()
    pt, ct, edges = control_ct()
    sc, txt, v, al = anneal(ct, edges, steps)
    print(f"CONTROL  score {sc:7.1f} viol {v}  recovered {sum(a == b for a, b in zip(txt, pt))}/97  {txt}", flush=True)
    sc, txt, v, al = anneal(K4, EDGES, steps)
    print(f"K4       score {sc:7.1f} viol {v}  {txt}   alphabet {al}", flush=True)
    R = random.Random(5)
    free = [i for i in range(97) if i not in CRIB]
    for k in range(4):
        letters = [K4[i] for i in free]
        R.shuffle(letters)
        sh = list(K4)
        for i, ch in zip(free, letters):
            sh[i] = ch
        sc, txt, v, al = anneal("".join(sh), EDGES, steps, seed=k + 1)
        print(f"NULL {k}   score {sc:7.1f} viol {v}  {txt}", flush=True)
    print(f"time {time.time() - t0:.0f}s")
