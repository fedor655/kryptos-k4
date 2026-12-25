# -*- coding: utf-8 -*-
"""Quagmire IV with TRANSPOSED keyword alphabets (keyword+rest written in rows of the keyword's width,
read by columns: natural order or alphabetical order of the keyword letters) together with the ordinary
keyword/phrase alphabets (rest AZ or KA).  Exact signature join over all (plain, cipher) pairs, periods with
>= 8 checks; null = the same join on random ciphertext letters at the crib positions."""
import io
import random
import sys
import time
from contextlib import redirect_stdout

import numpy as np

with redirect_stdout(io.StringIO()):
    import k4_phrase_alph as F
from k4_q4_dict import AZ, KA, K4, CRIB, POS


def transposed(base, kw):
    m = len(kw)
    rows = [base[i:i + m] for i in range(0, 26, m)]
    cols = ["".join(r[c] for r in rows if c < len(r)) for c in range(m)]
    nat = "".join(cols)
    order = sorted(range(m), key=lambda c: (kw[c], c))
    alph = "".join(cols[c] for c in order)
    return nat, alph


alphs = dict(F.alphs)                      # alphabet -> name (keywords + phrases, rest AZ/KA)
added = 0
for A, name in list(F.alphs.items()):
    if not name.startswith("kw:"):
        continue
    w = name[3:].split("/")[0]
    kw = "".join(dict.fromkeys(ch for ch in w if ch.isalpha()))
    if len(kw) < 3 or len(kw) > 13:
        continue
    for v, T in zip(("colnat", "colalpha"), transposed(A, kw)):
        if T not in alphs:
            alphs[T] = f"{name}/{v}"; added += 1
print(f"alphabets: {len(alphs):,} (transposed added {added:,})", flush=True)
names = list(alphs.values())
M = np.array([[A.index(ch) for ch in AZ] for A in alphs], dtype=np.int16)    # posmap
pidx = {i: AZ.index(CRIB[i]) for i in POS}


def keys_of(X):
    X = np.ascontiguousarray((X % 26).astype(np.uint8))
    return X.view(np.dtype((np.void, X.shape[1]))).ravel()


def join(ct):
    cidx = {i: AZ.index(ct[i]) for i in POS}
    hits = []
    for p in range(1, 27):
        first, pairs = {}, []
        for i in POS:
            if i % p in first:
                pairs.append((first[i % p], i))
            else:
                first[i % p] = i
        if len(pairs) < 8:
            continue
        I = [i for i, _ in pairs]; J = [j for _, j in pairs]
        Ck = keys_of(M[:, [cidx[i] for i in I]] - M[:, [cidx[j] for j in J]])
        Cu = np.unique(Ck)
        Pd = M[:, [pidx[i] for i in I]] - M[:, [pidx[j] for j in J]]
        for form, sgn in (("Vig", 1), ("Beau", -1)):
            Pk = keys_of(sgn * Pd)
            for k in np.intersect1d(Pk, Cu):
                for n in np.nonzero(Pk == k)[0][:2]:
                    for x in np.nonzero(Ck == k)[0][:2]:
                        hits.append((p, form, len(pairs), names[n], names[x]))
    return hits


t0 = time.time()
real = join(K4)
print(f"K4: {len(real)} consistent (plain, cipher) alphabet pairs  ({time.time() - t0:.0f}s)", flush=True)
for h in real[:12]:
    print("  ", h)
rnd = random.Random(5)
nulls = []
for _ in range(6):
    fake = "".join(rnd.choice(AZ) if i in CRIB else K4[i] for i in range(97))
    nulls.append(len(join(fake)))
print("random ciphertexts:", nulls, flush=True)
