# -*- coding: utf-8 -*-
"""Calibrate k4_phrase_alph hits: (1) same join on random ciphertexts at the crib positions,
(2) decrypt each K4 hit, completing the unknown key slots by quadgram hill-climbing."""
import io
import random
import sys
from contextlib import redirect_stdout

import numpy as np

with redirect_stdout(io.StringIO()):
    import k4_phrase_alph as F
import ngram_big

Q = ngram_big.load()
AZ = F.AZ


def join(ct):
    cidx = {i: AZ.index(ct[i]) for i in F.POS}
    counts = {}
    for p in range(1, 27):
        first, pairs = {}, []
        for i in F.POS:
            if i % p in first:
                pairs.append((first[i % p], i))
            else:
                first[i % p] = i
        if len(pairs) < 8:
            continue
        I = [i for i, _ in pairs]; J = [j for _, j in pairs]
        Ck = F.keys_of(F.Cm[:, [cidx[i] for i in I]] - F.Cm[:, [cidx[j] for j in J]])
        Cu = np.unique(Ck)
        Pd = F.Pm[:, [F.pidx[i] for i in I]] - F.Pm[:, [F.pidx[j] for j in J]]
        n = 0
        for sgn in (1, -1):
            Pk = F.keys_of(sgn * Pd)
            common = np.intersect1d(Pk, Cu)
            n += len(common)
        counts[p] = n
    return counts


rnd = random.Random(21)
null = []
for t in range(12):
    fake = list(F.K4)
    for i in F.POS:
        fake[i] = rnd.choice(AZ)
    null.append(join("".join(fake)))
real = join(F.K4)
print("distinct consistent signatures per period:  K4  |  12 random ciphertexts")
for p in sorted(real):
    print(f"  period {p:2d}: K4 {real[p]:3d}  | random {[n[p] for n in null]}")


def qscore(s):
    idx = np.frombuffer(s.encode(), dtype=np.uint8).astype(np.int64) - 65
    return float(Q[((idx[:-3] * 26 + idx[1:-2]) * 26 + idx[2:-1]) * 26 + idx[3:]].sum())


print("\nK4 hits decrypted (unknown key slots completed by hill-climbing on quadgrams):")
for p, form, nchk, pn, cn in F.hits:
    P = F.Pm[F.names_P.index(pn)]; C = F.Cm[F.names_C.index(cn)]
    Pinv = {int(v): AZ[x] for x, v in enumerate(P)}
    sgn = 1 if form == "Vig" else -1
    key = {}
    for i in F.POS:
        key[i % p] = (int(C[AZ.index(F.K4[i])]) - sgn * int(P[AZ.index(F.CRIB[i])])) % 26
    free = [s for s in range(p) if s not in key]

    def dec(k):
        return "".join(Pinv.get((sgn * (int(C[AZ.index(c)]) - k[j % p])) % 26, "?") for j, c in enumerate(F.K4))
    if len(Pinv) < 26:
        print("  (mask not a bijection, skipped)", pn, cn); continue
    k = dict(key); k.update({s: 0 for s in free})
    best = qscore(dec(k))
    for _ in range(4):
        for s in free:
            for v in range(26):
                old = k[s]; k[s] = v
                sc = qscore(dec(k))
                if sc > best:
                    best = sc
                else:
                    k[s] = old
    txt = dec(k)
    print(f"  p={p} {form} {pn} | {cn}: {best / 94:.2f}/quadgram  {txt}")
print("  (English text scores about -4.6/quadgram on this model, random letters about -6.3)")
