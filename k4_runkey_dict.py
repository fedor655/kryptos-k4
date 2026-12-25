# -*- coding: utf-8 -*-
"""Kryptos K4 - running-key (book) cipher with an UNKNOWN keyword-mixed tableau.

If the key is English text, the key fragments forced by the cribs must read like English -
but only once the right tableau alphabet is used.  Try ~20k dictionary words as the
alphabet keyword (K1/K2 style: dedupe keyword + rest of alphabet), 5 alphabet layouts,
3 tableau models, 2 key-letter namings.  Then decode the best candidates exactly
(Viterbi: plaintext AND key both English) to see whether anything real appears.
"""
import collections
import os
import re
import string
import sys
import tokenize

import numpy as np

import ngram_big

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
K4 = ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSS"
      "EKZZWATJKLUDIAWINFBNYPVTTMZFPKWGDKZXTJCDIGKU"
      "HUAUEKCAR")
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
CRIB = {s + i: ch for s, w in CRIBS for i, ch in enumerate(w)}
POS = sorted(CRIB)
QG = ngram_big.load()
QG4 = QG.reshape(26, 26, 26, 26)
KEYF = {"Vig": lambda c, p: (c - p) % 26, "Beau": lambda c, p: (c + p) % 26, "VBeau": lambda c, p: (p - c) % 26}


def words(limit=20000):
    cnt = collections.Counter()
    from pydoc_data.topics import topics
    for t in topics.values():
        cnt.update(w.upper() for w in re.findall(r"[A-Za-z]{3,15}", t))
    root = os.path.join(sys.base_prefix, "Lib")
    for dp, dn, fns in os.walk(root):
        dn[:] = [d for d in dn if d not in ("test", "tests", "idle_test", "site-packages", "__pycache__")]
        for fn in fns:
            if fn.endswith(".py"):
                try:
                    with open(os.path.join(dp, fn), "rb") as f:
                        for tok in tokenize.tokenize(f.readline):
                            if tok.type == tokenize.COMMENT or (
                                    tok.type == tokenize.STRING and tok.string.lstrip("rbuRBU")[:3] in ('"""', "'''")):
                                cnt.update(w.upper() for w in re.findall(r"[a-z]{3,15}", tok.string))
                except Exception:
                    pass
    return [w for w, _ in cnt.most_common(limit)]


def keyed(w):
    out = ""
    for ch in w + AZ:
        if ch not in out:
            out += ch
    return out


def frag_score(idx):
    a = np.asarray(idx)
    q = ((a[:-3] * 26 + a[1:-2]) * 26 + a[2:-1]) * 26 + a[3:]
    return float(QG[q].mean())


THEMATIC = """KRYPTOS PALIMPSEST ABSCISSA BERLIN CLOCK BERLINCLOCK EASTNORTHEAST SANBORN SCHEIDT
LANGLEY WEBSTER SHADOW LUCID IQLUSION UNDERGRUUND DESPARATLY LAYERTWO WELTZEITUHR URANIA EGYPT
CARTER TUTANKHAMUN COMPASS LODESTONE MAGNETIC DIGETAL VIRTUALLY INVISIBLE POSITION MASK MASKING
ENIGMA ANTIPODES MESSAGE DELIVERY ALEXANDERPLATZ CHECKPOINT CHARLIE WALL FREEDOM""".split()

if __name__ == "__main__":
    wl = list(dict.fromkeys(THEMATIC + words()))
    print(f"keywords: {len(wl):,}")
    # reference: English vs random fragment pairs (13 + 11 letters)
    import random
    rnd = random.Random(1)
    ref = ("BETWEENSUBTLESHADINGANDTHEABSENCEOFLIGHTLIESTHENUANCEOFIQLUSION"
           "SLOWLYDESPARATLYSLOWLYTHEREMAINSOFPASSAGEDEBRISTHATENCUMBEREDTHELOWERPARTOFTHEDOORWAY")
    eng = sorted((frag_score([AZ.index(c) for c in ref[a:a + 13]]) + frag_score([AZ.index(c) for c in ref[b:b + 11]])) / 2
                 for a, b in ((rnd.randrange(len(ref) - 13), rnd.randrange(len(ref) - 11)) for _ in range(2000)))
    print(f"English fragment pairs: median {eng[1000]:.2f}, 5th pct {eng[100]:.2f}")

    results = []
    for w in wl:
        A = keyed(w)
        for lay, (PA, CA) in (("Q3", (A, A)), ("Q1", (A, AZ)), ("Q2", (AZ, A)), ("Q4a", (A, KA)), ("Q4b", (KA, A))):
            for m, g in KEYF.items():
                shifts = [g(CA.index(K4[i]), PA.index(CRIB[i])) for i in POS]
                for nn, N in (("tab", A), ("AZ", AZ)):
                    k = [AZ.index(N[s]) for s in shifts]
                    sc = (frag_score(k[:13]) + frag_score(k[13:])) / 2
                    results.append((sc, w, lay, m, nn))
    results.sort(reverse=True)
    print(f"{len(results):,} (keyword, layout, model, naming) combos scored")
    for sc, w, lay, m, nn in results[:15]:
        A = keyed(w)
        PA, CA = {"Q3": (A, A), "Q1": (A, AZ), "Q2": (AZ, A), "Q4a": (A, KA), "Q4b": (KA, A)}[lay]
        N = A if nn == "tab" else AZ
        shifts = [KEYF[m](CA.index(K4[i]), PA.index(CRIB[i])) for i in POS]
        key = "".join(N[s] for s in shifts)
        print(f"  {sc:6.2f}  {w:14s} {lay:4s} {m:5s} key={nn:3s}  {key[:13]} {key[13:]}")
