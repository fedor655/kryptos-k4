# -*- coding: utf-8 -*-
"""K4/K5 depth attack, stage 3: word-level polishing.

Start from the 5-gram Viterbi answer and anneal P4 (P5 follows from the shared mask) to
maximise  LM5(P4) + LM5(P5) + beta * (WordSeg(P4) + WordSeg(P5)),  where WordSeg is the best
segmentation into dictionary words (unigram model from local English text, no downloads).
"""
import collections
import math
import os
import random
import re
import sys
import time

import numpy as np

import k5_depth5 as D5
import ngram_xl
from k5_depth import AZ, KA, K4, CRIBS4, CRIBS5

HERE = os.path.dirname(os.path.abspath(__file__))
VOCAB_CACHE = os.path.join(HERE, "vocab_wiki.txt") if os.path.exists(os.path.join(HERE, "vocab_wiki.txt")) else os.path.join(HERE, "vocab.txt")


def build_vocab(limit=60000):
    cnt = collections.Counter()
    from pydoc_data.topics import topics
    texts = list(topics.values()) + list(ngram_xl.extra_texts())
    for t in texts:
        cnt.update(w.upper() for w in re.findall(r"[A-Za-z]+", t) if 1 <= len(w) <= 15)
    for w in list(cnt):
        if len(w) == 1 and w not in ("A", "I"):
            del cnt[w]
    with open(VOCAB_CACHE, "w", encoding="utf-8") as f:
        for w, c in cnt.most_common(limit):
            f.write(f"{w}\t{c}\n")


def load_vocab():
    if not os.path.exists(VOCAB_CACHE):
        build_vocab()
    words = {}
    total = 0
    for line in open(VOCAB_CACHE, encoding="utf-8"):
        w, c = line.split("\t")
        words[w] = int(c)
        total += int(c)
    return {w: math.log10(c / total) for w, c in words.items()}


VOCAB = None


def seg_score(s, unk=-4.0):
    best = [0.0] + [-1e9] * len(s)
    for i in range(1, len(s) + 1):
        b = -1e9
        for L in range(1, min(15, i) + 1):
            w = s[i - L:i]
            sc = VOCAB.get(w)
            v = best[i - L] + (sc if sc is not None else unk * L)
            if v > b:
                b = v
        best[i] = b
    return best[-1]


def polish(c4, c5, alpha, sign, steps=40000, beta=0.6, seed=1):
    global VOCAB
    if VOCAB is None:
        VOCAB = load_vocab()
    if D5.C5 is None:
        D5.C5 = D5.load_cond5()
    C5 = D5.C5
    n = 97
    ai = [alpha.index(ch) for ch in AZ]
    delta = [(alpha.index(a) - alpha.index(b)) % 26 for a, b in zip(c4, c5)]
    t = [[AZ.index(alpha[(ai[x] - sign * delta[i]) % 26]) for x in range(26)] for i in range(n)]
    tinv = [[0] * 26 for _ in range(n)]
    for i in range(n):
        for x in range(26):
            tinv[i][t[i][x]] = x
    fixed = [None] * n
    for s, w in CRIBS4:
        for k, ch in enumerate(w):
            fixed[s + k] = AZ.index(ch)
    for s, w in CRIBS5:
        for k, ch in enumerate(w):
            fixed[s + k] = tinv[s + k][AZ.index(ch)]
    p4s, _ = D5.viterbi5(c4, c5, alpha, sign, CRIBS4, CRIBS5)
    p4 = [AZ.index(ch) for ch in p4s]
    free = [i for i in range(n) if fixed[i] is None]
    words = [w for w in VOCAB if 2 <= len(w) <= 10]
    weights = np.array([10 ** VOCAB[w] for w in words])
    cum = np.cumsum(weights / weights.sum())
    R = random.Random(seed)

    def lm(a):
        x = np.array(a)
        return float(C5[x[:-4], x[1:-3], x[2:-2], x[3:-1], x[4:]].sum())

    def total(a):
        b = [t[i][a[i]] for i in range(n)]
        s4 = "".join(AZ[v] for v in a)
        s5 = "".join(AZ[v] for v in b)
        return lm(a) + lm(b) + beta * (seg_score(s4) + seg_score(s5))

    cur = total(p4)
    best, best_p = cur, p4[:]
    for step in range(steps):
        T = 2.0 * (0.05 / 2.0) ** (step / steps)
        cand = p4[:]
        if R.random() < 0.5:
            cand[R.choice(free)] = R.randrange(26)
        else:
            w = words[int(np.searchsorted(cum, R.random()))]
            st = R.randrange(0, n - len(w) + 1)
            into5 = R.random() < 0.5
            ok = True
            for k, ch in enumerate(w):
                i = st + k
                v = tinv[i][AZ.index(ch)] if into5 else AZ.index(ch)
                if fixed[i] is not None and fixed[i] != v:
                    ok = False
                    break
                cand[i] = v
            if not ok:
                continue
        sc = total(cand)
        if sc >= cur or R.random() < math.exp((sc - cur) / T):
            p4, cur = cand, sc
            if cur > best:
                best, best_p = cur, p4[:]
    r4 = "".join(AZ[v] for v in best_p)
    r5 = "".join(AZ[t[i][v]] for i, v in enumerate(best_p))
    return r4, r5, best


def selftest():
    p4 = "THEDEADDROPLIESJUSTTOEASTNORTHEASTOFTHESQUAREANDSOUTHOFTHEGREATBERLINCLOCKWHEREALLTHECROWDSGATHER"
    p5 = "ITSBURIEDOUTTHERESOMEWHEREXTHEMESSAGEWASDELIVEREDTOTHEOLDSQUAREBERLINCLOCKANDTHECROWDSWAITEDTHERE"
    rnd = random.Random(2026)
    for an, A in (("KA", KA), ("AZ", AZ)):
        key = [rnd.randrange(26) for _ in range(97)]
        enc = lambda p: "".join(A[(A.index(ch) + k) % 26] for ch, k in zip(p, key))
        t0 = time.time()
        r4, r5, sc = polish(enc(p4), enc(p5), A, +1)
        print(f"polish {an}: K4 {sum(a == b for a, b in zip(r4, p4))}/97, "
              f"K5 {sum(a == b for a, b in zip(r5, p5))}/97  ({time.time() - t0:.0f}s)")
        print("   ", r4)
        print("   ", r5)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] != "selftest":
        c5 = sys.argv[1].upper()
        for an, A in (("AZ", AZ), ("KA", KA)):
            for name, sign in (("Vigenere/VarBeaufort", +1), ("Beaufort", -1)):
                r4, r5, sc = polish(K4, c5, A, sign)
                print(f"[{an} {name}] score {sc:.1f}\n  K4: {r4}\n  K5: {r5}")
    else:
        selftest()
