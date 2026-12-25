# -*- coding: utf-8 -*-
"""Any monoalphabetic substitution + TWO transposition layers ('LAYER TWO'), exact:
  fixed layer  = K3-style rotation (columnar with identity or reversed column order, width 2..48)
  searched layer = columnar with ANY column order (width 2..maxw2), found by backtracking on the clue constraints
  (same plain letter -> same cipher letter, different -> different), the fixed layer before or after it,
  substitution before (A) or after (B) the transpositions.
Also: single-layer ROW permutation (text in rows of width w, rows read in any order), widths 5..48.
usage: python k4_mono_transpose2.py [maxw2] [workers]"""
import random
import string
import sys
import time
from multiprocessing import Pool

from kryptos_text import K4

AZ = string.ascii_uppercase
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
CRIB = {s + i: ch for s, w in CRIBS for i, ch in enumerate(w)}
n = 97


def rotation(w, rev):
    rows = (n + w - 1) // w
    cols = range(w - 1, -1, -1) if rev else range(w)
    return [r * w + c for c in cols for r in range(rows) if r * w + c < n]       # out[t] = in[R[t]]


def columns(w):
    rows = (n + w - 1) // w
    return [[r * w + c for r in range(rows) if r * w + c < n] for c in range(w)]


def rows_of(w):
    return [list(range(i, min(i + w, n))) for i in range(0, n, w)]


def search(segments, direction, Rf, fixed_first, ct=None):
    """segments: list of input-position lists of the searched layer (read out in the searched order).
    Rf: fixed layer map (out[t] = in[Rf[t]]) or None.  Returns consistent segment orders."""
    ct = ct or K4
    Rfinv = None
    if Rf is not None:
        Rfinv = [0] * n
        for t, p in enumerate(Rf):
            Rfinv[p] = t
    m = len(segments)
    # for each segment, precompute for offset r within it the (plain_pos, cipher_pos) rule
    hits = []
    order, used = [], [False] * m
    p2c, c2p = {}, {}

    def pairs_for(seg, start):
        out = []
        for r, q in enumerate(seg):                 # q = input position of the searched layer, output pos = start+r
            if direction == "A":
                if Rf is None:
                    pp, cp = q, start + r
                elif fixed_first:
                    pp, cp = Rf[q], start + r
                else:
                    pp, cp = q, Rfinv[start + r]
            else:
                if Rf is None:
                    pp, cp = start + r, q
                elif fixed_first:
                    pp, cp = start + r, Rf[q]
                else:
                    pp, cp = Rfinv[start + r], q
            if pp in CRIB:
                out.append((CRIB[pp], ct[cp]))
        return out

    def rec(start):
        if start >= n:
            hits.append((tuple(order), dict(p2c)))
            return
        for s in range(m):
            if used[s]:
                continue
            added, ok = [], True
            for pl, ci in pairs_for(segments[s], start):
                if pl in p2c:
                    if p2c[pl] != ci:
                        ok = False
                        break
                elif ci in c2p:
                    ok = False
                    break
                else:
                    p2c[pl] = ci
                    c2p[ci] = pl
                    added.append(pl)
            if ok:
                used[s] = True
                order.append(s)
                rec(start + len(segments[s]))
                order.pop()
                used[s] = False
            for pl in added:
                del c2p[p2c[pl]]
                del p2c[pl]

    rec(0)
    return hits


def work(job):
    kind, args = job
    t0 = time.time()
    if kind == "rows":
        w, direction = args
        h = search(rows_of(w), direction, None, True)
    else:
        w1, rev, w2, direction, fixed_first = args
        h = search(columns(w2), direction, rotation(w1, rev), fixed_first)
    return job, len(h), time.time() - t0


if __name__ == "__main__":
    maxw2 = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    # planted control: substitution, rotation(w1=11, rev) first, then columnar w2=9 random order (direction A)
    rnd = random.Random(8)
    A = list(AZ); rnd.shuffle(A)
    pt = "THEDEADDROPLIESJUSTTOEASTNORTHEASTOFTHESQUAREANDSOUTHOFTHEGREATBERLINCLOCKWHEREALLTHECROWDSGATHER"
    sub = [A[AZ.index(ch)] for ch in pt]
    Rf = rotation(11, True)
    x = [sub[Rf[t]] for t in range(n)]
    order = tuple(rnd.sample(range(9), 9))
    cols = columns(9)
    ct = "".join(x[q] for s in order for q in cols[s])
    h = search(columns(9), "A", Rf, True, ct)
    print(f"planted control (A, rotation 11 rev then columnar 9 order {order}): found {[o for o, _ in h]}", flush=True)
    jobs = [("rows", (w, d)) for w in range(5, 49) for d in ("A", "B")]
    jobs += [("two", (w1, rev, w2, d, ff)) for w2 in range(2, maxw2 + 1) for w1 in range(2, 49)
             for rev in (False, True) for d in ("A", "B") for ff in (True, False)]
    jobs.sort(key=lambda j: -(j[1][0] if j[0] == "rows" else j[1][2]))
    print(f"{len(jobs)} searches", flush=True)
    t0 = time.time()
    tot = 0
    bad = []
    with Pool(workers) as pool:
        for k, (job, nh, dt) in enumerate(pool.imap_unordered(work, jobs)):
            tot += nh
            if nh:
                bad.append(job)
                print("  HIT", job, nh, flush=True)
            if k % 200 == 0:
                print(f"  {k + 1}/{len(jobs)} searches, consistent so far {tot} ({time.time() - t0:.0f}s)", flush=True)
    print(f"done in {time.time() - t0:.0f}s; consistent configurations: {tot}")
    for b in bad[:30]:
        print("  HIT", b)
