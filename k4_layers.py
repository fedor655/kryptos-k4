# -*- coding: utf-8 -*-
"""Two simple layers ('LAYER TWO'):
 (a) periodic keyword + autokey:  key_i = K[i mod L] + m * X(src_{i-l})   (src = plaintext or ciphertext,
     multiplier m = 1..25, lag l = 1..20, letters numbered in AZ or KA)
 (b) periodic keyword + running key from a sculpture text:  key_i = K[i mod L] + s * N(S[off + i])
Exact: residual key_i - (known layer) must be periodic with period L (1..30).  12 standard tableaux.
Reported only with >= 6 periodic checks; expected chance hits are printed."""
import itertools
import string

import numpy as np

import k4_panel_overlay as PO
from kryptos_text import K4, LEFT, TABLEAU, MORSE

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
CRIB = {21 + i: ch for i, ch in enumerate("EASTNORTHEAST")}
CRIB.update({63 + i: ch for i, ch in enumerate("BERLINCLOCK")})
POS = sorted(CRIB)
TABLES = {"AZ": (AZ, AZ), "KA": (KA, KA), "KA>AZ": (KA, AZ), "AZ>KA": (AZ, KA)}
FORMS = {"Vig": lambda c, p: (c - p) % 26, "Beau": lambda c, p: (c + p) % 26, "VBeau": lambda c, p: (p - c) % 26}
KEYS = {(tn, fn): np.array([g(CA.index(K4[i]), PA.index(CRIB[i])) for i in POS])
        for (tn, (PA, CA)), (fn, g) in itertools.product(TABLES.items(), FORMS.items())}


def periodic_ok(res, pos, L):
    """res: (M, len(pos)) residuals; returns mask of rows consistent with period L and #checks."""
    first, ok = {}, np.ones(res.shape[0], dtype=bool)
    for j, i in enumerate(pos):
        s = i % L
        if s in first:
            ok &= res[:, j] == res[:, first[s]]
        else:
            first[s] = j
    return ok, len(pos) - len(first)


hits, expected, tested = [], 0.0, 0
# (a) periodic + autokey
for (v, k), (xn, X), src in itertools.product(KEYS.items(), (("AZ", AZ), ("KA", KA)), ("p", "c")):
    for l in range(1, 21):
        pos = [i for i in POS if (i - l) in CRIB] if src == "p" else [i for i in POS if i - l >= 0]
        if len(pos) < 6:
            continue
        idx = [POS.index(i) for i in pos]
        x = np.array([X.index(CRIB[i - l] if src == "p" else K4[i - l]) for i in pos])
        m = np.arange(1, 26)[:, None]
        res = (k[idx][None, :] - m * x[None, :]) % 26
        for L in range(1, 31):
            ok, ch = periodic_ok(res, pos, L)
            tested += 25; expected += 25 * 26.0 ** -ch
            if ch >= 6:
                for mi in np.nonzero(ok)[0]:
                    hits.append(("autokey", v, xn, src, l, int(mi) + 1, L, ch))
print(f"(a) periodic + autokey: {tested:,} settings, chance expectation (all checks) {expected:.1f};"
      f" consistent with >= 6 checks: {hits[:8] if hits else 'NONE'}")

# (b) periodic + running key from sculpture texts
srcs = {"K1": PO.K1, "K2": PO.k2p.replace("?", ""), "K3": PO.K3, "sculptureCT": "".join(LEFT).replace("?", ""),
        "tableau": "".join(TABLEAU), "morse": "".join(ch for ch in "".join(MORSE) if ch.isalpha()), "K4": K4}
hits2, tested2 = [], 0
P = np.array(POS)
for (sn, S), rev in itertools.product(srcs.items(), (False, True)):
    S2 = (S[::-1] if rev else S)
    S2 = S2 * (200 // len(S2) + 2)
    n = len(S)
    for N, nn in ((AZ, "AZ"), (KA, "KA")):
        arr = np.array([N.index(ch) for ch in S2])
        run = arr[(np.arange(n)[:, None] + P[None, :])]           # (offsets, 24)
        for (v, k), sgn in itertools.product(KEYS.items(), (1, -1)):
            res = (k[None, :] - sgn * run) % 26
            for L in range(1, 31):
                ok, ch = periodic_ok(res, POS, L)
                tested2 += n
                if ch >= 6 and ok.any():
                    for off in np.nonzero(ok)[0][:3]:
                        hits2.append(("runkey+periodic", sn, rev, int(off), nn, v, sgn, L, ch))
print(f"(b) periodic + running key from sculpture texts: {tested2:,} settings; consistent with >= 6 checks:"
      f" {hits2[:8] if hits2 else 'NONE'}")
