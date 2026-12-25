"""Quagmire III/IV with dictionary-derived mixed alphabets of several construction types, any periodic key (p<=15)."""
import numpy as np, sys
from kdata import *
words = open("work/words.txt").read().split() + open("work/theme.txt").read().split()
words += """IQLUSION UNDERGRUUND DESPARATLY DIGETAL INTERPRETATIU SANBORN SCHEIDT JIMSANBORN EDSCHEIDT EDWARDSCHEIDT WILLIAMWEBSTER
WHOKNOWSTHEEXACTLOCATION ONLYWW XLAYERTWO IDBYROWS TISYOURPOSITION SHADOWFORCES LUCIDMEMORY VIRTUALLYINVISIBLE
DIGETALINTERPRETATIU BETWEENSUBTLESHADING THENUANCEOFIQLUSION ITWASTOTALLYINVISIBLE CANYOUSEEANYTHING SLOWLYDESPARATLYSLOWLY
BERLINCLOCK EASTNORTHEAST NORTHEAST WELTZEITUHR ALEXANDERPLATZ CENTRALINTELLIGENCEAGENCY KRYPTOSABCDEFGHIJLMNQUVWXZ
YAR DYAHR HILL RQ SOS TUTANKHAMUN HOWARDCARTER CARNARVON LANGLEY VIRGINIA MCLEAN""".split()
words = sorted(set(w.upper() for w in words if w.isalpha()))
def dedupe(w):
    s = []
    for ch in w:
        if ch not in s: s.append(ch)
    return s
def kw_mixed(w, rev=False):
    s = dedupe(w); rest = [c for c in STD if c not in s]
    return "".join(s + (rest[::-1] if rev else rest))
def transp_mixed(w, order="alpha"):
    s = dedupe(w); L = len(s)
    seq = s + [c for c in STD if c not in s]
    cols = list(range(L))
    if order == "alpha": cols.sort(key=lambda c: s[c])
    return "".join(seq[r * L + c] for c in cols for r in range((26 + L - 1) // L) if r * L + c < 26)
alphs = {}
for w in words:
    for name, a in (("kw", kw_mixed(w)), ("kw~", kw_mixed(w, True)), ("tm", transp_mixed(w)), ("tmLR", transp_mixed(w, "lr"))):
        alphs.setdefault(a, f"{w}/{name}")
alphs.setdefault(STD, "(standard)"); alphs.setdefault(STD[::-1], "(reversed)")
alist = list(alphs); n = len(alist)
print("alphabets:", n); sys.stdout.flush()
INV = np.array([[ord(c) - 65 for c in a] for a in alist], dtype=np.int8)
IDX = np.argsort(INV, axis=1).astype(np.int64)
POS = sorted(KNOWN)
Pl = {i: ord(KNOWN[i]) - 65 for i in POS}; Cl = {i: ord(K4[i]) - 65 for i in POS}
MOD = np.uint64((1 << 61) - 1)
def sig(letters, pairs, sign=1):
    h = np.zeros(n, dtype=np.uint64)
    for a, b in pairs:
        d = (sign * (IDX[:, letters[b]] - IDX[:, letters[a]])) % 26
        h = (h * np.uint64(1000003) + d.astype(np.uint64) + np.uint64(1)) % MOD
    return h
tot = 0
for p in range(1, 16):
    ref = {}; pairs = []
    for i in POS:
        r = i % p
        if r in ref: pairs.append((ref[r], i))
        else: ref[r] = i
    hp = sig(Pl, pairs)
    for sign, nm in ((1, "vig"), (-1, "beau")):
        hc = sig(Cl, pairs, sign)
        common = np.intersect1d(hp, hc); hits = 0
        if len(common):
            pset = {}
            for i in np.where(np.isin(hp, common))[0]: pset.setdefault(int(hp[i]), []).append(int(i))
            for j in np.where(np.isin(hc, common))[0]:
                for i in pset.get(int(hc[j]), []):
                    if all(((sign * (IDX[j, Cl[b]] - IDX[j, Cl[a]])) - (IDX[i, Pl[b]] - IDX[i, Pl[a]])) % 26 == 0 for a, b in pairs):
                        hits += 1
                        if hits <= 5: print(f"   HIT p={p} {nm}: PA={alphs[alist[i]]} CA={alphs[alist[j]]}")
        tot += hits
        print(f"period {p:2d} {nm:4s}: constraints {len(pairs):2d} hits {hits}"); sys.stdout.flush()
print("pairs of alphabets tested per period:", n * n, " total hits:", tot)
