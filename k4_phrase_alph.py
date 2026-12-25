# -*- coding: utf-8 -*-
"""Hand-made alphabets taken from TEXTS ON THE SCULPTURE (order of first appearance, rest in AZ or KA order,
phrase forward or reversed) used as Quagmire IV plain/cipher alphabets (and as masks around AZ/KA),
paired with every keyword alphabet of the extended vocabulary.  Exact signature join, periods with >= 8 checks."""
import time

import numpy as np

import k4_panel_overlay as PO
from k4_q4_dict import AZ, KA, K4, CRIB, POS
from kryptos_text import LEFT, TABLEAU


def keyed_rest(w, rest):
    out = ""
    for ch in w + rest:
        if ch.isalpha() and ch not in out:
            out += ch
    return out


flat = "".join(LEFT).replace("?", "")
phrases = {
    "K1pt": PO.K1, "K2pt": PO.k2p.replace("?", ""), "K3pt": PO.K3, "K4ct": K4, "sculptureCT": flat,
    "K1ct": flat[:63], "tableauRightEdge": "".join(l[-1] for l in TABLEAU),
    "tableauDiag": "".join(l[i] for i, l in enumerate(TABLEAU) if len(l) > i),
    "morse": "VIRTUALLYINVISIBLEDIGETALINTERPRETATITSHADOWFORCESLUCIDMEMORYTISYOURPOSITIONSOSRQ",
    "morse2": "SHADOWFORCESLUCIDMEMORYVIRTUALLYINVISIBLEDIGETALINTERPRETATITTISYOURPOSITIONSOSRQ",
    "tisyourposition": "TISYOURPOSITION", "betweensubtleshading": "BETWEENSUBTLESHADINGANDTHEABSENCEOFLIGHT",
    "itwastotallyinvisible": "ITWASTOTALLYINVISIBLEHOWSTHATPOSSIBLE",
    "magneticfield": "THEYUSEDTHEEARTHSMAGNETICFIELD", "canyouseeanything": "CANYOUSEEANYTHING",
    "whoknows": "WHOKNOWSTHEEXACTLOCATIONONLYWW", "slowlydesparatly": "SLOWLYDESPARATLYSLOWLY",
    "cribs": "EASTNORTHEASTBERLINCLOCK", "cribs2": "BERLINCLOCKEASTNORTHEAST",
    "keys": "KRYPTOSPALIMPSESTABSCISSA", "keys2": "PALIMPSESTABSCISSAKRYPTOS", "keys3": "ABSCISSAPALIMPSESTKRYPTOS",
    "makers": "JAMESSANBORNEDWARDSCHEIDT", "makers2": "SANBORNSCHEIDT", "makers3": "SCHEIDTSANBORN",
    "cia": "CENTRALINTELLIGENCEAGENCY", "langley": "LANGLEYVIRGINIA", "webster": "WILLIAMWEBSTER",
    "pangram": "THEQUICKBROWNFOXJUMPSOVERTHELAZYDOG", "layertwo": "WESTXLAYERTWO", "idbyrows": "WESTIDBYROWS",
    "coords": "THIRTYEIGHTDEGREESFIFTYSEVENMINUTESSIXPOINTFIVESECONDSNORTH",
    "kryptosreversed": "SOTPYRK", "berlinwall": "BERLINWALL", "alexanderplatz": "ALEXANDERPLATZ",
    "weltzeituhr": "WELTZEITUHR", "mengenlehreuhr": "MENGENLEHREUHR", "tutankhamun": "TUTANKHAMUN",
    "howardcarter": "HOWARDCARTER", "egypt": "EGYPTCAIROGIZA", "yar": "DYAHR", "hill": "HILL",
}
alphs = {}
for name, s in phrases.items():
    for rn, rest in (("AZ", AZ), ("KA", KA)):
        for dn, ss in (("fwd", s), ("rev", s[::-1])):
            A = keyed_rest(ss, rest)
            assert len(A) == 26
            alphs.setdefault(A, f"{name}/{dn}/{rn}")
print(f"phrase alphabets: {len(alphs)} distinct", flush=True)

words = [ln.split("\t")[0].strip() for ln in open("vocab.txt", encoding="utf-8")]
words += [ln.strip() for ln in open("vocab_extra.txt", encoding="utf-8")]
words += [ln.strip() for ln in open("vocab_surface.txt", encoding="utf-8") if ln.strip()]
for w in dict.fromkeys(w for w in words if len(w) >= 3 and w.isalpha()):
    for rn, rest in (("AZ", AZ), ("KA", KA)):
        alphs.setdefault(keyed_rest(w, rest), f"kw:{w}/{rn}")
print(f"all alphabets (phrases + keywords, rest AZ or KA): {len(alphs):,}", flush=True)

rows_P, rows_C, names_P, names_C, seenP, seenC = [], [], [], [], set(), set()


def add(rows, names, seen, name, pm):
    t = tuple(pm)
    if t not in seen:
        seen.add(t); rows.append(pm); names.append(name)


for A, nm in alphs.items():
    pm = [A.index(ch) for ch in AZ]
    add(rows_P, names_P, seenP, nm, pm); add(rows_C, names_C, seenC, nm, pm)
    fwd = {AZ[i]: A[i] for i in range(26)}; inv = {A[i]: AZ[i] for i in range(26)}
    for T, tn in ((AZ, "AZ"), (KA, "KA")):
        add(rows_P, names_P, seenP, f"mask({nm})->{tn}", [T.index(fwd[x]) for x in AZ])
        add(rows_P, names_P, seenP, f"mask^-1({nm})->{tn}", [T.index(inv[x]) for x in AZ])
        add(rows_C, names_C, seenC, f"{tn}->mask({nm})", [T.index(inv[y]) for y in AZ])
        add(rows_C, names_C, seenC, f"{tn}->mask^-1({nm})", [T.index(fwd[y]) for y in AZ])
Pm = np.array(rows_P, dtype=np.int16); Cm = np.array(rows_C, dtype=np.int16)
print(f"P-role {len(Pm):,}  C-role {len(Cm):,}", flush=True)
pidx = {i: AZ.index(CRIB[i]) for i in POS}; cidx = {i: AZ.index(K4[i]) for i in POS}


def keys_of(M):
    M = np.ascontiguousarray((M % 26).astype(np.uint8))
    return M.view(np.dtype((np.void, M.shape[1]))).ravel()


t0, hits = time.time(), []
for p in range(1, 27):
    first, pairs = {}, []
    for i in POS:
        if i % p in first:
            pairs.append((first[i % p], i))
        else:
            first[i % p] = i
    if len(pairs) < 8:
        continue
    I = [i for i, _ in pairs]; J = [j for _, j in pairs]
    Ck = keys_of(Cm[:, [cidx[i] for i in I]] - Cm[:, [cidx[j] for j in J]])
    Cu = np.unique(Ck)
    Pd = Pm[:, [pidx[i] for i in I]] - Pm[:, [pidx[j] for j in J]]
    for form, sgn in (("Vig", 1), ("Beau", -1)):
        Pk = keys_of(sgn * Pd)
        for k in np.intersect1d(Pk, Cu):
            for n in np.nonzero(Pk == k)[0][:3]:
                for x in np.nonzero(Ck == k)[0][:3]:
                    hits.append((p, form, len(pairs), names_P[n], names_C[x]))
    print(f"period {p:2d} ({len(pairs)} checks): hits {len(hits)}  ({time.time() - t0:.0f}s)", flush=True)
print("consistent:", hits[:20] if hits else "NONE")
