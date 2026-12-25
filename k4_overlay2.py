# -*- coding: utf-8 -*-
"""Physical layout keys.  Each K4 letter has (row, col) on the cipher panel.
 (1) key = a*col + b*row + d (mod 26), standard tableaux: exact linear system; with one arbitrary alphabet:
     key known up to the constant -> vectorised Q1/Q2 check (from k4_routes.check)
 (2) overlay with shift: key letter = panel[row+dr][col+dc] for the cipher panel itself ('layer two') and for
     the tableau, all shifts (wrapping), one arbitrary alphabet allowed (covers the 12 standard tableaux)."""
import io
import itertools
import string
from contextlib import redirect_stdout

import numpy as np

from kryptos_text import K4, LEFT, TABLEAU
with redirect_stdout(io.StringIO()):
    src = open("k4_routes.py", encoding="utf-8").read().split("panels = {")[0]
    ns = {}
    exec(src, ns)
check, POS = ns["check"], ns["POS"]
AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"

# locate K4 on the cipher panel
flat = [(r, c, ch) for r, line in enumerate(LEFT) for c, ch in enumerate(line)]
text = "".join(ch for _, _, ch in flat)
start = text.rfind(K4)
assert start >= 0, "K4 not found on panel"
coords = [(flat[start + i][0], flat[start + i][1]) for i in range(97)]
print("K4 occupies panel rows", sorted({r for r, _ in coords}), "; first letter at", coords[0])

# (1) linear in coordinates
rows = np.array([coords[i][0] for i in POS]); cols = np.array([coords[i][1] for i in POS])
K = np.array([[(a * c + b * r) % 26 for c, r in zip(cols, rows)] for a in range(26) for b in range(26)])
ok = check(K)
print("(1) key = a*col + b*row (+const), one arbitrary alphabet (covers standard tableaux):",
      [(divmod(int(x), 26)) for x in np.nonzero(ok)[0]] or "NONE")

# (2) overlays with shifts
hits, total = [], 0
for pname, panel in (("cipher panel", LEFT), ("tableau", TABLEAU)):
    R = len(panel)
    for N, nn in ((AZ, "AZ"), (KA, "KA")):
        Ks, names, valid = [], [], []
        for dr in range(-R + 1, R):
            for dc in range(-33, 34):
                row = []
                good = True
                for i in POS:
                    r, c = coords[i]
                    rr = (r + dr) % R
                    line = panel[rr]
                    ch = line[(c + dc) % len(line)]
                    if ch not in N:
                        good = False; break
                    row.append(N.index(ch))
                if good:
                    Ks.append(row); names.append((dr, dc))
        Ks = np.array(Ks)
        total += len(Ks)
        okm = check(Ks)
        hits += [(pname, nn, names[j]) for j in np.nonzero(okm)[0]]
print(f"(2) overlay shifts tested: {total:,} (x 8 alphabet/sign combos); consistent: {hits if hits else 'NONE'}")
