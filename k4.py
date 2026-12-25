# -*- coding: utf-8 -*-
"""Kryptos K4: crib-based exclusion tests for classical cipher families.

Known plaintext (Sanborn's official clues, 1-based positions):
  22-34  EASTNORTHEAST
  64-74  BERLINCLOCK
"""
import itertools
import math
import string
import sys
import time
from collections import Counter

CT = ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSS"
      "EKZZWATJKLUDIAWINFBNYPVTTMZFPKWGDKZXTJCDIGKU"
      "HUAUEKCAR")
N = len(CT)
assert N == 97, N

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"          # Kryptos-keyed alphabet (K1/K2 tableau)
assert sorted(KA) == list(AZ)

CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]   # 0-based starts
CRIB = {s + i: ch for s, w in CRIBS for i, ch in enumerate(w)}
POS = sorted(CRIB)
NC = len(POS)                                           # 24 known letters
PT_L = [CRIB[i] for i in POS]
CT_L = [CT[i] for i in POS]

# key shift from (cipher index, plain index)
MODELS = {
    "Vigenere":    lambda c, p: (c - p) % 26,   # C = P + K
    "Beaufort":    lambda c, p: (c + p) % 26,   # C = K - P
    "VarBeaufort": lambda c, p: (p - c) % 26,   # C = P - K
}
ALPHAS = {"AZ": AZ, "KA": KA}


def hdr(t):
    print("\n" + "=" * 74 + "\n" + t + "\n" + "=" * 74)


def shifts_for(ct_letters, pt_letters, model, PA, CA):
    f = MODELS[model]
    return [f(CA.index(c), PA.index(p)) for c, p in zip(ct_letters, pt_letters)]


def periodic_ok(positions, shifts, p):
    seen = {}
    for pos, s in zip(positions, shifts):
        r = pos % p
        if r in seen:
            if seen[r] != s:
                return False
        else:
            seen[r] = s
    return True


def n_checks(positions, p):
    return len(positions) - len({x % p for x in positions})


def p_at_least(k, n=NC, q=1 / 26):
    return sum(math.comb(n, j) * q ** j * (1 - q) ** (n - j) for j in range(k, n + 1))


# ---------------------------------------------------------------------------
hdr("0. Sanity check: same machinery decrypts K1 (Quagmire III, KA, key PALIMPSEST)")
K1_CT = "EMUFPHZLRFAXYUSDJKZLDKRNSHGNFIVJYQTQUXQBQVYUVLLTREVJYQTMKYRDMFD"
key = "PALIMPSEST"
k1 = "".join(KA[(KA.index(c) - KA.index(key[i % len(key)])) % 26] for i, c in enumerate(K1_CT))
print(k1)

# ---------------------------------------------------------------------------
hdr("1. K4 basics")
print("CT :", CT, " len =", N)
cnt = Counter(CT)
ic = sum(v * (v - 1) for v in cnt.values()) / (N * (N - 1))
print(f"Index of coincidence = {ic:.4f}   (English ~0.0667, random ~0.0385)")
print("Letter counts:", " ".join(f"{k}{v}" for k, v in cnt.most_common()))
print("Letters absent:", "".join(c for c in AZ if c not in cnt) or "none")
for s, w in CRIBS:
    print(f"pos {s + 1:2d}-{s + len(w):2d}   CT {CT[s:s + len(w)]}  ->  PT {w}")
print("Self-encrypting letters (pos, letter):", [(i + 1, CRIB[i]) for i in POS if CT[i] == CRIB[i]])

# ---------------------------------------------------------------------------
hdr("2. Keystream forced by the cribs")
for an, A in ALPHAS.items():
    for m in MODELS:
        ks = shifts_for(CT_L, PT_L, m, A, A)
        k = "".join(A[s] for s in ks)
        print(f"{m:11s} {an}:  22-34 {k[:13]}   64-74 {k[13:]}")

