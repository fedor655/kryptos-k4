"""'Matrix' key: write the text in rows of width w (start offset o); key = colkey[c] + rowkey[r] (any letters).
Linear consistency over Z26 (solved mod 2 and mod 13)."""
import numpy as np
from baseline import *
def consistent(sh, varidx, nvar):
    for m in (2, 13):
        M = np.zeros((len(POS), nvar + 1), dtype=np.int64)
        for r, i in enumerate(POS):
            for v in varidx(i): M[r, v] = (M[r, v] + 1) % m
            M[r, -1] = sh[i] % m
        row = 0
        for c in range(nvar):
            piv = next((rr for rr in range(row, len(M)) if M[rr, c] % m), None)
            if piv is None: continue
            M[[row, piv]] = M[[piv, row]]
            M[row] = (M[row] * pow(int(M[row, c]), -1, m)) % m
            for rr in range(len(M)):
                if rr != row and M[rr, c]: M[rr] = (M[rr] - M[rr, c] * M[row]) % m
            row += 1
        if any(M[rr, -1] % m for rr in range(row, len(M))): return False, row
    return True, row
tested = 0; hits = []
for name, sh in MODELS.items():
    for w in range(2, 49):
        for o in range(w):
            rows = sorted({(i + o) // w for i in POS}); rmap = {r: k for k, r in enumerate(rows)}
            nvar = w + len(rows)
            ok, rank = consistent(sh, lambda i: (((i + o) % w), w + rmap[(i + o) // w]), nvar)
            tested += 1
            if ok and 24 - rank >= 4:        # at least 4 redundant equations satisfied
                hits.append((name, w, o, 24 - rank))
            # snake variant: odd rows reversed
            ok, rank = consistent(sh, lambda i: ((((i + o) % w) if ((i + o) // w) % 2 == 0 else w - 1 - ((i + o) % w)), w + rmap[(i + o) // w]), nvar)
            tested += 1
            if ok and 24 - rank >= 4: hits.append((name, w, o, 24 - rank, "snake"))
print("grids tested:", tested, "consistent with >=4 redundant equations:", hits)
