# -*- coding: utf-8 -*-
"""Kryptos K4 - two-layer 'masking' combinations, tested exactly:

(a) key = running key from a sculpture text  +/-  a periodic keyword (period 1..23)
(b) running key from a sculpture text, but one side of the tableau is an UNKNOWN mixed
    alphabet (Quagmire I/II style): the crib letters must then map consistently (bijection).
"""
import itertools
import string

import numpy as np

from kryptos_text import LEFT, TABLEAU, MORSE, K4

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
CRIB = {s + i: ch for s, w in CRIBS for i, ch in enumerate(w)}
POS = np.array(sorted(CRIB))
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
SOURCES = {"K1": K1, "K2": K2, "K3": K3, "K1K2K3": K1 + K2 + K3,
           "left cipher": "".join(LEFT).replace("?", ""), "tableau": "".join(TABLEAU), "morse": MORSE}
SOURCES.update({k + "-rev": v[::-1] for k, v in list(SOURCES.items())})
KEYF = {"Vig": lambda c, p: (c - p) % 26, "Beau": lambda c, p: (c + p) % 26, "VBeau": lambda c, p: (p - c) % 26}
LAYOUTS = {"AZ": (AZ, AZ), "KA": (KA, KA), "KA>AZ": (KA, AZ), "AZ>KA": (AZ, KA)}


def src_matrix(S, N):
    """rows = every offset o, columns = crib positions: index of S[(o+i) % L] in alphabet N."""
    idx = np.array([N.index(ch) for ch in S])
    L = len(S)
    return idx[(np.arange(L)[:, None] + POS[None, :]) % L]


# ---------------------------------------------------------------- (a)
print("(a) running key from a sculpture text +/- periodic keyword, period 1..23")
pairs = {}
for p in range(1, 24):
    first, a_idx, b_idx = {}, [], []
    for k, pos in enumerate(POS):
        r = int(pos) % p
        if r in first:
            a_idx.append(first[r]); b_idx.append(k)
        else:
            first[r] = k
    pairs[p] = (np.array(a_idx), np.array(b_idx))
hits, n = [], 0
for ln, (PA, CA) in LAYOUTS.items():
    for m, g in KEYF.items():
        ks = np.array([g(CA.index(K4[i]), PA.index(CRIB[i])) for i in POS])
        for sn, S in SOURCES.items():
            for N in {AZ, PA, CA}:
                M = src_matrix(S, N)
                for sign in (1, -1):
                    R = (ks[None, :] - sign * M) % 26
                    for p, (a, b) in pairs.items():
                        if len(a) < 6:
                            continue
                        ok = np.all(R[:, a] == R[:, b], axis=1)
                        n += len(ok)
                        for o in np.nonzero(ok)[0]:
                            hits.append((ln, m, sn, sign, p, int(o)))
print(f"   {n:,} configurations; consistent: {hits[:10] or 'NONE'}")

# ---------------------------------------------------------------- (b)
print("\n(b) running key from a sculpture text with an UNKNOWN mixed alphabet on one side")
ct_l = [K4[i] for i in POS]
pt_l = [CRIB[i] for i in POS]
hits, n = [], 0
for side in ("cipher side unknown (Q2)", "plain side unknown (Q1)"):
    letters = ct_l if side.startswith("cipher") else pt_l
    same = [(a, b) for a, b in itertools.combinations(range(24), 2) if letters[a] == letters[b]]
    diff = [(a, b) for a, b in itertools.combinations(range(24), 2) if letters[a] != letters[b]]
    sa, sb = np.array([x for x, _ in same]), np.array([y for _, y in same])
    da, db = np.array([x for x, _ in diff]), np.array([y for _, y in diff])
    for known_name, KN in (("AZ", AZ), ("KA", KA)):
        other = np.array([KN.index(x) for x in (pt_l if side.startswith("cipher") else ct_l)])
        for sn, S in SOURCES.items():
            for N in (AZ, KA):
                M = src_matrix(S, N)
                for form in ("x+k", "x-k", "k-x"):
                    if form == "x+k":
                        V = (other[None, :] + M) % 26
                    elif form == "x-k":
                        V = (other[None, :] - M) % 26
                    else:
                        V = (M - other[None, :]) % 26
                    ok = np.all(V[:, sa] == V[:, sb], axis=1) & np.all(V[:, da] != V[:, db], axis=1)
                    n += len(ok)
                    for o in np.nonzero(ok)[0]:
                        hits.append((side, known_name, sn, N[:2], form, int(o)))
print(f"   same-letter checks: {len(same)} per side; {n:,} configurations; consistent: {hits[:10] or 'NONE'}")
