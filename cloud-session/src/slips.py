"""Periodic key with enciphering slips allowed: minimal number of crib letters that must be discarded."""
from baseline import *
from collections import Counter
import random
def min_err(sh, p, off=0):
    cls = {}
    for i in POS: cls.setdefault((i + off) % p, []).append(sh[i])
    return sum(len(v) - max(Counter(v).values()) for v in cls.values())
print("min #crib letters to discard for a periodic key (rows: model, cols: period 1..20)")
print(" " * 22 + " ".join(f"{p:2d}" for p in range(1, 21)))
for name, sh in MODELS.items():
    print(f"{name:22s} " + " ".join(f"{min_err(sh, p):2d}" for p in range(1, 21)))
# null expectation: random shifts
random.seed(5)
import statistics
print("null (random shifts) mean / 1st percentile:")
row_m, row_q = [], []
for p in range(1, 21):
    xs = sorted(min_err({i: random.randrange(26) for i in POS}, p) for _ in range(4000))
    row_m.append(statistics.mean(xs)); row_q.append(xs[40])
print(" " * 22 + " ".join(f"{m:2.0f}" for m in row_m))
print(" " * 22 + " ".join(f"{q:2d}" for q in row_q))
# W-restart hypothesis: key index restarts after each W (segment-relative index), W itself skipped or counted
wpos = [i for i, c in enumerate(K4) if c == "W"]
def segidx(i, count_w):
    prev = [w for w in wpos if w < i]
    start = (prev[-1] + (0 if count_w else 1)) if prev else 0
    return i - start
print("\nW-restart: key index = offset inside W-delimited segment; min discards per period (1..20) and 'aperiodic same key each segment'")
for name, sh in MODELS.items():
    for cw in (0, 1):
        row = []
        for p in list(range(1, 21)) + [1000]:
            cls = {}
            for i in POS: cls.setdefault(segidx(i, cw) % p, []).append(sh[i])
            row.append(sum(len(v) - max(Counter(v).values()) for v in cls.values()))
        print(f"{name:22s} cw={cw} " + " ".join(f"{x:2d}" for x in row))
