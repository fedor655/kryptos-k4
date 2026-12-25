"""Transposition (structured families + columnar <=8) followed/preceded by a running-key cipher whose key is
English: score the key fragments implied at plaintext positions 22-34 and 64-74."""
import numpy as np, itertools
from kdata import *
Q = np.load("work/quad.npy"); N = 97
c4 = np.frombuffer(K4.encode(), dtype=np.uint8).astype(np.int64) - 65
perms = np.fromfile("work/perms.bin", dtype=np.uint8).reshape(-1, N)
cols = []
for w in range(2, 9):
    rows = (N + w - 1) // w
    for order in itertools.permutations(range(w)):
        for var in range(3):
            pi = np.zeros(N, dtype=np.uint8); c = 0
            for oi, col in enumerate(order):
                idx = [r * w + col for r in range(rows) if r * w + col < N]
                if var == 1 or (var == 2 and oi % 2): idx = idx[::-1]
                for j in idx: pi[j] = c; c += 1
            cols.append(pi)
cols = np.array(cols, dtype=np.uint8)
allp = np.concatenate([perms, np.argsort(perms, axis=1).astype(np.uint8), cols, np.argsort(cols, axis=1).astype(np.uint8)])
allp = np.unique(allp, axis=0)
print("distinct permutations:", len(allp))
POS = sorted(KNOWN); kp = np.array(POS); Pl = np.array([ord(KNOWN[i]) - 65 for i in POS])
idx = {"STD": np.array([STD.index(ch) for ch in STD]), "KA": np.array([KA.index(ch) for ch in STD])}
inv = {"STD": np.arange(26), "KA": np.array([ord(ch) - 65 for ch in KA])}
def best(ctarr, label, topn=10):
    cl = ctarr[allp[:, kp].astype(np.int64)]            # cipher letters aligned with plaintext crib positions
    out = []
    for pa, ca in itertools.product(("STD", "KA"), repeat=2):
        p = idx[pa][Pl][None, :]; c = idx[ca][cl]
        for v, s in (("vig", (c - p) % 26), ("beau", (c + p) % 26), ("var", (p - c) % 26)):
            for ki in ("STD", "KA"):
                k = inv[ki][s]
                sc = np.zeros(len(allp))
                for a, b in ((0, 13), (13, 24)):
                    f = k[:, a:b]
                    sc += Q[f[:, :-3] * 17576 + f[:, 1:-2] * 676 + f[:, 2:-1] * 26 + f[:, 3:]].sum(axis=1)
                sc /= 18
                for i in np.argsort(-sc)[:topn]:
                    out.append((float(sc[i]), f"{v} P={pa} C={ca} KI={ki}", int(i), "".join(chr(65 + x) for x in k[i, :13]) + " | " + "".join(chr(65 + x) for x in k[i, 13:])))
    out.sort(reverse=True)
    print(f"--- {label}")
    for o in out[:topn]: print(f"{o[0]:.3f} {o[1]:26s} perm#{o[2]:7d} key: {o[3]}")
    return out[0][0]
obs = best(c4, "REAL K4", 12)
rng = np.random.default_rng(3)
nb = [best(rng.permutation(c4), f"null {t} (shuffled ciphertext)", 1) for t in range(5)]
print("observed best", round(obs, 3), "null bests", [round(x, 3) for x in nb])
