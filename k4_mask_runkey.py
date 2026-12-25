# -*- coding: utf-8 -*-
"""Kryptos K4 - 'mask' + RUNNING key: keyword-masked tableau (54k composite alphabets per role)
with a running key taken from the sculpture's own texts at every offset, exact and vectorised.
Vig form: C(c_i) = P(p_i) + s_i ; Beau form: C(c_i) = s_i - P(p_i)  (s_i = key letter index, AZ or KA)."""
import time

import numpy as np

import k4_mask_q as MQ
from kryptos_text import LEFT, TABLEAU, MORSE

AZ, KA, K4, CRIB, POS = MQ.AZ, MQ.KA, MQ.K4, MQ.CRIB, np.array(MQ.POS)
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
           "sculpture cipher": "".join(LEFT).replace("?", ""), "tableau": "".join(TABLEAU), "morse": MORSE}
SOURCES.update({k + " rev": v[::-1] for k, v in list(SOURCES.items())})

Pm = np.array([[pm[ch] for ch in AZ] for _, pm in MQ.P_LIST], dtype=np.int16)
Cm = np.array([[cm[ch] for ch in AZ] for _, cm in MQ.C_LIST], dtype=np.int16)
Pp = Pm[:, [AZ.index(CRIB[i]) for i in POS]]          # (NP, 24) plaintext-letter positions
Cc = Cm[:, [AZ.index(K4[i]) for i in POS]]            # (NC, 24) cipher-letter positions


def keys_of(M):
    M = np.ascontiguousarray(M.astype(np.uint8))
    return M.view(np.dtype((np.void, M.shape[1]))).ravel()


Ckeys = keys_of(Cc)
Cuniq = np.unique(Ckeys)
t0 = time.time()
hits, n = [], 0
for sn, S in SOURCES.items():
    L = len(S)
    for N in (AZ, KA):
        Sidx = np.array([N.index(ch) for ch in S], dtype=np.int16)
        for o in range(L):
            s = Sidx[(o + POS) % L]
            for form, M in (("Vig", (Pp + s[None, :]) % 26), ("Beau", (s[None, :] - Pp) % 26)):
                n += 1
                common = np.intersect1d(keys_of(M), Cuniq)
                if len(common):
                    hits.append((sn, N[:2], o, form, len(common)))
    print(f"{sn:22s} done ({time.time() - t0:.0f}s), hits so far {len(hits)}", flush=True)
print(f"\n{n:,} (source, naming, offset, form) settings x {len(Pm):,} x {len(Cm):,} alphabet pairs")
print("consistent:", hits[:20] if hits else "NONE")
