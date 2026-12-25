# -*- coding: utf-8 -*-
"""K4/K5 'depth' attack: two 97-letter messages enciphered with the SAME position-dependent key.

If c4_i = E(p4_i, k_i) and c5_i = E(p5_i, k_i) in a tableau with alphabet A, the key cancels:
    Vigenere / VarBeaufort:  idx(p5_i) = idx(p4_i) - (idx(c4_i) - idx(c5_i))
    Beaufort:                idx(p5_i) = idx(p4_i) + (idx(c4_i) - idx(c5_i))
so P5 is a fixed function of P4.  An exact Viterbi search over P4 (state = last 3 letters)
maximises quadgram(P4) + quadgram(P5) subject to the cribs - no key needed at all,
even if the key is an arbitrary hand-made chart.

usage:  python k5_depth.py selftest
        python k5_depth.py <K5 ciphertext, 97 letters>
"""
import random
import string
import sys

import numpy as np

import ngram
import ngram_big

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
K4 = ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSS"
      "EKZZWATJKLUDIAWINFBNYPVTTMZFPKWGDKZXTJCDIGKU"
      "HUAUEKCAR")
CRIBS4 = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
CRIBS5 = [(63, "BERLINCLOCK")]          # Sanborn: BERLINCLOCK in the same position in K5
QG = (ngram_big.load() if "--small" not in sys.argv else ngram.load()).reshape(26, 26, 26, 26)


def viterbi_depth(c4, c5, alpha, sign, cribs4, cribs5):
    n = len(c4)
    ai = np.array([alpha.index(ch) for ch in AZ])           # letter -> alphabet index
    delta = [(alpha.index(a) - alpha.index(b)) % 26 for a, b in zip(c4, c5)]
    # t[i][x] = P5 letter (AZ index) when P4 letter is x at position i
    t = np.array([[AZ.index(alpha[(ai[x] - sign * delta[i]) % 26]) for x in range(26)] for i in range(n)])
    allowed = np.ones((n, 26), dtype=bool)
    for s, w in cribs4:
        for k, ch in enumerate(w):
            allowed[s + k] = False
            allowed[s + k, AZ.index(ch)] = True
    for s, w in cribs5:
        for k, ch in enumerate(w):
            want = AZ.index(ch)
            allowed[s + k] &= (t[s + k] == want)
    NEG = -1e9
    pen = np.where(allowed, 0.0, NEG)
    V = pen[0][:, None, None] + pen[1][None, :, None] + pen[2][None, None, :]
    back = []
    for i in range(3, n):
        q4 = QG
        q5 = QG[np.ix_(t[i - 3], t[i - 2], t[i - 1], t[i])]
        tot = V[:, :, :, None] + q4 + q5 + pen[i][None, None, None, :]
        arg = tot.argmax(axis=0)
        V = np.take_along_axis(tot, arg[None], axis=0)[0]
        back.append(arg.astype(np.int8))
    b, c, d = np.unravel_index(V.argmax(), V.shape)    # letters at n-3, n-2, n-1
    seq = [d, c, b]
    for i in range(n - 1, 2, -1):                         # back[i-3][b,c,d] = best letter at i-3
        a = back[i - 3][b, c, d]
        seq.append(a)
        b, c, d = a, b, c
    p4_idx = seq[::-1]
    p4 = "".join(AZ[x] for x in p4_idx)
    p5 = "".join(AZ[t[i][x]] for i, x in enumerate(p4_idx))
    return p4, p5, float(V.max())


