# -*- coding: utf-8 -*-
"""Kryptos K4 - 'more than one stage': two successive tableau encryptions with DIFFERENT
keyword-mixed alphabets (thematic keywords, incl. Sanborn's Cyrillic Projector words SHADOW/MEDUSA),
periodic keys p1, p2 <= 12, all 3x3 model combinations.  Exact constraint solving per combination."""
import itertools
import string
import sys
from multiprocessing import Pool

import k4_round2 as R2

AZ = string.ascii_uppercase
KW = """KRYPTOS PALIMPSEST ABSCISSA SHADOW MEDUSA BERLIN CLOCK BERLINCLOCK EASTNORTHEAST NORTHEAST
SANBORN SCHEIDT LANGLEY WEBSTER LUCID MEMORY IQLUSION ILLUSION UNDERGRUUND DESPARATLY LAYERTWO
WELTZEITUHR URANIA EGYPT CARTER COMPASS LODESTONE MAGNETIC DIGETAL VIRTUALLY INVISIBLE POSITION
FORCES MASK SHADOWFORCES LUCIDMEMORY ALEXANDERPLATZ WALL""".split()


def keyed(w):
    out = ""
    for ch in w + AZ:
        if ch not in out:
            out += ch
    return out


ALPHAS = list(dict.fromkeys([AZ] + [keyed(w) for w in KW]))
K4, CRIB = R2.full_crib()


def work(pair):
    A1, A2 = pair
    hits = []
    for m1 in R2.ENC:
        for m2 in R2.ENC:
            for p1 in range(1, 13):
                for p2 in range(1, 13):
                    ok, checks = R2.two_stage(K4, CRIB, A1, m1, A2, m2, p1, p2)
                    if ok and checks >= 6:
                        hits.append((A1[:8], m1, p1, A2[:8], m2, p2, checks))
    return hits


if __name__ == "__main__":
    pairs = [(a, b) for a, b in itertools.product(ALPHAS, ALPHAS) if a != b]
    print(f"{len(ALPHAS)} alphabets -> {len(pairs)} ordered pairs x 9 model combos x 144 period pairs "
          f"= {len(pairs) * 9 * 144:,} exact systems", flush=True)
    with Pool(15) as pool:
        res = pool.map(work, pairs, chunksize=8)
    hits = [h for r in res for h in r]
    print("consistent (>= 6 independent checks):", hits[:20] if hits else "NONE")
