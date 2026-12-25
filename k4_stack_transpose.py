# -*- coding: utf-8 -*-
"""'Sanborn reused his own methods': K1/K2-style periodic key on the 12 standard tableaux (AZ / KRYPTOS alphabets,
Vigenère / Beaufort / variant) + a transposition layer, exact against the 24 clue letters.
 (1) K3-style double rotation: two identity-or-reversed columnar layers, widths 2..48 each, both directions,
     periodic key length 1..16 (>= 8 equality checks required for a decisive answer).
 (2) Single columnar transposition, ANY column order, widths 2..maxw (backtracking with the key-consistency
     constraints), key length 1..maxL, both directions.
Direction A: plaintext -> periodic substitution (by plaintext position) -> transposition = K4.
Direction B: K4 -> transposition -> periodic substitution (by position in the transposed text) = plaintext.
usage: python k4_stack_transpose.py [maxw] [maxL] [workers]"""
import string
import sys
import time
from multiprocessing import Pool

from kryptos_text import K4

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
CRIB = {s + i: ch for s, w in CRIBS for i, ch in enumerate(w)}
n = 97
KEYF = {"Vig": lambda c, p: (c - p) % 26, "Beau": lambda c, p: (c + p) % 26, "VBeau": lambda c, p: (p - c) % 26}
LAYOUTS = {"AZ": (AZ, AZ), "KA": (KA, KA), "KA>AZ": (KA, AZ), "AZ>KA": (AZ, KA)}
VARIANTS = [(f"{ln}-{m}", PA, CA, g) for ln, (PA, CA) in LAYOUTS.items() for m, g in KEYF.items()]
PAIRS_SHIFT = {}            # (variant, plain, cipher) -> key value, precomputed
for vn, PA, CA, g in VARIANTS:
    for p in AZ:
        for c in AZ:
            PAIRS_SHIFT[(vn, p, c)] = g(CA.index(c), PA.index(p))


def layer_map(w, o):
    rows = (n + w - 1) // w
    cols = range(w) if o == "id" else range(w - 1, -1, -1)
    return [r * w + c for c in cols for r in range(rows) if r * w + c < n]       # out[t] = in[R[t]]


def periodic_consistent(pairs, L, vn):
    """pairs: list of (position in substitution layer, plain, cipher).  True if one key of length L fits."""
    key = {}
    checks = 0
    for pos, p, c in pairs:
        k = PAIRS_SHIFT[(vn, p, c)]
        s = pos % L
        if s in key:
            if key[s] != k:
                return False, checks
            checks += 1
        else:
            key[s] = k
    return True, checks


def double_rotation(maxL=16):
    hits = []
    tested = 0
    for w1 in range(2, 49):
        for w2 in range(2, 49):
            for o1 in ("id", "rev"):
                for o2 in ("id", "rev"):
                    R1, R2 = layer_map(w1, o1), layer_map(w2, o2)
                    R = [R1[R2[t]] for t in range(n)]
                    for direction in ("A", "B"):
                        if direction == "A":
                            # K4[t] = sub(P[R[t]]) with substitution by plaintext position R[t]
                            inv = {}
                            for t, p in enumerate(R):
                                inv[p] = t
                            pairs = [(i, CRIB[i], K4[inv[i]]) for i in CRIB]
                        else:
                            # P[t] = sub^-1(K4[R[t]]) with substitution by position t
                            pairs = [(i, CRIB[i], K4[R[i]]) for i in CRIB]
                        for vn, _, _, _ in VARIANTS:
                            for L in range(1, maxL + 1):
                                tested += 1
                                ok, checks = periodic_consistent(pairs, L, vn)
                                if ok and checks >= 8:
                                    hits.append((w1, o1, w2, o2, direction, vn, L, checks))
    return tested, hits