# ---------------------------------------------------------------------------
hdr("3. Periodic key, no transposition (periods 1..60)")
for an, A in ALPHAS.items():
    for m in MODELS:
        ks = shifts_for(CT_L, PT_L, m, A, A)
        ok = [(p, n_checks(POS, p)) for p in range(1, 61)
              if n_checks(POS, p) > 0 and periodic_ok(POS, ks, p)]
        print(f"{m:11s} {an}: consistent periods (period, #checks): {ok or 'NONE'}")
untestable = [p for p in range(1, 61) if n_checks(POS, p) == 0]
print("Periods the cribs cannot test at all:", untestable)

# ---------------------------------------------------------------------------
hdr("4. Quagmire I-IV with keyword-mixed alphabets, any periodic key")


def keyed(word):
    out = []
    for ch in word + AZ:
        if ch not in out:
            out.append(ch)
    return "".join(out)


KEYWORDS = """KRYPTOS PALIMPSEST ABSCISSA BERLIN CLOCK BERLINCLOCK EAST NORTHEAST
EASTNORTHEAST SANBORN SCHEIDT LANGLEY WEBSTER CIA KGB STASI SHADOW LUCID IQLUSION
ILLUSION UNDERGRUUND DESPARATLY LAYERTWO URANIA WELTZEITUHR MENGENLEHREUHR
ALEXANDERPLATZ CHECKPOINTCHARLIE BERLINWALL EGYPT CARTER TUTANKHAMUN HOWARDCARTER
COMPASS LODESTONE MAGNETIC DIGETAL INTERPRETATIT VIRTUALLY INVISIBLE POSITION
MASK MASKING ENIGMA ANTIPODES OBELISK QUARTZ PETRIFIED WHIRLPOOL MORSE
WORLDCLOCK SUNDIAL LATITUDE LONGITUDE SECRET MESSAGE PYRAMID""".split()

tests, hits = 0, []
for w in KEYWORDS:
    A = keyed(w)
    for typ, PA, CA in (("Q1", A, AZ), ("Q2", AZ, A), ("Q3", A, A),
                        ("Q4 KA/kw", KA, A), ("Q4 kw/KA", A, KA)):
        for m in MODELS:
            ks = shifts_for(CT_L, PT_L, m, PA, CA)
            for p in range(1, 27):
                c = n_checks(POS, p)
                if c >= 6:
                    tests += 1
                    if periodic_ok(POS, ks, p):
                        hits.append((typ, w, m, p, c))
print(f"{len(KEYWORDS)} keywords x 5 alphabet layouts x 3 models x periods 1..23 "
      f"= {tests} tests;  consistent: {hits or 'NONE'}")

# ---------------------------------------------------------------------------
hdr("5. Running key = K1/K2/K3 plaintext (every offset, forward and reversed)")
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
SOURCES = {"K1": K1, "K2": K2, "K3": K3, "K1K2K3": K1 + K2 + K3}
SOURCES.update({n + "-rev": s[::-1] for n, s in list(SOURCES.items())})
results = []
for sn, S in SOURCES.items():
    L = len(S)
    for an, A in ALPHAS.items():
        Sidx = [A.index(ch) for ch in S]
        for m in MODELS:
            ks = shifts_for(CT_L, PT_L, m, A, A)
            for o in range(L):
                sc = sum(1 for i, s in zip(POS, ks) if Sidx[(o + i) % L] == s)
                results.append((sc, sn, an, m, o))
results.sort(reverse=True)
best = results[0][0]
print(f"{len(results)} trials. Best: {best}/{NC} letters match. Top 3: {results[:3]}")
print(f"Expected number of trials scoring >= {best} by pure chance: "
      f"{len(results) * p_at_least(best):.1f}  -> no signal")

