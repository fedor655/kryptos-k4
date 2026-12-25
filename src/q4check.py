"""Find the rank of the true solution among stage-1 candidates (planted test). Chunked to limit memory."""
import sys, numpy as np
prefix, truthfile = sys.argv[1], sys.argv[2]; bins = sys.argv[3:]
PT, CT = open(truthfile).read().split("\n")[:2]
plan = open(prefix + ".plan").read().split("\n")
N, P = map(int, plan[0].split()); NB, NA, NCOMP, NCONS = map(int, plan[2].split())
nodes = [l.split()[0] for l in plan[3:3 + NB + NA]]; aletters = nodes[NB:]
dt = np.dtype([("score", "<f4"), ("s", "i1", 16), ("b", "i1", 26), ("sym", "i1", 26)])
ct = np.array([ord(x) - 65 for x in CT])
truth = np.array([aletters.index(ch) if ch in aletters else NA for ch in PT])
found = []; allscores = []
for b in bins:
    mm = np.memmap(b, dtype=dt, mode="r")
    det = np.where(mm["b"][0][ct] >= 0)[0]
    for st in range(0, len(mm), 200000):
        c = mm[st:st + 200000]
        bv = c["b"][:, ct[det]].astype(np.int16); sh = c["s"][:, det % P].astype(np.int16)
        slot = (bv - sh) % 26
        sym = np.take_along_axis(c["sym"].astype(np.int16), slot, axis=1)
        match = (sym == truth[det][None, :]).all(axis=1)
        for i in np.where(match)[0]: found.append(float(c["score"][i]))
        allscores.append(np.array(c["score"]))
alls = np.concatenate(allscores)
print("candidates:", len(alls), "score range", alls.max(), alls.min())
for f in found[:5]: print("TRUE solution present: score", round(f, 2), " rank", int((alls > f).sum()) + 1)
if not found: print("true solution NOT among kept candidates")
