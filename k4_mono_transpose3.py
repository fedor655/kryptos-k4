# -*- coding: utf-8 -*-
"""Any monoalphabetic substitution + DOUBLE columnar transposition with ARBITRARY orders in both layers, exact:
first layer width w1 (2..maxw1, every column order enumerated), second layer width w2 (2..maxw2, order found by
backtracking on the clue constraints), substitution before (A) or after (B) the transpositions.
usage: python k4_mono_transpose3.py [maxw1] [maxw2] [workers]"""
import itertools
import random
import string
import sys
import time
from multiprocessing import Pool

from kryptos_text import K4
from k4_mono_transpose2 import search, columns, CRIB, n

AZ = string.ascii_uppercase


def colmap(w, order):
    cols = columns(w)
    return [q for s in order for q in cols[s]]            # out[t] = in[R[t]]


def work(job):
    w1, w2, direction = job
    t0 = time.time()
    tot, hits = 0, []
    for order1 in itertools.permutations(range(w1)):
        Rf = colmap(w1, order1)
        for fixed_first in (True, False):
            h = search(columns(w2), direction, Rf, fixed_first)
            tot += 1
            if h:
                hits.append((order1, fixed_first, [o for o, _ in h][:3]))
    return job, tot, hits, time.time() - t0


if __name__ == "__main__":
    maxw1 = int(sys.argv[1]) if len(sys.argv) > 1 else 7
    maxw2 = int(sys.argv[2]) if len(sys.argv) > 2 else 12
    workers = int(sys.argv[3]) if len(sys.argv) > 3 else 6
    # planted control: A, layer1 w=5 order (3,0,4,1,2) first, then layer2 w=8 random order
    rnd = random.Random(21)
    A = list(AZ); rnd.shuffle(A)
    pt = "THEDEADDROPLIESJUSTTOEASTNORTHEASTOFTHESQUAREANDSOUTHOFTHEGREATBERLINCLOCKWHEREALLTHECROWDSGATHER"
    sub = [A[AZ.index(ch)] for ch in pt]
    R1 = colmap(5, (3, 0, 4, 1, 2))
    x = [sub[R1[t]] for t in range(n)]
    o2 = tuple(rnd.sample(range(8), 8))
    ct = "".join(x[q] for q in colmap(8, o2))
    h = search(columns(8), "A", R1, True, ct)
    print(f"planted control: order2 {o2} found: {o2 in [o for o, _ in h]} ({len(h)} equivalent orders)", flush=True)
    jobs = [(w1, w2, d) for w1 in range(2, maxw1 + 1) for w2 in range(2, maxw2 + 1) for d in ("A", "B")]
    jobs.sort(key=lambda j: -(j[0] * 10 + j[1]))
    t0 = time.time()
    total, allhits = 0, []
    with Pool(workers) as pool:
        for k, (job, tot, hits, dt) in enumerate(pool.imap_unordered(work, jobs)):
            total += tot
            allhits += [(job, h) for h in hits]
            if hits or k % 20 == 0:
                print(f"  {k + 1}/{len(jobs)} jobs ({job}): {tot} searches, hits {len(hits)} ({time.time() - t0:.0f}s)", flush=True)
    print(f"done in {time.time() - t0:.0f}s; {total:,} searches; consistent configurations: {len(allhits)}")
    for h in allhits[:30]:
        print("  HIT", h)
