# -*- coding: utf-8 -*-
"""Running key from an English text + a keyword-mixed tableau (the 'hand table').
For each alphabet A (keywords + sculpture phrases, rest AZ or KA) and each way of building the tableau
   (plain,cipher) in {(A,A),(A,AZ),(A,KA),(AZ,A),(KA,A)} x {Vig,Beau,VarBeau} x key indicator in {AZ,KA,A}
derive the key letters at the 24 crib positions and score the two key fragments (13 and 11 letters) as English
(quadgrams).  Compare the best K4 score with the best over the same number of RANDOM alphabets."""
import io
import random
import string
import time
from contextlib import redirect_stdout

import numpy as np

import ngram_big
from kryptos_text import K4

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
Q = ngram_big.load().astype(np.float32)
CRIB = {21 + i: ch for i, ch in enumerate("EASTNORTHEAST")}
CRIB.update({63 + i: ch for i, ch in enumerate("BERLINCLOCK")})
POS = sorted(CRIB)
p_az = np.array([AZ.index(CRIB[i]) for i in POS])
c_az = np.array([AZ.index(K4[i]) for i in POS])
F1 = list(range(0, 13)); F2 = list(range(13, 24))      # fragment index ranges inside POS order


def keyed_rest(w, rest):
    out = ""
    for ch in w + rest:
        if ch.isalpha() and ch not in out:
            out += ch
    return out


def alphabets():
    with redirect_stdout(io.StringIO()):
        import k4_phrase_alph as F
    return list(F.alphs.items())


def frag_scores(letters):                     # letters: (M, 24) int array of key letters (AZ index)
    s = np.zeros(letters.shape[0], dtype=np.float32)
    for fr in (F1, F2):
        x = letters[:, fr]
        for j in range(len(fr) - 3):
            s += Q[((x[:, j] * 26 + x[:, j + 1]) * 26 + x[:, j + 2]) * 26 + x[:, j + 3]]
    return s


def evaluate(alph_list):
    A = np.array([[AZ.index(ch) for ch in a] for a in alph_list], dtype=np.int64)      # A[m, pos] = letter
    Ainv = np.argsort(A, axis=1)                                                       # Ainv[m, letter] = pos
    AZv = np.arange(26); KAv = np.array([AZ.index(ch) for ch in KA]); KAinv = np.argsort(KAv)
    M = len(alph_list)
    best = np.full(M, -1e9, dtype=np.float32); bestv = np.zeros(M, dtype=np.int64)
    variants = []
    vid = 0
    for pname in ("A", "AZ", "KA"):
        for cname in ("A", "AZ", "KA"):
            if pname != "A" and cname != "A":
                continue
            if pname == "A" and cname == "A":
                pass
            Pi = Ainv[:, p_az] if pname == "A" else np.broadcast_to((AZv if pname == "AZ" else KAinv)[p_az], (M, 24))
            Ci = Ainv[:, c_az] if cname == "A" else np.broadcast_to((AZv if cname == "AZ" else KAinv)[c_az], (M, 24))
            for form, k in (("Vig", (Ci - Pi) % 26), ("Beau", (Ci + Pi) % 26), ("VBeau", (Pi - Ci) % 26)):
                for ind in ("AZ", "KA", "A"):
                    if ind == "A":
                        letters = np.take_along_axis(A, k, axis=1)
                    else:
                        letters = (AZv if ind == "AZ" else KAv)[k]
                    sc = frag_scores(letters)
                    upd = sc > best
                    best[upd] = sc[upd]; bestv[upd] = vid
                    variants.append((pname, cname, form, ind))
                    vid += 1
    return best, bestv, variants


t0 = time.time()
named = alphabets()
names = [n for _, n in named]
alph = [a for a, _ in named]
best, bestv, variants = evaluate(alph)
order = np.argsort(-best)
print(f"alphabets: {len(alph):,}  x {len(variants)} tableau variants  ({time.time() - t0:.0f}s)")
print("English fragments would score about", end=" ")
eng = np.array([[AZ.index(ch) for ch in "THEWALLWASOPEN" [:13] + "ANDTHECLOCKST"[:11]]])
print(f"{float(frag_scores(eng)[0]):.1f}; top K4 candidates:")
for m in order[:8]:
    pn, cn, form, ind = variants[bestv[m]]
    A = alph[m]
    # reconstruct fragments for display
    Pi = [(A if pn == "A" else (AZ if pn == "AZ" else KA)).index(CRIB[i]) for i in POS]
    Ci = [(A if cn == "A" else (AZ if cn == "AZ" else KA)).index(K4[i]) for i in POS]
    ks = [((c - p) if form == "Vig" else (c + p) if form == "Beau" else (p - c)) % 26 for p, c in zip(Pi, Ci)]
    N = A if ind == "A" else (AZ if ind == "AZ" else KA)
    frag = "".join(N[k] for k in ks)
    print(f"  {best[m]:7.1f}  {names[m]:28s} plain={pn} cipher={cn} {form:5s} ind={ind}:  {frag[:13]} / {frag[13:]}")

rnd = np.random.default_rng(7)
rand_alph = ["".join(np.array(list(AZ))[rnd.permutation(26)]) for _ in range(len(alph))]
rb, _, _ = evaluate(rand_alph)
print(f"NULL ({len(rand_alph):,} random alphabets): best {rb.max():.1f}, 99.9th pct {np.percentile(rb, 99.9):.1f}; "
      f"K4 best {best.max():.1f}  ({time.time() - t0:.0f}s)")
