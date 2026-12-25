"""Nulls hypothesis: some ciphertext letters are nulls (a fixed letter, or every n-th position);
after deleting them, is a periodic key consistent (12 tableau models)?"""
import itertools
from collections import Counter
from baseline import *
crib_ct = {K4[i] for i in POS}
cands = [c for c in STD if c not in crib_ct and c in K4]
print("letters that could be nulls (not used as crib ciphertext):", "".join(cands))
def test(newidx, label, maxp=26, slip=1):
    out = []
    for name, sh in MODELS.items():
        for p in range(1, maxp + 1):
            cls = {}
            for i in POS: cls.setdefault(newidx[i] % p, []).append(sh[i])
            ncol = sum(len(v) - 1 for v in cls.values())
            err = sum(len(v) - max(Counter(v).values()) for v in cls.values())
            if ncol >= 6 and err <= slip:
                out.append((label, name, p, ncol, err))
    return out
hits = []
n = 0
for k in (1, 2, 3):
    for combo in itertools.combinations(cands, k):
        newidx = {}; c = 0
        for i, ch in enumerate(K4):
            newidx[i] = c
            if ch not in combo: c += 1
        hits += test(newidx, "null letters " + "".join(combo)); n += 1
# positional nulls: every m-th position (offset o) is a null, crib positions excluded automatically if they'd be nulls
for m in range(2, 40):
    for o in range(m):
        if any((i - o) % m == 0 for i in POS): continue
        newidx = {}; c = 0
        for i in range(97):
            newidx[i] = c
            if (i - o) % m != 0: c += 1
        hits += test(newidx, f"null every {m} offset {o}"); n += 1
# key restarts after each W (W counted or not) combined with period
print("configurations tested:", n, " hits (>=6 collisions, <=1 slip):", len(hits))
for h in hits[:40]: print(h)
