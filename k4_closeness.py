# -*- coding: utf-8 -*-
"""'Closeness' anomaly: in EASTNORTHEAST 10/13 letters are enciphered with an AZ shift within +-3.
Hypothesis: the region around crib 1 is 'plaintext + small shift'.  Beam-decode positions 0..62 with the crib
forced and every other letter chosen from c-3..c+3 (optionally any letter at a penalty), 5-gram model;
compare the per-letter score of the free letters with random ciphertexts (same crib, same procedure)."""
import random
import string

import numpy as np

from kryptos_text import K4

AZ = string.ascii_uppercase
C5 = np.load("cond5.npy").reshape(26 ** 4, 26)          # log10 P(x5 | x1..x4)
CRIB = {21 + i: AZ.index(ch) for i, ch in enumerate("EASTNORTHEAST")}
CRIB.update({63 + i: AZ.index(ch) for i, ch in enumerate("BERLINCLOCK")})


def decode(ct, lo, hi, width=3, exc_pen=None, beam=3000):
    beams = {(): 0.0}
    for i in range(lo, hi):
        if i in CRIB:
            opts = [(CRIB[i], 0.0)]
        else:
            c = AZ.index(ct[i])
            opts = [((c + d) % 26, 0.0) for d in range(-width, width + 1)]
            if exc_pen is not None:
                near = {o for o, _ in opts}
                opts += [(x, exc_pen) for x in range(26) if x not in near]
        nb = {}
        for hist, sc in beams.items():
            for x, pen in opts:
                if len(hist) >= 4:
                    s = C5[((hist[-4] * 26 + hist[-3]) * 26 + hist[-2]) * 26 + hist[-1], x]
                else:
                    s = -1.4
                h = (hist + (x,))[-4:]
                v = sc + s + pen
                key = h
                if v > nb.get(key, (-1e9,))[0]:
                    nb[key] = (v, hist + (x,)) if False else (v,)
        # keep full strings separately to print: store best path per state
        beams = dict(sorted(((k, v[0]) for k, v in nb.items()), key=lambda kv: -kv[1])[:beam])
    return max(beams.values())


def decode_text(ct, lo, hi, width=3, exc_pen=None, beam=3000):
    beams = [((), 0.0)]
    for i in range(lo, hi):
        if i in CRIB:
            opts = [(CRIB[i], 0.0)]
        else:
            c = AZ.index(ct[i])
            opts = [((c + d) % 26, 0.0) for d in range(-width, width + 1)]
            if exc_pen is not None:
                near = {o for o, _ in opts}
                opts += [(x, exc_pen) for x in range(26) if x not in near]
        best = {}
        for path, sc in beams:
            for x, pen in opts:
                s = C5[((path[-4] * 26 + path[-3]) * 26 + path[-2]) * 26 + path[-1], x] if len(path) >= 4 else -1.4
                np_ = path + (x,)
                st = np_[-4:]
                v = sc + s + pen
                if st not in best or v > best[st][1]:
                    best[st] = (np_, v)
        beams = sorted(best.values(), key=lambda t: -t[1])[:beam]
    path, sc = beams[0]
    return "".join(AZ[x] for x in path), sc


rnd = random.Random(9)
for label, lo, hi in (("positions 0-62 (crib 1 inside)", 0, 63),):
    for width, pen in ((3, None), (3, -1.5)):
        txt, sc = decode_text(K4, lo, hi, width, pen)
        nulls = []
        for _ in range(12):
            fake = "".join(K4[i] if i in CRIB else rnd.choice(AZ) for i in range(97))
            nulls.append(decode_text(fake, lo, hi, width, pen, beam=1500)[1])
        z = (sc - np.mean(nulls)) / np.std(nulls)
        print(f"{label}, shift window +-{width}{'' if pen is None else f', exceptions at {pen}'}: "
              f"K4 {sc:.1f} vs random {np.mean(nulls):.1f} +- {np.std(nulls):.1f}  (z = {z:+.2f})")
        print("   ", txt)
