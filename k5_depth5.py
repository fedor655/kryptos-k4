# -*- coding: utf-8 -*-
"""K4/K5 depth attack, v2: exact Viterbi with a 5-gram English model (stupid backoff to
4-grams), state = last 4 letters of P4 (456,976 states).  Same idea as k5_depth.py:
with a shared position-dependent key ('mask'), P5_i is a fixed function of P4_i.

usage: python k5_depth5.py selftest | <K5 ciphertext>
"""
import os
import random
import string
import sys
import time

import numpy as np

import ngram_big
import ngram_xl
from k5_depth import AZ, KA, K4, CRIBS4, CRIBS5

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE5 = os.path.join(HERE, "cond5.npy")


def build_cond5():
    letters = ngram_big.corpus() + "".join(
        __import__("re").sub(r"[^A-Z]", "", t.upper()) for t in ngram_xl.extra_texts())
    idx = np.frombuffer(letters.encode("ascii"), dtype=np.uint8).astype(np.int64) - 65
    q4 = ((idx[:-3] * 26 + idx[1:-2]) * 26 + idx[2:-1]) * 26 + idx[3:]
    q5 = q4[:-1] * 26 + idx[4:]
    c5 = np.bincount(q5, minlength=26 ** 5).astype(np.float64)
    c4 = np.bincount(q4, minlength=26 ** 4).astype(np.float64)
    c3 = np.bincount(((idx[:-2] * 26 + idx[1:-1]) * 26 + idx[2:]), minlength=26 ** 3).astype(np.float64)
    # conditional log10 P(e | abcd) with stupid backoff to P(e | bcd), floor
    p4 = np.log10((c4.reshape(-1, 26) + 0.01) / (c3[:, None] + 0.26))          # P(d|abc) table indexed [abc, d]
    ctx4 = c4                                                                  # counts of abcd
    cond = np.empty(26 ** 5, dtype=np.float32)
    c5r = c5.reshape(26 ** 4, 26)
    with np.errstate(divide="ignore"):
        direct = np.log10(c5r / np.maximum(ctx4[:, None], 1))
    back = np.log10(0.4) + p4[np.arange(26 ** 4) % 26 ** 3]                    # P(e | bcd) for context abcd
    cond = np.where(c5r > 0, direct, back).astype(np.float32).reshape(-1)
    np.save(CACHE5, cond)
    return len(letters)


def load_cond5():
    t8 = os.path.join(HERE, "cond5_text8.npy")           # text8, 83M letters (lm_text8.py): 2.54 b/c on news vs 2.79
    if os.path.exists(t8):
        return np.load(t8).reshape(26, 26, 26, 26, 26)
    wiki = os.path.join(HERE, "cond5_wiki.npy")          # Wikipedia-prose model (lm_wiki.py): +5 letters on self-test
    if os.path.exists(wiki):
        return np.load(wiki).reshape(26, 26, 26, 26, 26)
    if not os.path.exists(CACHE5):
        n = build_cond5()
        print(f"5-gram model built from {n:,} letters", flush=True)
    return np.load(CACHE5).reshape(26, 26, 26, 26, 26)


C5 = None


def viterbi5(c4, c5, alpha, sign, cribs4, cribs5):
    global C5
    if C5 is None:
        C5 = load_cond5()
    n = len(c4)
    ai = np.array([alpha.index(ch) for ch in AZ])
    delta = [(alpha.index(a) - alpha.index(b)) % 26 for a, b in zip(c4, c5)]
    t = np.array([[AZ.index(alpha[(ai[x] - sign * delta[i]) % 26]) for x in range(26)] for i in range(n)])
    allowed = np.ones((n, 26), dtype=bool)
    for s, w in cribs4:
        for k, ch in enumerate(w):
            allowed[s + k] = False
            allowed[s + k, AZ.index(ch)] = True
    for s, w in cribs5:
        for k, ch in enumerate(w):
            allowed[s + k] &= (t[s + k] == AZ.index(ch))
    pen = np.where(allowed, 0.0, -1e9).astype(np.float32)
    V = (pen[0][:, None, None, None] + pen[1][None, :, None, None] +
         pen[2][None, None, :, None] + pen[3][None, None, None, :]).astype(np.float32)
    back = []
    for i in range(4, n):
        q5 = C5[np.ix_(t[i - 4], t[i - 3], t[i - 2], t[i - 1], t[i])]
        tot = V[..., None] + C5 + q5 + pen[i][None, None, None, None, :]
        arg = tot.argmax(axis=0)
        V = np.take_along_axis(tot, arg[None], axis=0)[0]
        back.append(arg.astype(np.int8))
    b, c, d, e = np.unravel_index(V.argmax(), V.shape)
    seq = [e, d, c, b]
    for i in range(n - 1, 3, -1):
        a = back[i - 4][b, c, d, e]
        seq.append(a)
        b, c, d, e = a, b, c, d
    p4i = seq[::-1]
    return "".join(AZ[x] for x in p4i), "".join(AZ[t[i][x]] for i, x in enumerate(p4i))


def selftest():
    from k5_depth import selftest as _st  # noqa: F401  (same planted texts)
    p4 = "THEDEADDROPLIESJUSTTOEASTNORTHEASTOFTHESQUAREANDSOUTHOFTHEGREATBERLINCLOCKWHEREALLTHECROWDSGATHER"
    p5 = "ITSBURIEDOUTTHERESOMEWHEREXTHEMESSAGEWASDELIVEREDTOTHEOLDSQUAREBERLINCLOCKANDTHECROWDSWAITEDTHERE"
    rnd = random.Random(2026)
    for an, A in (("KA", KA), ("AZ", AZ)):
        key = [rnd.randrange(26) for _ in range(97)]
        enc = lambda p: "".join(A[(A.index(ch) + k) % 26] for ch, k in zip(p, key))
        t0 = time.time()
        r4, r5 = viterbi5(enc(p4), enc(p5), A, +1, CRIBS4, CRIBS5)
        ok = sum(a == b for a, b in zip(r4, p4))
        print(f"selftest {an}: K4 {ok}/97, K5 {sum(a == b for a, b in zip(r5, p5))}/97  ({time.time() - t0:.0f}s)")
        print("   ", r4)
        print("   ", r5)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] != "selftest":
        c5 = sys.argv[1].upper()
        for an, A in (("AZ", AZ), ("KA", KA)):
            for name, sign in (("Vigenere/VarBeaufort", +1), ("Beaufort", -1)):
                r4, r5 = viterbi5(K4, c5, A, sign, CRIBS4, CRIBS5)
                print(f"[{an} {name}]\n  K4: {r4}\n  K5: {r5}")
    else:
        selftest()
