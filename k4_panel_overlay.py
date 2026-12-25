# -*- coding: utf-8 -*-
"""Kryptos K4 - 'decrypted panel' overlay.

Rebuild the left panel with every K1-K3 cipher cell replaced by the PLAIN letter it decrypts to
(K1/K2: same position; K3: through the exact K3 transposition, found by search).  Then test whether
the K4 key is the decrypted letter at a related cell (same column on another line, small column
offsets), for 12 tableau variants and key-letter namings.  A true key matches all 24 crib letters.
"""
import math
import string

from kryptos_text import LEFT, K4

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
K1 = "BETWEENSUBTLESHADINGANDTHEABSENCEOFLIGHTLIESTHENUANCEOFIQLUSION"
K2_SCULPT = None
K3 = ("SLOWLYDESPARATLYSLOWLYTHEREMAINSOFPASSAGEDEBRISTHATENCUMBEREDTHELOWER"
      "PARTOFTHEDOORWAYWASREMOVEDWITHTREMBLINGHANDSIMADEATINYBREACHINTHEUPPER"
      "LEFTHANDCORNERANDTHENWIDENINGTHEHOLEALITTLEIINSERTEDTHECANDLEANDPEERED"
      "INTHEHOTAIRESCAPINGFROMTHECHAMBERCAUSEDTHEFLAMETOFLICKERBUTPRESENTLY"
      "DETAILSOFTHEROOMWITHINEMERGEDFROMTHEMISTXCANYOUSEEANYTHINGQ")


def quag_dec(ct, key):
    out, j = [], 0
    for ch in ct:
        if ch == "?":
            out.append("?")
            continue
        out.append(KA[(KA.index(ch) - KA.index(key[j % len(key)])) % 26])
        j += 1
    return "".join(out)


# --- cells of the left panel
cells = [(ln, col) for ln in range(28) for col in range(len(LEFT[ln]))]
flat = "".join(LEFT)
k1_len = len(LEFT[0]) + len(LEFT[1])
k2_len = sum(len(LEFT[i]) for i in range(2, 14))
k4_start = flat.index("?OBKR") + 1
plain = {}
k1p = quag_dec(flat[:k1_len], "PALIMPSEST")
k2p = quag_dec(flat[k1_len:k1_len + k2_len], "ABSCISSA")
for t in range(k1_len):
    plain[cells[t]] = k1p[t]
for t in range(k2_len):
    plain[cells[k1_len + t]] = k2p[t]

# --- exact K3 transposition: search double rotations mapping K3 cipher cells to K3 plaintext
k3_ct = flat[k1_len + k2_len:k4_start]          # includes the final '?'
n3 = len(k3_ct)
target = K3 + "?"


def rot(n, w, cw):
    rows = -(-n // w)
    cols = range(w) if cw else range(w - 1, -1, -1)
    return [r * w + c for c in cols for r in (range(rows - 1, -1, -1) if cw else range(rows)) if r * w + c < n]


best = None
singles = [((w, cw), rot(n3, w, cw)) for w in range(2, n3 // 2 + 1) for cw in (True, False)]
for k1_, s1 in singles:
    for k2_, s2 in singles:
        src = [s1[i] for i in s2]
        for direction in ("fwd", "inv"):
            if direction == "fwd":
                perm = src                                   # out[j] = ct[perm[j]]
            else:
                perm = [0] * n3
                for j, i in enumerate(src):
                    perm[i] = j
            out = "".join(k3_ct[perm[j]] for j in range(n3))
            for shift in range(n3):
                if out[shift:] + out[:shift] == target:
                    best = (k1_, k2_, direction, shift, perm)
                    break
            if best:
                break
        if best:
            break
    if best:
        break
print("exact K3 transposition:", best[:4] if best else "NOT FOUND")
if best:
    _, _, _, shift, perm = best
    for j in range(n3):                       # plaintext letter target[j] came from cipher cell perm[(j+shift)%n3]
        src_cell = cells[k1_len + k2_len + perm[(j + shift) % n3]]
        plain[src_cell] = target[j]

# --- overlay test
CRIB = {21 + i: ch for i, ch in enumerate("EASTNORTHEAST")}
CRIB.update({63 + i: ch for i, ch in enumerate("BERLINCLOCK")})
POS = sorted(CRIB)
k4_cells = cells[k4_start:]
KEYF = {"Vig": lambda c, p: (c - p) % 26, "Beau": lambda c, p: (c + p) % 26, "VBeau": lambda c, p: (p - c) % 26}
LAYOUTS = {"AZ": (AZ, AZ), "KA": (KA, KA), "KA>AZ": (KA, AZ), "AZ>KA": (AZ, KA)}
res = []
for dl in range(-24, 0):
    for s in range(-3, 4):
        keyletters = {}
        for i in POS:
            ln, col = k4_cells[i]
            cell = (ln + dl, col + s)
            ch = plain.get(cell)
            if ch and ch.isalpha():
                keyletters[i] = ch
        for ln_, (PA, CA) in LAYOUTS.items():
            for m, g in KEYF.items():
                for N in {AZ, PA, CA}:
                    sc = sum(1 for i, k in keyletters.items() if N.index(k) == g(CA.index(K4[i]), PA.index(CRIB[i])))
                    res.append((sc, dl, s, ln_, m, N[:2]))
res.sort(reverse=True)
q = 1 / 26
p_ge = lambda k: sum(math.comb(24, j) * q ** j * (1 - q) ** (24 - j) for j in range(k, 25))
print(f"{len(res):,} overlay trials; best {res[0][0]}/24 {res[0][1:]}; chance expectation of >= {res[0][0]}: "
      f"{len(res) * p_ge(res[0][0]):.1f}")
