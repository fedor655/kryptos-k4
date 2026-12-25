# -*- coding: utf-8 -*-
"""Is K4's keystream (at the crib positions) English text?  If K4 were a running-key /
book cipher in a standard tableau, the key fragments forced by the cribs would read
like English.  Also exports the quadgram table for the Node.js annealer."""
import os
import random
import string

import numpy as np

import ngram

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
K4 = ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSS"
      "EKZZWATJKLUDIAWINFBNYPVTTMZFPKWGDKZXTJCDIGKU"
      "HUAUEKCAR")
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
KEY = {"Vigenere": lambda c, p: (c - p) % 26,
       "Beaufort": lambda c, p: (c + p) % 26,
       "VarBeaufort": lambda c, p: (p - c) % 26}
K1 = "BETWEENSUBTLESHADINGANDTHEABSENCEOFLIGHTLIESTHENUANCEOFIQLUSION"
K2 = ("ITWASTOTALLYINVISIBLEHOWSTHATPOSSIBLETHEYUSEDTHEEARTHSMAGNETICFIELDX"
      "THEINFORMATIONWASGATHEREDANDTRANSMITTEDUNDERGRUUNDTOANUNKNOWNLOCATIONX"
      "DOESLANGLEYKNOWABOUTTHISTHEYSHOULDITSBURIEDOUTTHERESOMEWHEREX")
K3 = ("SLOWLYDESPARATLYSLOWLYTHEREMAINSOFPASSAGEDEBRISTHATENCUMBEREDTHELOWER"
      "PARTOFTHEDOORWAYWASREMOVEDWITHTREMBLINGHANDSIMADEATINYBREACHINTHEUPPER"
      "LEFTHANDCORNERANDTHENWIDENINGTHEHOLEALITTLEIINSERTEDTHECANDLEANDPEERED")

# export quadgrams for node
qg = ngram.load()
qg.astype("<f4").tofile(os.path.join(os.path.dirname(os.path.abspath(__file__)), "quadgrams.f32"))


def per_qg(s):
    return ngram.score(s) / (len(s) - 3)


# reference distributions for 13+11 letter fragments (score = mean of the two per-quadgram scores)
eng_text = K1 + K2 + K3
rnd = random.Random(5)
eng = []
for _ in range(3000):
    a = rnd.randrange(len(eng_text) - 13)
    b = rnd.randrange(len(eng_text) - 11)
    eng.append((per_qg(eng_text[a:a + 13]) + per_qg(eng_text[b:b + 11])) / 2)
ran = []
for _ in range(3000):
    s1 = "".join(rnd.choice(AZ) for _ in range(13))
    s2 = "".join(rnd.choice(AZ) for _ in range(11))
    ran.append((per_qg(s1) + per_qg(s2)) / 2)
eng, ran = np.array(eng), np.array(ran)
print(f"English fragments : mean {eng.mean():.2f}  5th pct {np.percentile(eng, 5):.2f}  min {eng.min():.2f}")
print(f"Random fragments  : mean {ran.mean():.2f}  95th pct {np.percentile(ran, 95):.2f}  max {ran.max():.2f}")
print()

layouts = {"AZ/AZ": (AZ, AZ), "KA/KA": (KA, KA), "KA->AZ": (KA, AZ), "AZ->KA": (AZ, KA)}
rows = []
for ln, (PA, CA) in layouts.items():
    for m, g in KEY.items():
        for kn, KN in (("AZ", AZ), ("KA", KA)):
            if ln in ("AZ/AZ",) and kn == "KA":
                continue
            frags = []
            for s, w in CRIBS:
                frags.append("".join(KN[g(CA.index(K4[s + i]), PA.index(ch))] for i, ch in enumerate(w)))
            sc = (per_qg(frags[0]) + per_qg(frags[1])) / 2
            pct = (eng < sc).mean() * 100
            rows.append((sc, ln, m, kn, frags, pct))
rows.sort(reverse=True)
print(f"{'tableau':8s} {'model':11s} {'keynames':8s} {'key @22-34':14s} {'key @64-74':12s} score  %English-below")
for sc, ln, m, kn, frags, pct in rows:
    print(f"{ln:8s} {m:11s} {kn:8s} {frags[0]:14s} {frags[1]:12s} {sc:6.2f}  {pct:5.1f}%")
best = rows[0][0]
print(f"\nBest keystream fragment score {best:.2f} vs English 5th percentile {np.percentile(eng, 5):.2f}"
      f" -> {'looks like English' if best > np.percentile(eng, 5) else 'NOT English-like'}")
