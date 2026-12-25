"""Reproduces R. Bean's observation: the same plaintext letter tends to be enciphered to NEARBY cipher letters
(in plain A-Z order), quantifies it, and tests the 'fixed table + small key' reading against K4's flat frequencies."""
import itertools, random
import numpy as np
from collections import defaultdict
from kdata import *
POS = sorted(KNOWN)
def groups(by="plain"):
    g = defaultdict(list)
    for i in POS: (g[KNOWN[i]] if by == "plain" else g[K4[i]]).append(K4[i] if by == "plain" else KNOWN[i])
    return g
print("plaintext letter -> cipher letters at crib positions:")
for k, v in sorted(groups().items()): print("  ", k, "->", " ".join(v))
def close(alpha, by, thr):
    c = t = 0
    for v in groups(by).values():
        for a, b in itertools.combinations([alpha.index(x) for x in v], 2):
            d = min((a - b) % 26, (b - a) % 26); t += 1; c += d <= thr
    return c, t
for nm, al in (("A-Z", STD), ("KRYPTOS alphabet", KA)):
    print(f"same plaintext letter -> cipher letters within 4 places in {nm}: {close(al, 'plain', 4)}; "
          f"same cipher letter -> plaintext letters within 4: {close(al, 'cipher', 4)}")
random.seed(0)
def null_p(thr, obs, n=20000):
    cnt = 0
    for _ in range(n):
        g = defaultdict(list)
        for i in POS: g[KNOWN[i]].append(random.randrange(26))
        cl = sum(min((a - b) % 26, (b - a) % 26) <= thr for v in g.values() for a, b in itertools.combinations(v, 2))
        cnt += cl >= obs
    return cnt / n
for thr in range(1, 8):
    c, t = close(STD, "plain", thr)
    print(f"threshold {thr}: observed {c}/{t} close pairs, P(random cipher letters do as well) = {null_p(thr, c):.4f}")
# counter-test: would a narrow-key cipher produce frequencies as flat as K4's?
rng = np.random.default_rng(1)
src = K1PT + K2PT.replace("?", "") + K3PT
def ioc(a):
    c = np.bincount(a, minlength=26); n = len(a); return (c * (c - 1)).sum() / (n * (n - 1))
obs = ioc(np.frombuffer(K4.encode(), dtype=np.uint8) - 65)
print(f"\nK4 index of coincidence: {obs:.4f}")
for w in (1, 3, 5, 6, 10, 26):
    v = []
    for _ in range(5000):
        st = rng.integers(0, len(src) - 97); pt = np.frombuffer(src[st:st + 97].encode(), dtype=np.uint8) - 65
        v.append(ioc((rng.permutation(26)[pt] + rng.integers(0, w, 97)) % 26))
    v = np.array(v)
    print(f"mixed table + key drawn from {w:2d} consecutive shifts: IoC mean {v.mean():.4f} sd {v.std():.4f}  P(IoC <= K4's) = {(v <= obs).mean():.4f}")