def search_columnar(w, direction, maxL):
    """backtracking over column orders, keeping for every (variant, L) whether it is still consistent."""
    rows = (n + w - 1) // w
    lens = [sum(1 for r in range(rows) if r * w + c < n) for c in range(w)]
    colcribA = [[(r, r * w + c) for r in range(rows) if r * w + c < n and (r * w + c) in CRIB] for c in range(w)]
    hits = []
    order, used = [], [False] * w
    # state: for each (vi, L): dict slot -> key value; None if dead
    nv = len(VARIANTS)
    state = [[{} for L in range(maxL + 1)] for vi in range(nv)]
    alive = [[True] * (maxL + 1) for vi in range(nv)]

    def rec(start):
        if start >= n:
            for vi in range(nv):
                for L in range(1, maxL + 1):
                    if alive[vi][L]:
                        checks = 24 - len(state[vi][L])
                        if checks >= 8:
                            hits.append((tuple(order), VARIANTS[vi][0], L, checks, dict(state[vi][L])))
            return
        for c in range(w):
            if used[c]:
                continue
            if direction == "A":
                pairs = [(p, CRIB[p], K4[start + r]) for r, p in colcribA[c]]
            else:
                pairs = [(start + r, CRIB[start + r], K4[r * w + c]) for r in range(lens[c]) if (start + r) in CRIB]
            saved = []
            any_alive = False
            for vi in range(nv):
                vn = VARIANTS[vi][0]
                for L in range(1, maxL + 1):
                    if not alive[vi][L]:
                        continue
                    st = state[vi][L]
                    added = []
                    ok = True
                    for pos, p, cch in pairs:
                        k = PAIRS_SHIFT[(vn, p, cch)]
                        s = pos % L
                        if s in st:
                            if st[s] != k:
                                ok = False
                                break
                        else:
                            st[s] = k
                            added.append(s)
                    saved.append((vi, L, added, ok))
                    if not ok:
                        alive[vi][L] = False
                    else:
                        any_alive = True
            if any_alive:
                used[c] = True
                order.append(c)
                rec(start + lens[c])
                order.pop()
                used[c] = False
            for vi, L, added, ok in saved:
                for s in added:
                    del state[vi][L][s]
                alive[vi][L] = True

    rec(0)
    return hits


def work(job):
    w, direction, maxL = job
    t0 = time.time()
    h = search_columnar(w, direction, maxL)
    return w, direction, h, time.time() - t0


if __name__ == "__main__":
    maxw = int(sys.argv[1]) if len(sys.argv) > 1 else 16
    minw = int(sys.argv[4]) if len(sys.argv) > 4 else 2
    maxL = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    workers = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    # planted control for (2): direction A, w=7, Vigenère KA key length 5
    import random
    rnd = random.Random(5)
    pt = "THEDEADDROPLIESJUSTTOEASTNORTHEASTOFTHESQUAREANDSOUTHOFTHEGREATBERLINCLOCKWHEREALLTHECROWDSGATHER"
    key = [rnd.randrange(26) for _ in range(5)]
    sub = "".join(KA[(KA.index(ch) + key[i % 5]) % 26] for i, ch in enumerate(pt))
    w = 7; order = tuple(rnd.sample(range(w), w)); rows = (n + w - 1) // w
    ct = "".join(sub[r * w + c] for c in order for r in range(rows) if r * w + c < n)
    saved_K4 = K4
    globals()["K4"] = ct
    h = search_columnar(7, "A", 8)
    globals()["K4"] = saved_K4
    print(f"planted control (A, w=7, KA-Vig key 5, order {order}): {[(o, v, L) for o, v, L, ch, k in h if o == order]}", flush=True)
    t0 = time.time()
    tested, hits = double_rotation(16)
    print(f"(1) K3-style double rotation x 12 tableaux x key length 1-16: {tested:,} tests, decisive hits {len(hits)} ({time.time() - t0:.0f}s)")
    for hh in hits[:20]:
        print("   HIT", hh)
    jobs = sorted([(w, d, maxL) for w in range(minw, maxw + 1) for d in ("A", "B")], key=lambda j: -j[0])
    t0 = time.time()
    allh = []
    with Pool(workers) as pool:
        for w, d, h, dt in pool.imap_unordered(work, jobs):
            allh += [(w, d) + x[:4] for x in h]
            print(f"  (2) width {w:2d} dir {d}: {len(h)} consistent (order, tableau, L) ({dt:.0f}s)", flush=True)
    print(f"done in {time.time() - t0:.0f}s; total decisive hits {len(allh)}")
    for x in allh[:30]:
        print("   HIT", x)
