# -*- coding: utf-8 -*-
"""How a hand cipherer might lay a key under the text (all exact, 12 standard tableaux):
 (a) keyword repeated but written in a different ORDER than the text: grid of width w filled by columns
     (normal / reversed column order), or K3-style grid rotations; slot = j(i) mod L
 (b) block key: each key letter serves m consecutive letters (any alignment), keyword period L
 (c) polynomial key k_i = a + b i + c i^2 + d i^3 (mod 26)
 (b') block key with ONE arbitrary alphabet (Quagmire I/II style)."""
import itertools
import string

from kryptos_text import K4
from k4_q12_arbitrary import consistent, edges_for
from k4_surface import solvable_mod_prime

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
CRIB = {21 + i: ch for i, ch in enumerate("EASTNORTHEAST")}
CRIB.update({63 + i: ch for i, ch in enumerate("BERLINCLOCK")})
POS = sorted(CRIB)
TABLES = {"AZ": (AZ, AZ), "KA": (KA, KA), "KA>AZ": (KA, AZ), "AZ>KA": (AZ, KA)}
FORMS = {"Vig": lambda c, p: (c - p) % 26, "Beau": lambda c, p: (c + p) % 26, "VBeau": lambda c, p: (p - c) % 26}
KEYS = {(tn, fn): {i: g(CA.index(K4[i]), PA.index(CRIB[i])) for i in POS}
        for (tn, (PA, CA)), (fn, g) in itertools.product(TABLES.items(), FORMS.items())}
N = 97


def colmajor(w, reverse=False):
    H, extra = divmod(N, w)
    heights = [H + (1 if c < extra else 0) for c in range(w)]
    order = list(range(w))[::-1] if reverse else list(range(w))
    start, acc = {}, 0
    for c in order:
        start[c] = acc; acc += heights[c]
    return [start[i % w] + i // w for i in range(N)]


def rot(w, cw):
    rows = -(-N // w)
    cols = range(w) if cw else range(w - 1, -1, -1)
    seq = [r * w + c for c in cols for r in (range(rows - 1, -1, -1) if cw else range(rows)) if r * w + c < N]
    pos = [0] * N
    for k, src in enumerate(seq):
        pos[src] = k
    return pos


layouts = {}
for w in range(2, 49):
    for rev in (False, True):
        j = colmajor(w, rev)
        layouts[f"colmajor w{w}{' rev' if rev else ''}"] = j
        inv = [0] * N
        for i, v in enumerate(j):
            inv[v] = i
        layouts[f"colmajor^-1 w{w}{' rev' if rev else ''}"] = inv
    for cw in (True, False):
        j = rot(w, cw)
        layouts[f"rot w{w} {'cw' if cw else 'ccw'}"] = j
        inv = [0] * N
        for i, v in enumerate(j):
            inv[v] = i
        layouts[f"rot^-1 w{w} {'cw' if cw else 'ccw'}"] = inv


def test_slots(slot, keys):
    seen, ok = {}, True
    for i in POS:
        s = slot[i]
        if s in seen:
            ok &= seen[s] == keys[i]
        else:
            seen[s] = keys[i]
    return ok, len(POS) - len(seen)


expected, hits, n = 0.0, [], 0
for name, j in layouts.items():
    for L in range(1, 31):
        slot = {i: j[i] % L for i in POS}
        for v, keys in KEYS.items():
            ok, ch = test_slots(slot, keys)
            n += 1; expected += 26.0 ** -ch
            if ok and ch >= 3:
                hits.append((ch, name, L, v))
print(f"(a) keyword laid in another order: {n:,} settings; expected chance passes {expected:.2f}; "
      f"consistent with >=3 checks: {sorted(hits, reverse=True)[:8] if hits else 'NONE'}")

expected, hits, n = 0.0, [], 0
for m in range(2, 13):
    for o in range(m):
        for L in range(1, 31):
            slot = {i: ((i + o) // m) % L for i in POS}
            for v, keys in KEYS.items():
                ok, ch = test_slots(slot, keys)
                n += 1; expected += 26.0 ** -ch
                if ok and ch >= 3:
                    hits.append((ch, m, o, L, v))
print(f"(b) block key (m letters per key letter): {n:,} settings; expected chance passes {expected:.2f}; "
      f"consistent with >=3 checks: {sorted(hits, reverse=True)[:8] if hits else 'NONE'}")

hits = []
for deg in (1, 2, 3):
    for v, keys in KEYS.items():
        rows = [[pow(i, d, 26) for d in range(deg + 1)] for i in POS]
        rhs = [keys[i] for i in POS]
        if solvable_mod_prime(rows, rhs, 2) and solvable_mod_prime(rows, rhs, 13):
            hits.append((deg, v))
print(f"(c) polynomial keys deg 1-3: {'consistent: ' + str(hits) if hits else 'NONE consistent'}")

hits, n = [], 0
for m in range(2, 13):
    for o in range(m):
        for L in range(1, 31):
            for tn, T in (("AZ", AZ), ("KA", KA)):
                for side in ("Q1", "Q2"):
                    E, lt = edges_for(K4, side, T, lambda i: (("S", ((i + o) // m) % L), 0))
                    nodes = {u for u, _, _ in E} | {x for _, x, _ in E}
                    n += 1
                    if consistent(E, lt):
                        hits.append((m, o, L, tn, side, len(E) - len(nodes)))
info = [h for h in hits if h[-1] >= 1]
print(f"(b') block key + one arbitrary alphabet: {n:,} settings, consistent {len(hits)} "
      f"(with cycle surplus >=1: {sorted(info, key=lambda h: -h[-1])[:8] if info else 'none'})")
