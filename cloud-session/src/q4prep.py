"""Prepare plan + reduced-alphabet language model for the Quagmire IV beam solver.
usage: q4prep.py OUTPREFIX CIPHERTEXT PERIOD pos:WORD [pos:WORD ...]"""
import sys, glob, numpy as np
from q4plan import plan
from kdata import STD
out, CT, p = sys.argv[1], sys.argv[2], int(sys.argv[3])
cribs = {int(a.split(":")[0]): a.split(":")[1] for a in sys.argv[4:]}
P = plan(CT, cribs, p)
bn = [x for x in P["nodes"] if x[0] == "b"]; an = [x for x in P["nodes"] if x[0] == "a"]
roots = P["roots"]
# component order: largest first (it becomes the gauge component with offset 0)
size = {r: sum(1 for x in P["nodes"] if P["comp"][x] == r) for r in roots}
order = sorted(roots, key=lambda r: -size[r]); cid = {r: k for k, r in enumerate(order)}
A = len(an) + 1
with open(out + ".plan", "w") as f:
    f.write(f"{len(CT)} {p}\n{CT}\n{len(bn)} {len(an)} {len(roots)} {len(P['cons'])}\n")
    for x in bn + an:
        f.write(f"{x[1]} {cid[P['comp'][x]]} " + " ".join(map(str, P["forms"][x])) + "\n")
    for c in P["cons"]:
        last = max(k for k in range(p) if c[k])
        f.write(" ".join(map(str, c)) + f" {last}\n")
    rest = sorted([c for c in STD if c not in [x[1] for x in bn] and c in CT], key=lambda c: -CT.count(c))
    f.write("".join(rest) + "\n")
    f.write(" ".join(f"{i}:{ch}" for i, ch in sorted(P["known"].items())) + "\n")
print("b-nodes", "".join(x[1] for x in bn), "a-nodes", "".join(x[1] for x in an), "components", len(roots), "constraints", len(P["cons"]), "remaining cipher letters", "".join(rest))
# reduced-alphabet LM
sym = np.full(26, len(an), dtype=np.int64)
for k, x in enumerate(an): sym[ord(x[1]) - 65] = k
cnt = [None] + [np.zeros(A ** n, dtype=np.float64) for n in range(1, 6)]
for fn in sorted(glob.glob("work/*.letters")):
    t = np.frombuffer(open(fn, "rb").read(), dtype=np.uint8).astype(np.int64) - 65
    if len(t) < 10: continue
    y = sym[t]
    for n in range(1, 6):
        idx = np.zeros(len(y) - n + 1, dtype=np.int64)
        for k in range(n): idx = idx * A + y[k:len(y) - n + 1 + k]
        cnt[n] += np.bincount(idx, minlength=A ** n)
kappa = 3.0
prob = [None, cnt[1] / cnt[1].sum()]
for n in range(2, 6):
    c = cnt[n].reshape(-1, A); ctx = c.sum(axis=1, keepdims=True)
    lower = prob[n - 1].reshape(-1, A)            # P(x | shorter ctx): index by last n-2 symbols
    lower_full = np.tile(lower, (A, 1)) if n > 2 else np.tile(prob[1].reshape(1, A), (A, 1))
    prob.append(((c + kappa * lower_full) / (ctx + kappa)).reshape(-1))
with open(out + ".lm", "wb") as f:
    np.array([A], dtype=np.int32).tofile(f)
    for n in range(1, 6): np.log(prob[n]).astype(np.float32).tofile(f)
print("LM alphabet", A, "unigram probs", np.round(prob[1], 3))
