"""Plaintext autokey with long primers: lags 13..52 link the second crib to the first."""
from baseline import *
for name, sh in MODELS.items():
    out = []
    for L in range(13, 53):
        pairs = [(i, i - L) for i in POS if i - L in KNOWN]
        if len(pairs) < 4: continue
        for an, al in ALPHAS.items():
            for sg in (1, -1):
                if len({(sh[i] - sg * al.index(KNOWN[j])) % 26 for i, j in pairs}) == 1: out.append(("direct", L, an, sg, len(pairs)))
        f = {}; good = True
        for i, j in pairs:
            if f.setdefault(KNOWN[j], sh[i]) != sh[i]: good = False; break
        if good and len(pairs) - len(f) >= 3: out.append(("relabel", L, len(pairs), len(f)))
    print(f"{name:22s} {out}")
