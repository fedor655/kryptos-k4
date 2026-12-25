import numpy as np, itertools
from baseline import *
def solvable(sh, periods):
    off = np.cumsum([0] + list(periods)); nvar = off[-1]
    for m in (2, 13):
        M = np.zeros((len(POS), nvar + 1), dtype=np.int64)
        for r, i in enumerate(POS):
            for t, p in enumerate(periods): M[r, off[t] + i % p] = 1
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
        if any(M[rr, -1] % m for rr in range(row, len(M))): return False
    return True
tested = 0
for name, sh in MODELS.items():
    hits = []
    for p, q, r in itertools.combinations_with_replacement(range(2, 19), 3):
        if p + q + r - 2 >= 22: continue
        tested += 1
        if solvable(sh, (p, q, r)): hits.append((p, q, r))
    print(f"{name:22s} three overlaid keys, consistent (p,q,r) with p+q+r<=23: {hits}")
print("triples tested per model:", tested // 12)
# plaintext autokey with arbitrary relabel, lag 1..12: shift_i = f(P[i-L]) must be a function
print("\nplaintext-autokey (shift_i = f(P[i-L]), f arbitrary), lags 1..12:")
for name, sh in MODELS.items():
    ok = []
    for L in range(1, 13):
        f = {}; good = True; n = 0
        for i in POS:
            if i - L in KNOWN:
                n += 1
                if f.setdefault(KNOWN[i - L], sh[i]) != sh[i]: good = False; break
        if good and n - len(f) >= 3: ok.append((L, n, len(f)))
    print(f"{name:22s} {ok}")
