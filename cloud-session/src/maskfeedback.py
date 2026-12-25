"""Unknown mono table on the plaintext + linear ciphertext feedback:  sigma(P_i) = C_i - c*C_{i-L} (- c2*C_{i-L2})."""
import itertools
from kdata import *
POS = sorted(KNOWN); hits = []
def inj(vals):
    f, g = {}, {}
    for i, v in vals:
        if f.setdefault(KNOWN[i], v) != v or g.setdefault(v, KNOWN[i]) != KNOWN[i]: return False
    return True
for can, ca in (("STD", STD), ("KA", KA)):
    for L in range(1, 21):
        for c in range(1, 26):
            if inj([(i, (ca.index(K4[i]) - c * ca.index(K4[i - L])) % 26) for i in POS]): hits.append((can, L, c))
    for L1, L2 in itertools.combinations(range(1, 13), 2):
        for c1 in range(1, 26):
            for c2 in range(1, 26):
                if inj([(i, (ca.index(K4[i]) - c1 * ca.index(K4[i - L1]) - c2 * ca.index(K4[i - L2])) % 26) for i in POS]): hits.append((can, L1, L2, c1, c2))
print("mask + linear ciphertext feedback, consistent parameter sets:", hits)
