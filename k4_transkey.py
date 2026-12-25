# -*- coding: utf-8 -*-
"""Kryptos K4 - 'layer two' hypothesis: the KEY (not the text) is a known text transposed
K3-style, then used in a K1/K2-style tableau.  key_i = S[start + pi(i)] for a permutation pi
of 97 positions.  Positional cribs stay valid and K5 would share the key.

Permutations: grid rotations (single/double, widths 2..48, CW/CCW), keyword columnar
(single/double, thematic keywords), all columnar orders for widths <= 8; each in both
directions.  Sources: K1/K2/K3 plaintexts, the sculpture's cipher text, the tableau, Morse,
K4 itself; natural start points only (beginning of each text / section).
"""
import itertools
import string
import time

import numpy as np

from kryptos_text import LEFT, TABLEAU, MORSE, K4

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
N = 97
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
CRIB = {s + i: ch for s, w in CRIBS for i, ch in enumerate(w)}
POS = np.array(sorted(CRIB))
KEYF = {"Vig": lambda c, p: (c - p) % 26, "Beau": lambda c, p: (c + p) % 26, "VBeau": lambda c, p: (p - c) % 26}
LAYOUTS = {"AZ": (AZ, AZ), "KA": (KA, KA), "KA>AZ": (KA, AZ), "AZ>KA": (AZ, KA)}
K1 = "BETWEENSUBTLESHADINGANDTHEABSENCEOFLIGHTLIESTHENUANCEOFIQLUSION"
K2 = ("ITWASTOTALLYINVISIBLEHOWSTHATPOSSIBLETHEYUSEDTHEEARTHSMAGNETICFIELDX"
      "THEINFORMATIONWASGATHEREDANDTRANSMITTEDUNDERGRUUNDTOANUNKNOWNLOCATIONX"
      "DOESLANGLEYKNOWABOUTTHISTHEYSHOULDITSBURIEDOUTTHERESOMEWHEREX"
      "WHOKNOWSTHEEXACTLOCATIONONLYWWTHISWASHISLASTMESSAGEX"
      "THIRTYEIGHTDEGREESFIFTYSEVENMINUTESSIXPOINTFIVESECONDSNORTH"
      "SEVENTYSEVENDEGREESEIGHTMINUTESFORTYFOURSECONDSWESTXLAYERTWO")
K3 = ("SLOWLYDESPARATLYSLOWLYTHEREMAINSOFPASSAGEDEBRISTHATENCUMBEREDTHELOWER"
      "PARTOFTHEDOORWAYWASREMOVEDWITHTREMBLINGHANDSIMADEATINYBREACHINTHEUPPER"
      "LEFTHANDCORNERANDTHENWIDENINGTHEHOLEALITTLEIINSERTEDTHECANDLEANDPEERED"
      "INTHEHOTAIRESCAPINGFROMTHECHAMBERCAUSEDTHEFLAMETOFLICKERBUTPRESENTLY"
      "DETAILSOFTHEROOMWITHINEMERGEDFROMTHEMISTXCANYOUSEEANYTHINGQ")
left = "".join(LEFT).replace("?", "")
k1c, k2c = len("".join(LEFT[:2])), len("".join(LEFT[2:14]).replace("?", ""))
SOURCES = {   # name -> (text, natural start offsets)
    "K1 PT": (K1, [0]), "K2 PT": (K2, [0]), "K3 PT": (K3, [0]),
    "K1K2K3 PT": (K1 + K2 + K3, [0, len(K1), len(K1) + len(K2)]),
    "sculpture CT": (left, [0, k1c, k1c + k2c, len(left) - 97]),
    "tableau": ("".join(TABLEAU), [0, 30]), "morse": (MORSE, [0]), "K4 itself": (K4, [0]),
}
SOURCES.update({k + " rev": (v[::-1], [0]) for k, (v, _) in list(SOURCES.items())})


# ------------------------------------------------------------------ permutation families
def rot(n, w, cw):
    rows = -(-n // w)
    cols = range(w) if cw else range(w - 1, -1, -1)
    return [r * w + c for c in cols for r in (range(rows - 1, -1, -1) if cw else range(rows)) if r * w + c < n]


def keyed_order(kw, alpha):
    return sorted(range(len(kw)), key=lambda i: (alpha.index(kw[i]), i))


def columnar(n, order):
    w = len(order)
    return [r * w + c for c in order for r in range(-(-n // w)) if r * w + c < n]


perms = []
singles = [np.array(rot(N, w, cw)) for w in range(2, 49) for cw in (True, False)]
perms += singles + [a[b] for a in singles for b in singles]
KW = """KRYPTOS PALIMPSEST ABSCISSA BERLIN CLOCK BERLINCLOCK EASTNORTHEAST NORTHEAST SANBORN SCHEIDT
LANGLEY WEBSTER SHADOW LUCID IQLUSION LAYERTWO URANIA WELTZEITUHR EGYPT CARTER COMPASS LODESTONE
MAGNETIC VIRTUALLY INVISIBLE POSITION MASKING ENIGMA ANTIPODES MESSAGE""".split()
ks_single = []
for kw in KW:
    for k in {kw, "".join(dict.fromkeys(kw))}:
        for A in (AZ, KA):
            ks_single.append(np.array(columnar(N, keyed_order(k, A))))
perms += ks_single + [a[b] for a in ks_single for b in ks_single]
for w in range(2, 9):
    perms += [np.array(columnar(N, o)) for o in itertools.permutations(range(w))]
P = np.unique(np.stack(perms), axis=0)
P = np.concatenate([P, np.argsort(P, axis=1)])          # both directions
J = P[:, POS]                                            # (nperm, 24) key-source index per crib
print(f"permutations (both directions): {len(P):,}", flush=True)

# ------------------------------------------------------------------ test
VARS = []
for ln, (PA, CA) in LAYOUTS.items():
    for m, g in KEYF.items():
        VARS.append((f"{ln}-{m}", np.array([g(CA.index(K4[i]), PA.index(CRIB[i])) for i in POS]), {AZ, PA, CA}))
t0 = time.time()
best = []
trials = 0
for sn, (S, starts) in SOURCES.items():
    for N_ in (AZ, KA):
        Sidx = np.array([N_.index(ch) for ch in S])
        L = len(Sidx)
        for o in starts:
            keymat = Sidx[(o + J) % L]                       # (nperm, 24)
            for vn, ks, names in VARS:
                if N_ not in names:
                    continue
                cnt = (keymat == ks[None, :]).sum(axis=1)
                trials += len(cnt)
                r = int(cnt.argmax())
                best.append((int(cnt[r]), sn, o, N_[:2], vn, r))
best.sort(reverse=True)
print(f"{trials:,} (permutation, source, start, variant) trials in {time.time() - t0:.0f}s")
print("top results (matches/24):")
for b in best[:8]:
    print("  ", b[:5])
