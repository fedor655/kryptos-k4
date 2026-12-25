# -*- coding: utf-8 -*-
"""ANY monoalphabetic substitution (hand-made alphabet, Caesar, keyword alphabet...) + columnar transposition, exact.
For a given transposition the cribs give 24 (plain, cipher) letter pairs that must form a consistent injective map:
same plain letter -> same cipher letter (11 equalities), different plain letters -> different cipher letters.
Column orders are searched by backtracking with these constraints, so EVERY order is covered up to width 22.
Direction A: plaintext written in rows of width w, substituted, read out by columns (in some order) = K4.
Direction B: K4 written in rows of width w, read out by columns = substituted plaintext.
Also: K3-style double 'rotation' (two identity/reversed columnar layers of widths 2..48).
usage: python k4_mono_transpose.py [maxwidth] [workers]"""
import itertools
import string
import sys
import time
from multiprocessing import Pool

from kryptos_text import K4

AZ = string.ascii_uppercase
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
CRIB = {s + i: ch for s, w in CRIBS for i, ch in enumerate(w)}
n = 97
CT = K4


def search(w, direction, ct=CT):
    """backtracking over column orders; yields (order, p2c) for every consistent order"""
    lens = [sum(1 for r in range((n + w - 1) // w) if r * w + c < n) for c in range(w)]
    rows = (n + w - 1) // w
    # per column: list of (r, plain position) with crib letters, for direction A (plain pos = r*w+c)
    colcribA = [[(r, r * w + c) for r in range(rows) if r * w + c < n and (r * w + c) in CRIB] for c in range(w)]
    hits = []
    order = []
    used = [False] * w
    p2c, c2p = {}, {}

    def rec(start):
        if start >= n:
            hits.append((tuple(order), dict(p2c)))
            return
        for c in range(w):
            if used[c]:
                continue
            added = []
            ok = True
            if direction == "A":
                pairs = ((CRIB[p], ct[start + r]) for r, p in colcribA[c])
            else:
                pairs = ((CRIB[start + r], ct[r * w + c]) for r in range(lens[c]) if (start + r) in CRIB)
            for pl, ci in pairs:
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
                used[c] = True
                order.append(c)
                rec(start + lens[c])
                order.pop()
                used[c] = False
            for pl in added:
                del c2p[p2c[pl]]
                del p2c[pl]

    rec(0)
    return hits


def decrypt(w, order, direction, p2c, ct=CT):
    """apply the inverse transposition; known letters via p2c, unknown as '.'"""
    rows = (n + w - 1) // w
    lens = [sum(1 for r in range(rows) if r * w + c < n) for c in range(w)]
    c2p = {v: k for k, v in p2c.items()}
    out = ["."] * n
    start = 0
    for c in order:
        for r in range(lens[c]):
            if direction == "A":
                out[r * w + c] = c2p.get(ct[start + r], ".")
            else:
                out[start + r] = c2p.get(ct[r * w + c], ".")
        start += lens[c]
    return "".join(out)


def work(job):
    w, direction = job
    t0 = time.time()
    hits = search(w, direction)
    return w, direction, hits, time.time() - t0


def k3_style():
    """two identity/reversed columnar layers (K3 used widths 24 then 8) with any monoalphabetic substitution"""
    hits = []
    for w1 in range(2, 49):
        for w2 in range(2, 49):
            for o1 in ("id", "rev"):
                for o2 in ("id", "rev"):
                    for direction in ("A", "B"):
                        # compose: position maps
                        def layer(w, o):
                            rows = (n + w - 1) // w
                            cols = range(w) if o == "id" else range(w - 1, -1, -1)
                            return [r * w + c for c in cols for r in range(rows) if r * w + c < n]   # out[t] = in[R[t]]
                        R1, R2 = layer(w1, o1), layer(w2, o2)
                        R = [R1[R2[t]] for t in range(n)]            # out[t] = in[R1[R2[t]]]
                        if direction == "A":
                            inv = [None] * n
                            for t, p in enumerate(R):
                                inv[p] = CT[t]                        # substituted plaintext at position p
                        else:
                            inv = [CT[R[t]] for t in range(n)]
                        p2c, c2p, ok = {}, {}, True
                        for i, pl in CRIB.items():
                            ci = inv[i]
                            if p2c.get(pl, ci) != ci or c2p.get(ci, pl) != pl:
                                ok = False
                                break
                            p2c[pl] = ci
                            c2p[ci] = pl
                        if ok:
                            hits.append((w1, o1, w2, o2, direction))
    return hits


if __name__ == "__main__":
    maxw = int(sys.argv[1]) if len(sys.argv) > 1 else 22
    workers = int(sys.argv[2]) if len(sys.argv) > 2 else 14
    # planted control: direction A, w=9, random order, random alphabet
    import random
    rnd = random.Random(3)
    A = list(AZ); rnd.shuffle(A)
    pt = "THEDEADDROPLIESJUSTTOEASTNORTHEASTOFTHESQUAREANDSOUTHOFTHEGREATBERLINCLOCKWHEREALLTHECROWDSGATHER"
    sub = "".join(A[AZ.index(ch)] for ch in pt)
    w = 9; order = tuple(rnd.sample(range(w), w)); rows = (n + w - 1) // w
    ct = "".join(sub[r * w + c] for c in order for r in range(rows) if r * w + c < n)
    h = search(w, "A", ct)
    print(f"planted control (A, w=9, order {order}): found orders {[o for o, _ in h]}", flush=True)
    print("K3-style double rotation x any monoalphabetic:", k3_style() or "0 hits", flush=True)
    jobs = [(w, d) for w in range(2, maxw + 1) for d in ("A", "B")]
    jobs.sort(key=lambda j: -j[0])
    t0 = time.time()
    total_hits = []
    with Pool(workers) as pool:
        for w, d, hits, dt in pool.imap_unordered(work, jobs):
            total_hits += [(w, d, o, p) for o, p in hits]
            print(f"  width {w:2d} dir {d}: {len(hits)} consistent orders ({dt:.0f}s)", flush=True)
    print(f"done in {time.time() - t0:.0f}s; total consistent (width, direction, order): {len(total_hits)}")
    for w, d, o, p in total_hits[:30]:
        print(f"  HIT w={w} {d} order={o}\n     {decrypt(w, o, d, p)}")
