# -*- coding: utf-8 -*-
"""Exact Quagmire IV / keyword-mask tests on the EXTENDED vocabulary (vocab.txt + vocab_extra.txt).
P-role and C-role alphabets: plain keyword alphabets and keyword masks around AZ / KA tableaux.
Signature hashing (vectorised): within a key slot, C(c_i)-C(c_j) = +/-(P(p_i)-P(p_j))."""
import time

import numpy as np

from k4_q4_dict import AZ, KA, K4, CRIB, POS, keyed

words = [ln.split("\t")[0].strip() for ln in open("vocab.txt", encoding="utf-8")]
words += [ln.strip() for ln in open("vocab_extra.txt", encoding="utf-8")]
words = [ln.strip() for ln in open("vocab_surface.txt", encoding="utf-8") if ln.strip()] + words
words = [w for w in dict.fromkeys(words) if len(w) >= 3 and w.isalpha()]
kw = list(dict.fromkeys(keyed(w) for w in words))
print(f"words {len(words):,} -> distinct keyword alphabets {len(kw):,}", flush=True)

rows_P, rows_C, names_P, names_C = [], [], [], []
seenP, seenC = set(), set()


def addP(name, posmap):
    key = tuple(posmap)
    if key not in seenP:
        seenP.add(key); rows_P.append(posmap); names_P.append(name)


def addC(name, posmap):
    key = tuple(posmap)
    if key not in seenC:
        seenC.add(key); rows_C.append(posmap); names_C.append(name)


for T, tn in ((AZ, "AZ"), (KA, "KA")):
    addP(tn, [T.index(ch) for ch in AZ]); addC(tn, [T.index(ch) for ch in AZ])
for A in kw:
    addP(f"kw:{A[:10]}", [A.index(ch) for ch in AZ]); addC(f"kw:{A[:10]}", [A.index(ch) for ch in AZ])
    fwd = {AZ[i]: A[i] for i in range(26)}
    inv = {A[i]: AZ[i] for i in range(26)}
    for T, tn in ((AZ, "AZ"), (KA, "KA")):
        addP(f"mask({A[:8]})->{tn}", [T.index(fwd[x]) for x in AZ])
        addP(f"mask^-1({A[:8]})->{tn}", [T.index(inv[x]) for x in AZ])
        addC(f"{tn}->mask({A[:8]})", [T.index(inv[y]) for y in AZ])
        addC(f"{tn}->mask^-1({A[:8]})", [T.index(fwd[y]) for y in AZ])
Pm = np.array(rows_P, dtype=np.int16)
Cm = np.array(rows_C, dtype=np.int16)
print(f"P-role {len(Pm):,}  C-role {len(Cm):,}", flush=True)
pidx = {i: AZ.index(CRIB[i]) for i in POS}
cidx = {i: AZ.index(K4[i]) for i in POS}


def keys_of(M):
    M = np.ascontiguousarray((M % 26).astype(np.uint8))
    return M.view(np.dtype((np.void, M.shape[1]))).ravel()


t0 = time.time()
hits = []
for p in range(1, 24):
    first, pairs = {}, []
    for i in POS:
        r = i % p
        if r in first:
            pairs.append((first[r], i))
        else:
            first[r] = i
    if len(pairs) < 8:
        continue
    I = [i for i, _ in pairs]; J = [j for _, j in pairs]
    Ck = keys_of(Cm[:, [cidx[i] for i in I]] - Cm[:, [cidx[j] for j in J]])
    Cu = np.unique(Ck)
    Pd = Pm[:, [pidx[i] for i in I]] - Pm[:, [pidx[j] for j in J]]
    for form, sgn in (("Vig", 1), ("Beau", -1)):
        Pk = keys_of(sgn * Pd)
        common = np.intersect1d(Pk, Cu)
        for k in common:
            for n in np.nonzero(Pk == k)[0][:3]:
                for x in np.nonzero(Ck == k)[0][:3]:
                    hits.append((p, form, len(pairs), names_P[n], names_C[x]))
    print(f"period {p:2d} ({len(pairs)} checks): hits so far {len(hits)}  ({time.time() - t0:.0f}s)", flush=True)
print("\nconsistent (>= 8 checks):", hits[:20] if hits else "NONE")
