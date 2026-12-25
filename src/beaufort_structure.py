"""Structure of the key implied by the cribs when K4 is read as Beaufort on plain A-Z (key = C + P mod 26).
Everything here is post-hoc pattern hunting; p-values are given WITH that caveat."""
import random
from collections import Counter
from baseline import *
sh = MODELS["beau:P=STD,C=STD"]; vals = [sh[i] for i in POS]
print("positions 22-34:", [sh[i] for i in range(21, 34)], "".join(STD[sh[i]] for i in range(21, 34)))
print("positions 64-74:", [sh[i] for i in range(63, 74)], "".join(STD[sh[i]] for i in range(63, 74)))
c = Counter(vals); print("value counts:", sorted(c.items(), key=lambda x: -x[1]))
def stats(v):
    cnt = Counter(v); n = len(v)
    ioc = sum(x * (x - 1) for x in cnt.values()) / (n * (n - 1))
    win20 = max(sum(1 for x in v if (x - s) % 26 < 20) for s in range(26))
    lattice = max(sum(1 for x in v if x % 4 == r) for r in range(4))
    return ioc, win20, lattice
obs = stats(vals); print(f"IoC {obs[0]:.4f}; values inside the best window of 20 consecutive residues: {obs[1]}/24; values in the best residue class mod 4: {obs[2]}/24")
random.seed(1); N = 100000; hit = [0, 0, 0]
for _ in range(N):
    s = stats([random.randrange(26) for _ in range(24)])
    for k in range(3): hit[k] += s[k] >= obs[k]
print(f"P(random key does as well): IoC {hit[0]/N:.4f}, window-of-20 {hit[1]/N:.4f}, mod-4 class {hit[2]/N:.4f}  (each for ONE model; 12 models were looked at)")