def attack(c5, verbose=True):
    assert len(c5) == 97 and c5.isalpha(), "K5 must be 97 letters"
    same = sum(a == b for a, b in zip(K4[63:74], c5[63:74]))
    print(f"K5 letters 64-74: {c5[63:74]}  vs K4 {K4[63:74]}  ({same}/11 identical)")
    # with a shared mask, identical cipher letters mean identical plain letters
    eq = "".join("|" if a == b else "." for a, b in zip(K4, c5))
    runs, i = [], 0
    while i < 97:
        if eq[i] == "|":
            j = i
            while j < 97 and eq[j] == "|":
                j += 1
            if j - i >= 3:
                runs.append((i + 1, j, K4[i:j]))
            i = j
        else:
            i += 1
    print(f"identical letters K4/K5 ({eq.count('|')}/97; chance ~4):\n  {K4}\n  {eq}\n  {c5}")
    print("  runs of >= 3 identical letters (1-based positions):", runs or "none")
    # null baseline: how English-like can the decoder make RANDOM 'K5' strings look?
    rnd = random.Random(97)
    null = []
    for _ in range(5):
        fake = "".join(rnd.choice(AZ) for _ in range(97))
        fake = fake[:63] + K4[63:74] + fake[74:]
        for A in (AZ, KA):
            for sign in (+1, -1):
                q4, q5, _ = viterbi_depth(K4, fake, A, sign, CRIBS4, CRIBS5)
                null.append(ngram.score(q4) + ngram.score(q5))
    print(f"null baseline (random K5, best tableau each): mean {np.mean(null):.1f}, max {max(null):.1f}"
          " -> a real shared mask should score clearly ABOVE this and read as sense")
    res = []
    for an, A in (("AZ", AZ), ("KA", KA)):
        for name, sign in (("Vigenere/VarBeaufort", +1), ("Beaufort", -1)):
            p4, p5, sc = viterbi_depth(K4, c5, A, sign, CRIBS4, CRIBS5)
            res.append((ngram.score(p4) + ngram.score(p5), an, name, p4, p5))
    res.sort(reverse=True)
    for s, an, name, p4, p5 in res:
        print(f"\n[{an} {name}] joint score {s:.1f}  (two English texts ~ -870, random ~ -1380)")
        print("  K4:", p4)
        print("  K5:", p5)
    # same method but DIFFERENT key: joint exact tests on K4 + K5 cribs (k5_joint.py)
    try:
        import k5_joint
        alph, names = k5_joint.build_alphabets()
        texts = [(K4, k5_joint.CRIB4), (c5, k5_joint.CRIB5)]
        print("\n=== joint K4+K5 tests (same alphabets, different keys) ===")
        print("general periodic, per text (period, checks) alive:", k5_joint.general_periodic_joint(texts))
        jh = k5_joint.joint_signature_test(texts, alph, names)
        print("keyword/mask Quagmire systems consistent with BOTH texts:", jh[:30] if jh else "NONE")
    except Exception as exc:          # never let the joint stage break the depth attack
        print("joint stage skipped:", exc)
    # stronger 5-gram decoder (k5_depth5.py) on the two most promising tableau models
    import k5_depth5
    print("\n=== 5-gram decoder (more accurate) on the two best models ===")
    for s, an, name, _, _ in res[:2]:
        A = AZ if an == "AZ" else KA
        sign = +1 if name.startswith("Vigenere") else -1
        p4, p5 = k5_depth5.viterbi5(K4, c5, A, sign, CRIBS4, CRIBS5)
        print(f"\n[{an} {name}, 5-gram]")
        print("  K4:", p4)
        print("  K5:", p5)
    return res


def selftest():
    p4 = "THEDEADDROPLIESJUSTTOEASTNORTHEASTOFTHESQUAREANDSOUTHOFTHEGREATBERLINCLOCKWHEREALLTHECROWDSGATHER"
    p5 = "ITSBURIEDOUTTHERESOMEWHEREXTHEMESSAGEWASDELIVEREDTOTHEOLDSQUAREBERLINCLOCKANDTHECROWDSWAITEDTHERE"
    assert len(p4) == len(p5) == 97 and p5[63:74] == "BERLINCLOCK"
    rnd = random.Random(2026)
    for an, A in (("KA", KA), ("AZ", AZ)):
        key = [rnd.randrange(26) for _ in range(97)]          # arbitrary hand-made key
        enc = lambda p: "".join(A[(A.index(ch) + k) % 26] for ch, k in zip(p, key))
        c4, c5 = enc(p4), enc(p5)
        r4, r5, _ = viterbi_depth(c4, c5, A, +1, CRIBS4, CRIBS5)
        ok4 = sum(a == b for a, b in zip(r4, p4))
        ok5 = sum(a == b for a, b in zip(r5, p5))
        print(f"selftest {an}-Vigenere, random key: K4 {ok4}/97, K5 {ok5}/97")
        print("   ", r4)
        print("   ", r5)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] != "selftest":
        attack(sys.argv[1].upper())
    else:
        selftest()
