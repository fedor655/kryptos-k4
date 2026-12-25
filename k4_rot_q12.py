# -*- coding: utf-8 -*-
"""K3-style transposition + K1/K2-style cipher with a HAND-MADE alphabet (Quagmire I/II: one arbitrary alphabet,
one standard AZ/KRYPTOS, periodic key 1..60 or progressive key), exact (k4_q12_arbitrary.run on the un-transposed
ciphertext).  Transpositions: single rotation (columnar, identity/reversed order, width 2..48), double rotation
(two such layers), and any-order columnar for widths 2..7; substitution before (A) or after (B) the transposition.
A hit needs >= MINCHECKS independent equality checks.
usage: python k4_rot_q12.py [workers]"""
import contextlib
import io
import itertools
import random
import string
import sys
import time
from multiprocessing import Pool

with contextlib.redirect_stdout(io.StringIO()):
    import k4_q12_arbitrary as Q

AZ = string.ascii_uppercase
KA = Q.KA
n = 97
MINCHECKS = 5


def rotation(w, rev):
    rows = (n + w - 1) // w
    cols = range(w - 1, -1, -1) if rev else range(w)
    return [r * w + c for c in cols for r in range(rows) if r * w + c < n]      # out[t] = in[R[t]]


def colmap(w, order):
    rows = (n + w - 1) // w
    return [r * w + c for c in order for r in range(rows) if r * w + c < n]


def aligned(ct, R, direction):
    """ciphertext letters re-aligned with plaintext positions: A: ct[t] = S(P[R[t]]) -> ct'[R[t]] = ct[t];
    B: P[t] = S^-1(ct[R[t]]) -> ct'[t] = ct[R[t]]"""
    if direction == "A":
        out = [None] * n
        for t, p in enumerate(R):
            out[p] = ct[t]
        return "".join(out)
    return "".join(ct[R[t]] for t in range(n))


def nchecks(ct, key):
    kind, tn, side, par = key
    T = AZ if tn == "AZ" else KA
    if kind == "periodic":
        E, lt = Q.edges_for(ct, side, T, lambda i, L=par: (("S", i % L), 0))
    else:
        E, lt = Q.edges_for(ct, side, T, lambda i, b=par: ("G", b * i))
    return Q.checks(E, lt)


def test_text(ct):
    res = Q.run(ct)
    return [(k, nchecks(ct, k)) for k, ok in res.items() if ok and nchecks(ct, k) >= MINCHECKS]


def work(job):
    name, R, direction = job
    return job[0], direction, test_text(aligned(Q.K4, R, direction))


def jobs():
    rots = [(f"rot{w}{'r' if rev else ''}", rotation(w, rev)) for w in range(2, 49) for rev in (False, True)]
    for name, R in rots:
        for d in ("A", "B"):
            yield (name, R, d)
    for (n1, R1), (n2, R2) in itertools.product(rots, rots):
        R = [R1[R2[t]] for t in range(n)]
        for d in ("A", "B"):
            yield (n1 + "+" + n2, R, d)
    for w in range(2, 8):
        for order in itertools.permutations(range(w)):
            R = colmap(w, order)
            for d in ("A", "B"):
                yield (f"col{w}{order}", R, d)


if __name__ == "__main__":
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 8
    # planted control: Q1 (plain alphabet arbitrary, cipher AZ), periodic key L=9, double rotation 13r + 6, direction A
    rnd = random.Random(4)
    A = list(AZ); rnd.shuffle(A)
    key = [rnd.randrange(26) for _ in range(9)]
    pt = "THEDEADDROPLIESJUSTTOEASTNORTHEASTOFTHESQUAREANDSOUTHOFTHEGREATBERLINCLOCKWHEREALLTHECROWDSGATHER"
    sub = "".join(AZ[(A.index(ch) + key[i % 9]) % 26] for i, ch in enumerate(pt))
    R1, R2 = rotation(13, True), rotation(6, False)
    R = [R1[R2[t]] for t in range(n)]
    ct = "".join(sub[R[t]] for t in range(n))
    saved = Q.K4
    Q.K4 = ct
    h = test_text(aligned(ct, R, "A"))
    Q.K4 = saved
    print("planted control (Q1 AZ, L=9, rot13r+rot6, A):", [(k, c) for k, c in h if k[0] == "periodic" and k[3] == 9][:3] or "MISSED", flush=True)
    t0 = time.time()
    hits, total = [], 0
    with Pool(workers) as pool:
        for k, (name, d, h) in enumerate(pool.imap_unordered(work, jobs(), chunksize=64)):
            total += 1
            if h:
                hits.append((name, d, h))
                print("  HIT", name, d, h[:4], flush=True)
            if k % 5000 == 0:
                print(f"  {k + 1} texts, hits {len(hits)} ({time.time() - t0:.0f}s)", flush=True)
    print(f"done: {total:,} transposed texts x 344 key models in {time.time() - t0:.0f}s; hits {len(hits)}")
    for h in hits[:30]:
        print("  HIT", h)
