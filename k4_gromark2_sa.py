# -*- coding: utf-8 -*-
"""Gromark with both alphabets unknown, stage 2: for each surviving primer, anneal the plain and
cipher alphabets (crib equations enforced by a heavy penalty) to maximise English quadgram score.
usage: python k4_gromark2_sa.py control | k4"""
import itertools
import math
import random
import sys
import time

import numpy as np

import ngram_big
from k4_gromark2 import K4, CRIB, POS, keystream, consistent

AZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
QG = ngram_big.load()


def score(idx):
    a = np.asarray(idx)
    return float(QG[((a[:-3] * 26 + a[1:-2]) * 26 + a[2:-1]) * 26 + a[3:]].sum())


def anneal(ct, keys, crib, steps=15000, seed=0, lam=25.0):
    R = random.Random(seed)
    ci = [AZ.index(ch) for ch in ct]
    P = list(range(26)); R.shuffle(P)      # P[letter] = position
    C = list(range(26)); R.shuffle(C)
    Pinv = [0] * 26
    for l, p in enumerate(P):
        Pinv[p] = l
    cribs = [(i, AZ.index(crib[i]), ci[i], keys[i] % 26) for i in sorted(crib)]

    def evaluate():
        pt = [Pinv[(C[c] - k) % 26] for c, k in zip(ci, keys)]
        viol = sum(1 for i, p, c, k in cribs if (C[c] - P[p]) % 26 != k)
        return score(pt) - lam * viol, pt, viol

    cur, pt, viol = evaluate()
    best = (cur, pt, viol)
    for s in range(steps):
        T = 6.0 * (0.15 / 6.0) ** (s / steps)
        which = P if R.random() < 0.5 else C
        a, b = R.sample(range(26), 2)
        which[a], which[b] = which[b], which[a]
        if which is P:
            Pinv[P[a]], Pinv[P[b]] = a, b
        nxt, npt, nviol = evaluate()
        if nxt >= cur or R.random() < math.exp((nxt - cur) / T):
            cur, pt, viol = nxt, npt, nviol
            if cur > best[0]:
                best = (cur, npt, nviol)
        else:
            which[a], which[b] = which[b], which[a]
            if which is P:
                Pinv[P[a]], Pinv[P[b]] = a, b
    return best[0], "".join(AZ[x] for x in best[1]), best[2]


def run(ct, crib, primers, base, restarts=2, steps=15000, label=""):
    rows = []
    for pr in primers:
        digits = [int(ch, 16) if base > 10 else int(ch) for ch in pr]
        keys = keystream(digits, base)
        best = max(anneal(ct, keys, crib, steps, seed=r) for r in range(restarts))
        rows.append((best[0], pr, best[2], best[1]))
    rows.sort(reverse=True)
    return rows


if __name__ == "__main__":
    t0 = time.time()
    if sys.argv[1] == "control":
        R = random.Random(42)
        pt = "THEDEADDROPLIESJUSTTOEASTNORTHEASTOFTHESQUAREANDSOUTHOFTHEGREATBERLINCLOCKWHEREALLTHECROWDSGATHER"
        P = list(range(26)); R.shuffle(P)
        C = list(range(26)); R.shuffle(C)
        Cinv = [0] * 26
        for l, p in enumerate(C):
            Cinv[p] = l
        primer = (2, 7, 1, 8, 2)
        keys = keystream(primer, 10)
        ct = "".join(AZ[Cinv[(P[AZ.index(ch)] + k) % 26]] for ch, k in zip(pt, keys))
        crib = {i: pt[i] for i in POS}
        surv = ["".join(map(str, p)) for p in itertools.product(range(10), repeat=5)
                if any(p) and consistent(keystream(p, 10), ct=ct, crib=crib)]
        print(f"control: planted primer 27182, {len(surv)} primers survive the filter; planted survives: {'27182' in surv}")
        rows = run(ct, crib, surv, 10)
        for sc, pr, v, txt in rows[:5]:
            print(f"  {sc:7.1f} primer {pr} viol {v} {'<== planted' if pr == '27182' else ''}  {txt}")
        rank = [r[1] for r in rows].index("27182") + 1
        print(f"planted primer rank: {rank} of {len(rows)}   ({time.time() - t0:.0f}s)")
    else:
        allrows = []
        for base, L in ((8, 4), (8, 5), (10, 4), (10, 5), (12, 4), (12, 5)):
            prim = [ln.strip() for ln in open(f"gromark2_survivors_b{base}_l{L}.txt") if ln.strip()]
            rows = run(K4, CRIB, prim, base)
            allrows += [(sc, f"b{base}/{pr}", v, txt) for sc, pr, v, txt in rows]
            print(f"base {base} len {L}: {len(prim)} primers, best {rows[0][0]:.1f} ({rows[0][1]})", flush=True)
        allrows.sort(reverse=True)
        sc = [r[0] for r in allrows]
        print(f"\nall {len(allrows)} primers: best {sc[0]:.1f}, median {np.median(sc):.1f}, "
              f"2nd {sc[1]:.1f}, gap best-2nd {sc[0] - sc[1]:.1f}")
        for s, pr, v, txt in allrows[:8]:
            print(f"  {s:7.1f} {pr:10s} viol {v}  {txt}")
        print(f"time {time.time() - t0:.0f}s")