# ---------------------------------------------------------------------------
hdr("6. Autokey (ciphertext- and plaintext-autokey), lag 1..60")
rows = []
for an, A in ALPHAS.items():
    for m, f in MODELS.items():
        ks = dict(zip(POS, shifts_for(CT_L, PT_L, m, A, A)))
        for L in range(1, 61):
            t1 = [ks[i] == A.index(CT[i - L]) for i in POS if i - L >= 0]
            rows.append(("CT-autokey", an, m, L, sum(t1), len(t1)))
            t2 = [ks[i] == A.index(CRIB[i - L]) for i in POS if (i - L) in CRIB]
            if t2:
                rows.append(("PT-autokey", an, m, L, sum(t2), len(t2)))
full = [r for r in rows if r[4] == r[5] and r[5] >= 4]
print("Fully consistent configs with >=4 checks:", full or "NONE")
part = sorted((r for r in rows if r[5] >= 4), key=lambda r: r[4] / r[5], reverse=True)[:3]
print("Best partial agreement:", part)

# ---------------------------------------------------------------------------
W = int(sys.argv[1]) if len(sys.argv) > 1 else 8
PERIODS = list(range(1, 13))
hdr(f"7. Columnar transposition (width 2..{W}, ALL column orders, both directions)\n"
    f"   x periodic Vigenere/Beaufort/VarBeaufort (AZ and KA), period 1..12,\n"
    f"   both orders: C = T(Sub(P))  and  C = Sub(T(P))")
try:
    import numpy as np
except ImportError:
    print("numpy not installed -> section skipped")
    sys.exit(0)

t0 = time.time()
CTn = {an: np.array([A.index(c) for c in CT], dtype=np.int16) for an, A in ALPHAS.items()}
PTn = {an: np.array([A.index(CRIB[i]) for i in POS], dtype=np.int16) for an, A in ALPHAS.items()}
POSn = np.array(POS)

# case A: key indexed by plaintext position -> fixed comparison pairs per period
pairsA = {}
for per in PERIODS:
    first, a_idx, b_idx = {}, [], []
    for k, pos in enumerate(POS):
        r = pos % per
        if r in first:
            a_idx.append(first[r]); b_idx.append(k)
        else:
            first[r] = k
    pairsA[per] = (np.array(a_idx), np.array(b_idx))

iu = np.triu_indices(NC, 1)
n_cfg = 0
hits = []
for w in range(2, W + 1):
    perms = list(itertools.permutations(range(w)))
    cols = [list(range(c, N, w)) for c in range(w)]
    SRC = np.array([[i for c in o for i in cols[c]] for o in perms], dtype=np.int16)
    INV = np.argsort(SRC, axis=1).astype(np.int16)
    for dname, inv in (("T", INV), ("T^-1", SRC)):
        J = inv[:, POSn]                      # ciphertext position of each crib letter
        S_all = {}
        for an in ALPHAS:
            c = CTn[an][J]
            p = PTn[an][None, :]
            S_all[(an, "Vigenere")] = (c - p) % 26
            S_all[(an, "Beaufort")] = (c + p) % 26
            S_all[(an, "VarBeaufort")] = (p - c) % 26
        for per in PERIODS:
            R = J % per
            same = (R[:, iu[0]] == R[:, iu[1]])           # pairs sharing a key slot (case B)
            a_idx, b_idx = pairsA[per]
            for (an, m), S in S_all.items():
                okA = np.all(S[:, a_idx] == S[:, b_idx], axis=1)
                okB = ~np.any(same & (S[:, iu[0]] != S[:, iu[1]]), axis=1)
                n_cfg += 2 * len(perms)
                for case, ok in (("C=T(Sub(P))", okA), ("C=Sub(T(P))", okB)):
                    for r in np.nonzero(ok)[0]:
                        hits.append((w, perms[r], dname, case, an, m, per))
    print(f"  width {w}: {len(perms):6d} column orders done  ({time.time() - t0:5.1f}s)")
print(f"Configurations tested: {n_cfg:,}")
print("Consistent with all 24 crib letters:", hits[:20] if hits else "NONE")
