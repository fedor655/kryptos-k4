# -*- coding: utf-8 -*-
"""Kryptos K4 - breadth sweep 3."""
import math
import string

from kryptos_text import LEFT, TABLEAU, MORSE, K4

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
CRIB = {s + i: ch for s, w in CRIBS for i, ch in enumerate(w)}
POS = sorted(CRIB)
KEY = {"Vig": lambda c, p: (c - p) % 26, "Beau": lambda c, p: (c + p) % 26, "VBeau": lambda c, p: (p - c) % 26}
LAYOUTS = {"AZ": (AZ, AZ), "KA": (KA, KA), "KA>AZ": (KA, AZ), "AZ>KA": (AZ, KA)}
VARIANTS = [(f"{ln}-{m}", {i: g(CA.index(K4[i]), PA.index(CRIB[i])) for i in POS}, {AZ, PA, CA})
            for ln, (PA, CA) in LAYOUTS.items() for m, g in KEY.items()]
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


def hdr(t):
    print("\n" + "-" * 78 + "\n" + t, flush=True)


def p_ge(k, n=24, q=1 / 26):
    return sum(math.comb(n, j) * q ** j * (1 - q) ** (n - j) for j in range(k, n + 1))


print("Structural exclusions:")
print("  * Jefferson/Bazeries wheel, M-94, M-138 strip ciphers: a letter can only encrypt to itself")
print("    at offset 0 (no encryption) -> impossible with S->S and K->K.")
print("  * Bifid/ADFGVX/6x6 or 5x5 checkerboards: K4 uses exactly the 26 letters, no digits, no I/J merge.")
print(f"  * Trifid (27 symbols): chance that a 97-letter ciphertext never shows the 27th symbol "
      f"= {(26 / 27) ** 97:.3f} -> strongly disfavoured.")
print("  * Binary keys (e.g. Berlin set-theory clock lamps on/off): forced shifts take",
      sorted({ks[i] for _, ks, _ in VARIANTS[:1] for i in POS}), "-> not 0/1.")

hdr("1. Segmented key: different periodic key before/after a change point (each crib its own period)")
for vn, ks, _ in VARIANTS:
    alive = []
    for s, w in CRIBS:
        pos = list(range(s, s + len(w)))
        ok_p = []
        for p in range(1, len(w) - 2):
            seen, good = {}, True
            for i in pos:
                if seen.setdefault(i % p, ks[i]) != ks[i]:
                    good = False
                    break
            if good:
                ok_p.append(p)
        alive.append(ok_p)
    if alive[0] and alive[1]:
        print(f"  {vn}: crib1 periods {alive[0]}, crib2 periods {alive[1]}  <-- consistent")
print("  (only variants with a consistent period for BOTH cribs are listed)")

hdr("2. Quagmire IV with BOTH alphabets keyword-mixed (thematic keyword pairs), any period 1..23")
KW = """KRYPTOS PALIMPSEST ABSCISSA BERLIN CLOCK BERLINCLOCK NORTHEAST EASTNORTHEAST SANBORN SCHEIDT
LANGLEY WEBSTER SHADOW LUCID IQLUSION UNDERGRUUND DESPARATLY LAYERTWO WELTZEITUHR URANIA EGYPT CARTER
COMPASS LODESTONE MAGNETIC DIGETAL VIRTUALLY INVISIBLE POSITION MASK ENIGMA ANTIPODES MESSAGE""".split()


def keyed(w):
    out = ""
    for ch in w + AZ:
        if ch not in out:
            out += ch
    return out


hits, n = [], 0
alph = [keyed(w) for w in KW] + [KA]
for PA in alph:
    for CA in alph:
        for m, g in KEY.items():
            ks = {i: g(CA.index(K4[i]), PA.index(CRIB[i])) for i in POS}
            for p in range(1, 24):
                n += 1
                seen, ok = {}, True
                for i in POS:
                    if seen.setdefault(i % p, ks[i]) != ks[i]:
                        ok = False
                        break
                if ok and 24 - len({i % p for i in POS}) >= 6:
                    hits.append((PA[:8], CA[:8], m, p))
print(f"  {n:,} (alphabet pair, model, period) tests; consistent: {hits or 'NONE'}")

hdr("3. Decimated running keys: key = every d-th letter of a sculpture text (d = 1..40, any start)")
sources = {"K1": K1, "K2": K2, "K3": K3, "K1K2K3": K1 + K2 + K3,
           "left cipher": "".join(LEFT).replace("?", ""), "tableau": "".join(TABLEAU), "morse": MORSE}
best, trials = (0,), 0
for sn, S in sources.items():
    L = len(S)
    for N in (AZ, KA):
        Sidx = [N.index(ch) for ch in S]
        for d in range(1, 41):
            if math.gcd(d, L) != 1 and d > 1:
                pass
            for o in range(L):
                for vn, ks, names in VARIANTS:
                    if N not in names:
                        continue
                    sc = 0
                    for i in POS:
                        if Sidx[(o + d * i) % L] == ks[i]:
                            sc += 1
                    trials += 1
                    if sc > best[0]:
                        best = (sc, sn, d, o, vn)
print(f"  {trials:,} trials; best {best[0]}/24 {best[1:]}; chance expectation of >= {best[0]}: "
      f"{trials * p_ge(best[0]):.1f}")
