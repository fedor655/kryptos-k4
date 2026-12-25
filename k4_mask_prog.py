# -*- coding: utf-8 -*-
"""Kryptos K4 - PROGRESSIVE key (keyword shifted by d after every pass, start offset o) on top of
the same 54k composite alphabets (keyword masks around AZ / KA tableaux), exact, vectorised.
Slot pairs (i, j):  Vig:  C(c_i) - C(c_j) = P(p_i) - P(p_j) + d*(b_i - b_j)
                    Beau: C(c_i) - C(c_j) = P(p_j) - P(p_i) + d*(b_i - b_j),  b = floor((pos+o)/p)."""
import time

import numpy as np

import k4_mask_q as MQ           # builds P_LIST / C_LIST (prints their sizes)

AZ, K4, CRIB, POS = MQ.AZ, MQ.K4, MQ.CRIB, MQ.POS
Pm = np.array([[pm[ch] for ch in AZ] for _, pm in MQ.P_LIST], dtype=np.int16)
Cm = np.array([[cm[ch] for ch in AZ] for _, cm in MQ.C_LIST], dtype=np.int16)
pidx = {i: AZ.index(CRIB[i]) for i in POS}
cidx = {i: AZ.index(K4[i]) for i in POS}


def rows_to_keys(M):
    M = np.ascontiguousarray(M.astype(np.uint8))
    return M.view(np.dtype((np.void, M.shape[1]))).ravel()


t0 = time.time()
hits = []
for p in range(2, 24):
    first, pairs = {}, []
    for i in POS:
        r = i % p
        if r in first:
            pairs.append((first[r], i))
        else:
            first[r] = i
    if len(pairs) < 6:
        continue
    I = np.array([i for i, _ in pairs]); J = np.array([j for _, j in pairs])
    Csig = (Cm[:, [cidx[i] for i in I]] - Cm[:, [cidx[j] for j in J]]) % 26
    Ckeys = rows_to_keys(Csig)
    Cuniq = np.unique(Ckeys)
    Pdiff = (Pm[:, [pidx[i] for i in I]] - Pm[:, [pidx[j] for j in J]]) % 26
    for o in range(p):
        db = ((I + o) // p - (J + o) // p)
        for d in range(1, 26):
            for form, sgn in (("Vig", 1), ("Beau", -1)):
                Pkeys = rows_to_keys((sgn * Pdiff + d * db[None, :]) % 26)
                common = np.intersect1d(Pkeys, Cuniq)
                for k in common:
                    for n in np.nonzero(Pkeys == k)[0]:
                        for x in np.nonzero(Ckeys == k)[0]:
                            hits.append((p, o, d, form, MQ.P_LIST[n][0], MQ.C_LIST[x][0]))
    print(f"period {p:2d} ({len(pairs)} checks) done, hits so far {len(hits)}  ({time.time() - t0:.0f}s)", flush=True)
print("\nconsistent progressive-key systems:", hits[:20] if hits else "NONE")
