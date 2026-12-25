# -*- coding: utf-8 -*-
"""Kryptos K4 - carving-error hypothesis.

In K2 Sanborn left a letter out of the carved ciphertext, which shifted the key for the
rest of the passage.  If K4 has a missing/extra letter between the two cribs, the key
index of BERLINCLOCK is shifted by delta relative to EASTNORTHEAST, and every periodic /
running-key test so far would give a false negative.  Re-run the main tests for delta != 0.
"""
import itertools
import math
import string

from kryptos_text import LEFT, TABLEAU, K4

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
CR1 = [(21 + i, ch) for i, ch in enumerate("EASTNORTHEAST")]
CR2 = [(63 + i, ch) for i, ch in enumerate("BERLINCLOCK")]
KEY = {"Vig": lambda c, p: (c - p) % 26, "Beau": lambda c, p: (c + p) % 26, "VBeau": lambda c, p: (p - c) % 26}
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


def p_ge(k, n=24, q=1 / 26):
    return sum(math.comb(n, j) * q ** j * (1 - q) ** (n - j) for j in range(k, n + 1))


def entries(delta):
    """(key index, cipher letter, plain letter) for all 24 crib letters."""
    return [(i, K4[i], p) for i, p in CR1] + [(i + delta, K4[i], p) for i, p in CR2]


DELTAS = [d for d in range(-4, 5) if d != 0]

print("A. Periodic Vigenere/Beaufort/VarBeaufort (AZ, KA, mixed), periods 1..30, crib-2 key shifted by delta")
hits = []
for d in DELTAS:
    E = entries(d)
    for ln, (PA, CA) in LAYOUTS.items():
        for m, g in KEY.items():
            ks = [(k, g(CA.index(c), PA.index(p))) for k, c, p in E]
            for per in range(1, 31):
                checks = 24 - len({k % per for k, _ in ks})
                if checks < 5:
                    continue
                seen, ok = {}, True
                for k, s in ks:
                    if seen.setdefault(k % per, s) != s:
                        ok = False
                        break
                if ok:
                    hits.append((d, ln, m, per, checks))
print("   consistent:", hits or "NONE")

print("\nB. General periodic substitution with ANY alphabets, periods 1..30, shifted")
for d in DELTAS:
    E = entries(d)
    alive = []
    for per in range(1, 31):
        checks, ok = 0, True
        for (k1, c1, p1), (k2, c2, p2) in itertools.combinations(E, 2):
            if (k1 - k2) % per:
                continue
            if p1 == p2 or c1 == c2:
                checks += 1
                if (p1 == p2) != (c1 == c2):
                    ok = False
        if ok and checks >= 3:
            alive.append((per, checks))
    print(f"   delta {d:+d}: periods not excluded (with >=3 checks): {alive or 'none'}")

print("\nC. Quagmire III Vigenere-form, ANY alphabet (self-encryption S->S, K->K argument), shifted")
for d in DELTAS:
    E = entries(d)
    selfs = [k for k, c, p in E if c == p]
    alive = [per for per in range(1, 31)
             if not any((k - s) % per == 0 and c != p for s in selfs for k, c, p in E if k != s)
             and 24 - len({k % per for k, _, _ in E}) > 0]
    print(f"   delta {d:+d}: periods not excluded: {alive}")

print("\nD. Running keys (K1/K2/K3 plaintext, sculpture cipher text, tableau), every offset, shifted")
sources = {"K1": K1, "K2": K2, "K3": K3, "K1K2K3": K1 + K2 + K3,
           "left cipher": "".join(LEFT).replace("?", ""), "tableau": "".join(TABLEAU)}
best, trials = (0,), 0
for d in DELTAS:
    E = entries(d)
    for sn, S in sources.items():
        L = len(S)
        for ln, (PA, CA) in LAYOUTS.items():
            for m, g in KEY.items():
                ks = [(k, g(CA.index(c), PA.index(p))) for k, c, p in E]
                for N in {AZ, PA, CA}:
                    Sidx = [N.index(ch) for ch in S]
                    for o in range(L):
                        sc = sum(Sidx[(o + k) % L] == s for k, s in ks)
                        trials += 1
                        if sc > best[0]:
                            best = (sc, d, sn, ln, m, o)
print(f"   {trials:,} trials; best {best[0]}/24 {best[1:]}; chance expectation of >= {best[0]}: "
      f"{trials * p_ge(best[0]):.1f}")
