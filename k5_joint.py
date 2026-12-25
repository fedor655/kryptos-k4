# -*- coding: utf-8 -*-
"""K4 + K5 joint exact tests, for the case 'same method (same alphabets), DIFFERENT keys'.
Each text keeps its own key slots; alphabets are shared, so constraints from both texts add up.

  python k5_joint.py selftest
  python k5_joint.py <K5 ciphertext>          (K5 crib assumed: BERLINCLOCK at 64-74)
"""
import itertools
import random
import string
import sys
import time

import numpy as np

from k4_q4_dict import keyed

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
K4 = ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSS"
      "EKZZWATJKLUDIAWINFBNYPVTTMZFPKWGDKZXTJCDIGKU"
      "HUAUEKCAR")
CRIB4 = {21 + i: ch for i, ch in enumerate("EASTNORTHEAST")}
CRIB4.update({63 + i: ch for i, ch in enumerate("BERLINCLOCK")})
CRIB5 = {63 + i: ch for i, ch in enumerate("BERLINCLOCK")}


def build_alphabets():
    words = [ln.split("\t")[0].strip() for ln in open("vocab.txt", encoding="utf-8")]
    try:
        words += [ln.strip() for ln in open("vocab_extra.txt", encoding="utf-8")]
    except FileNotFoundError:
        pass
    words = """KRYPTOS PALIMPSEST ABSCISSA SHADOW MEDUSA BERLIN CLOCK BERLINCLOCK EASTNORTHEAST""".split() + words
    kw = list(dict.fromkeys(keyed(w) for w in words if len(w) >= 3 and w.isalpha()))
    rows, names, seen = [], [], set()
    for A in [AZ, KA] + kw:
        pm = tuple(A.index(ch) for ch in AZ)
        if pm not in seen:
            seen.add(pm); rows.append(pm); names.append(A[:12])
        fwd = {AZ[i]: A[i] for i in range(26)}
        for T in (AZ, KA):
            for m in ({x: T.index(fwd[x]) for x in AZ}, {A[i]: T.index(AZ[i]) for i in range(26)}):
                pm = tuple(m[ch] for ch in AZ)
                if pm not in seen:
                    seen.add(pm); rows.append(pm); names.append(f"mask:{A[:8]}/{'KA' if T == KA else 'AZ'}")
    return np.array(rows, dtype=np.int16), names


def keys_of(M):
    M = np.ascontiguousarray((M % 26).astype(np.uint8))
    return M.view(np.dtype((np.void, M.shape[1]))).ravel()


def slot_pairs(crib, p):
    first, pairs = {}, []
    for i in sorted(crib):
        r = i % p
        if r in first:
            pairs.append((first[r], i))
        else:
            first[r] = i
    return pairs


def joint_signature_test(texts, alph, names, periods=range(1, 27), min_checks=8):
    """texts: list of (ciphertext, crib dict). Same P and C alphabets for all texts, own key per text."""
    hits = []
    for p in periods:
        colsP, colsC = [], []
        for ct, crib in texts:
            for i, j in slot_pairs(crib, p):
                colsP.append((AZ.index(crib[i]), AZ.index(crib[j])))
                colsC.append((AZ.index(ct[i]), AZ.index(ct[j])))
        if len(colsP) < min_checks:
            continue
        Ck = keys_of(np.stack([alph[:, a] - alph[:, b] for a, b in colsC], axis=1))
        Cu = np.unique(Ck)
        Pd = np.stack([alph[:, a] - alph[:, b] for a, b in colsP], axis=1)
        for form, sgn in (("Vig", 1), ("Beau", -1)):
            Pk = keys_of(sgn * Pd)
            for k in np.intersect1d(Pk, Cu):
                for n in np.nonzero(Pk == k)[0][:3]:
                    for x in np.nonzero(Ck == k)[0][:3]:
                        hits.append((p, form, len(colsP), names[n], names[x]))
    return hits


def general_periodic_joint(texts, periods=range(1, 61)):
    """any alphabet per key slot, SAME slot alphabets for both texts only if keys equal -> here keys differ,
    so each text is tested on its own; returns per-text alive periods with checks."""
    out = []
    for ct, crib in texts:
        alive = []
        for L in periods:
            ok, checks = True, 0
            for a, b in itertools.combinations(sorted(crib), 2):
                if (b - a) % L:
                    continue
                sp, sc = crib[a] == crib[b], ct[a] == ct[b]
                if sp or sc:
                    checks += 1
                    ok &= sp == sc
            if ok and checks:
                alive.append((L, checks))
        out.append(alive)
    return out


def selftest(alph, names):
    rnd = random.Random(11)
    p4 = "THEDEADDROPLIESJUSTTOEASTNORTHEASTOFTHESQUAREANDSOUTHOFTHEGREATBERLINCLOCKWHEREALLTHECROWDSGATHER"
    p5 = "ITSBURIEDOUTTHERESOMEWHEREXTHEMESSAGEWASDELIVEREDTOTHEOLDSQUAREBERLINCLOCKANDTHECROWDSWAITEDTHERE"
    PA, CA, L = keyed("SHADOW"), keyed("MEDUSA"), 11
    def enc(pt, key):
        return "".join(CA[(PA.index(ch) + key[i % L]) % 26] for i, ch in enumerate(pt))
    c4 = enc(p4, [rnd.randrange(26) for _ in range(L)])
    c5 = enc(p5, [rnd.randrange(26) for _ in range(L)])
    crib4 = {i: p4[i] for i in CRIB4}
    crib5 = {i: p5[i] for i in CRIB5}
    single = joint_signature_test([(c4, crib4)], alph, names, periods=[L])
    joint = joint_signature_test([(c4, crib4), (c5, crib5)], alph, names, periods=[L])
    planted = lambda h: h[3].startswith(PA[:12]) and h[4].startswith(CA[:12])
    print(f"selftest (planted SHADOW/MEDUSA Quagmire IV, period 11, different keys):")
    print(f"   K4-only test: {len(single)} hits, planted found: {any(planted(h) for h in single)}")
    print(f"   joint K4+K5 test: {len(joint)} hits, planted found: {any(planted(h) for h in joint)}")


if __name__ == "__main__":
    t0 = time.time()
    alph, names = build_alphabets()
    print(f"alphabets (keyword + masks, shared for both texts): {len(alph):,}  ({time.time() - t0:.0f}s)")
    if len(sys.argv) < 2 or sys.argv[1] == "selftest":
        selftest(alph, names)
    else:
        k5 = sys.argv[1].upper()
        assert len(k5) == 97 and k5.isalpha()
        texts = [(K4, CRIB4), (k5, CRIB5)]
        print("general periodic, any alphabets, per text (period, checks) alive:", general_periodic_joint(texts))
        hits = joint_signature_test(texts, alph, names)
        print("JOINT keyword/mask Quagmire systems consistent with K4 AND K5 cribs:", hits[:30] if hits else "NONE")
