# -*- coding: utf-8 -*-
"""Kryptos K4 - breadth sweep: many different, quick hypotheses about where the key comes from.
Every test checks the 24 known letters; a real hit would match all 24."""
import itertools
import math
import string
from decimal import Decimal, getcontext

from kryptos_text import LEFT, TABLEAU, K4

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
CRIB = {s + i: ch for s, w in CRIBS for i, ch in enumerate(w)}
POS = sorted(CRIB)
KEY = {"Vig": lambda c, p: (c - p) % 26, "Beau": lambda c, p: (c + p) % 26, "VBeau": lambda c, p: (p - c) % 26}
LAYOUTS = {"AZ": (AZ, AZ), "KA": (KA, KA), "KA>AZ": (KA, AZ), "AZ>KA": (AZ, KA)}
VARIANTS = []                     # (name, {pos: shift}, naming alphabets)
for ln, (PA, CA) in LAYOUTS.items():
    for m, g in KEY.items():
        VARIANTS.append((f"{ln}-{m}", {i: g(CA.index(K4[i]), PA.index(CRIB[i])) for i in POS}, {AZ, PA, CA}))


def hdr(t):
    print("\n" + "-" * 78 + "\n" + t, flush=True)


def p_ge(k, n=24, q=1 / 26):
    return sum(math.comb(n, j) * q ** j * (1 - q) ** (n - j) for j in range(k, n + 1))


def report_running(name, results):
    results.sort(reverse=True)
    best = results[0][0]
    print(f"{name}: {len(results):,} trials, best {best}/24, expected by chance with >= {best}: "
          f"{len(results) * p_ge(best):.2f}  {'<-- LOOK' if best >= 10 else ''}")


def consistency(keyfun, min_checks):
    """keyfun(i) -> feature value or None; shift must be a function of the feature."""
    hits = []
    for vn, ks, _ in VARIANTS:
        seen, checks, ok = {}, 0, True
        for i in POS:
            f = keyfun(i)
            if f is None:
                continue
            if f in seen:
                checks += 1
                if seen[f] != ks[i]:
                    ok = False
                    break
            else:
                seen[f] = ks[i]
        if ok and checks >= min_checks:
            hits.append((vn, checks))
    return hits


# K4 position -> (line, col) on the sculpture
line_of, col_of = {}, {}
k4_line0 = 24
start_col = LEFT[24].index("?OBKR") + 1
idx = 0
for ln in range(24, 28):
    for col in range(start_col if ln == 24 else 0, len(LEFT[ln])):
        line_of[idx], col_of[idx] = ln, col
        idx += 1
assert idx == 97

print("0. Self-encryption at 33 (S) and 74 (K): every cipher with no fixed points is impossible")
print("   (Enigma, Typex and other reflector machines, any 'no letter to itself' system).")

hdr("1. Overlay: key letter = tableau letter at the same line/column (many alignments)")
res = []
TAB_VARIANTS = {"as carved": TABLEAU, "header/footer shifted": [(" " + r if r.startswith("ABCD") else r) for r in TABLEAU],
                "rows reversed (seen from behind)": [r[::-1] for r in TABLEAU]}
for tn, T in TAB_VARIANTS.items():
    for pair in (0, -14, 14):
        for s in range(-3, 4):
            for just in ("left", "right"):
                keys = {}
                for i in POS:
                    ln, col = line_of[i], col_of[i]
                    tl = T[(ln + pair) % 28]
                    c = col + s if just == "left" else len(tl) - (len(LEFT[ln]) - col) + s
                    if 0 <= c < len(tl) and tl[c].isalpha():
                        keys[i] = tl[c]
                for vn, ks, names in VARIANTS:
                    for N in names:
                        res.append((sum(1 for i, k in keys.items() if N.index(k) == ks[i]), tn, pair, s, just, vn))
report_running("tableau overlay", res)

hdr("2. Overlay: key letter = cipher letter above/below on the sculpture (other lines)")
res = []
for dl in (-1, -2, -3, -14, 1, 2, 3, 14):
    for s in range(-3, 4):
        keys = {}
        for i in POS:
            ln, col = line_of[i] + dl, col_of[i] + s
            if 0 <= ln < 28 and 0 <= col < len(LEFT[ln]) and LEFT[ln][col].isalpha():
                keys[i] = LEFT[ln][col]
        for vn, ks, names in VARIANTS:
            for N in names:
                res.append((sum(1 for i, k in keys.items() if N.index(k) == ks[i]), dl, s, vn))
report_running("cipher-panel overlay", res)

hdr("3. Generalised autokey: key = ANY function of a neighbouring letter")
for fname, fn in [("prev cipher letter", lambda i: K4[i - 1]), ("cipher letter -2", lambda i: K4[i - 2]),
                  ("cipher letter -3", lambda i: K4[i - 3]), ("next cipher letter", lambda i: K4[i + 1] if i + 1 < 97 else None),
                  ("prev plain letter", lambda i: CRIB.get(i - 1)), ("plain letter -2", lambda i: CRIB.get(i - 2)),
                  ("cipher letter itself", lambda i: K4[i]), ("plain letter itself", lambda i: CRIB[i]),
                  ("prev cipher letter + parity", lambda i: (K4[i - 1], i % 2))]:
    h = consistency(fn, 4)
    print(f"  key = f({fname}): {h or 'excluded for all 12 tableau variants'}")

hdr("4. Interrupted key: keyword restarts after every occurrence of a separator letter")
hits = []
for sep in AZ:
    for counted in (False, True):
        j, jpos = 0, {}
        for i, ch in enumerate(K4):
            if ch == sep:
                j = 0 if not counted else 0
                if counted:
                    jpos[i] = j
                    j += 1
                continue
            jpos[i] = j
            j += 1
        if any(K4[i] == sep for i in POS):
            continue
        for p in range(1, 27):
            h = consistency(lambda i: jpos[i] % p, 6)
            hits += [(sep, counted, p, vn, c) for vn, c in h]
print("  consistent:", hits or "NONE")

hdr("5. 27-symbol tableaux (alphabet + '?'), periodic key, periods 1..60")
hits = []
for bn, base in (("AZ", AZ), ("KA", KA)):
    for t in range(27):
        A = base[:t] + "?" + base[t:]
        for m, g in (("Vig", lambda c, p: (c - p) % 27), ("Beau", lambda c, p: (c + p) % 27)):
            ks = {i: g(A.index(K4[i]), A.index(CRIB[i])) for i in POS}
            for p in range(1, 61):
                checks = 24 - len({i % p for i in POS})
                if checks < 6:
                    continue
                seen, ok = {}, True
                for i in POS:
                    if seen.setdefault(i % p, ks[i]) != ks[i]:
                        ok = False
                        break
                if ok:
                    hits.append((bn, t, m, p, checks))
print("  consistent:", hits or "NONE")

hdr("6. Running Gronsfeld key = digits of pi, e, phi, sqrt2, sqrt3, ln2 (every offset)")
getcontext().prec = 3100
N = 3000


def arctan_inv(x, digits):
    scale = 10 ** (digits + 10)
    total, term, k, sign = 0, scale // x, 1, 1
    while term:
        total += sign * term // k
        term //= x * x
        k += 2
        sign = -sign
    return total


pi = str(16 * arctan_inv(5, N) - 4 * arctan_inv(239, N))[:N]
e = str(sum(10 ** (N + 10) // math.factorial(k) for k in range(0, 1200)))[:N]
phi = str((10 ** N + math.isqrt(5 * 10 ** (2 * N))) // 2)[:N]
sqrt2 = str(math.isqrt(2 * 10 ** (2 * N)))[:N]
sqrt3 = str(math.isqrt(3 * 10 ** (2 * N)))[:N]
ln2 = str(Decimal(2).ln())[2:N + 2]
assert pi.startswith("31415926535") and e.startswith("27182818") and phi.startswith("1618033")
res = []
for dn, D in (("pi", pi), ("e", e), ("phi", phi), ("sqrt2", sqrt2), ("sqrt3", sqrt3), ("ln2", ln2)):
    d = [int(x) for x in D]
    for o in range(len(d) - 100):
        for vn, ks, _ in VARIANTS:
            res.append((sum(1 for i in POS if d[o + i] == ks[i]), dn, o, vn))
report_running("digit running keys", res)

hdr("7. Clock arithmetic keys: k_i = (a*i + b) mod M, M in {10,12,24,60}")
hits = []
for M in (10, 12, 24, 60):
    for base in (0, 1):
        for a in range(M):
            for b in range(M):
                for vn, ks, _ in VARIANTS:
                    if all((a * (i + base) + b) % M == ks[i] for i in POS):
                        hits.append((M, base, a, b, vn))
print("  consistent:", hits or "NONE")

hdr("8. Progressive key with any start offset: k_i = K[(i+o)%p] + d*floor((i+o)/p), p <= 60")
hits = []
for p in range(2, 61):
    for o in range(p):
        for d in range(1, 26):
            for vn, ks, _ in VARIANTS:
                seen, checks, ok = {}, 0, True
                for i in POS:
                    r, blk = (i + o) % p, (i + o) // p
                    v = (ks[i] - d * blk) % 26
                    if r in seen:
                        checks += 1
                        if seen[r] != v:
                            ok = False
                            break
                    else:
                        seen[r] = v
                if ok and checks >= 6:
                    hits.append((p, o, d, vn, checks))
print("  consistent:", hits or "NONE")

hdr("9. Self-referential running keys: K4 itself reversed / K4 read from the end of each line")
res = []
srcs = {"K4 reversed": K4[::-1], "K4 lines reversed": "".join(LEFT[l][::-1] for l in range(24, 28))}
for sn, S in srcs.items():
    S = S.replace("?", "")
    for o in range(len(S)):
        for vn, ks, names in VARIANTS:
            for Nm in names:
                res.append((sum(1 for i in POS if Nm.index(S[(o + i) % len(S)]) == ks[i]), sn, o, vn))
report_running("self-referential keys", res)

# ---------------------------------------------------------------- sweep 2


def first(n, gen):
    out = []
    for x in gen():
        out.append(x)
        if len(out) == n:
            return out


def primes():
    n = 2
    while True:
        if all(n % d for d in range(2, int(n ** 0.5) + 1)):
            yield n
        n += 1


def fib(a=0, b=1):
    def g():
        x, y = a, b
        while True:
            yield x
            x, y = y, x + y
    return g


SEQS = {
    "primes": first(200, primes), "fibonacci": first(200, fib()), "lucas": first(200, fib(2, 1)),
    "triangular": [n * (n + 1) // 2 for n in range(200)], "squares": [n * n for n in range(200)],
    "cubes": [n ** 3 for n in range(200)], "pentagonal": [n * (3 * n - 1) // 2 for n in range(200)],
    "powers of 2": [2 ** n for n in range(200)], "powers of 3": [3 ** n for n in range(200)],
    "catalan": [1] + [0] * 199,
}
for n in range(1, 200):
    SEQS["catalan"][n] = SEQS["catalan"][n - 1] * 2 * (2 * n - 1) // (n + 1)

hdr("10. Keys from integer sequences: k_i = (a*s[i+o] + b) mod 26")
hits, tried = [], 0
for sn, s in SEQS.items():
    s26 = [x % 26 for x in s]
    for o in range(0, 60):
        for vn, ks, _ in VARIANTS:
            for a in range(1, 26):
                # b is forced by the first crib letter; then check the rest
                b = (ks[POS[0]] - a * s26[POS[0] + o]) % 26
                tried += 1
                if all((a * s26[i + o] + b) % 26 == ks[i] for i in POS):
                    hits.append((sn, o, a, b, vn))
print(f"  {tried:,} (sequence, offset, a, variant) combos; consistent: {hits or 'NONE'}")

hdr("11. Key restarts on every sculpture line: k_i = K[col % p] (same keyword on each line)")
hits = []
for p in range(1, 32):
    for vn, ks, _ in VARIANTS:
        seen, checks, ok = {}, 0, True
        for i in POS:
            r = col_of[i] % p
            if r in seen:
                checks += 1
                if seen[r] != ks[i]:
                    ok = False
                    break
            else:
                seen[r] = ks[i]
        if ok and checks >= 6:
            hits.append((p, vn, checks))
print("  consistent:", hits or "NONE")

hdr("12. A different periodic key on every line (only within-line constraints)")
hits = []
for p in range(1, 13):
    for vn, ks, _ in VARIANTS:
        seen, checks, ok = {}, 0, True
        for i in POS:
            r = (line_of[i], col_of[i] % p)
            if r in seen:
                checks += 1
                if seen[r] != ks[i]:
                    ok = False
                    break
            else:
                seen[r] = ks[i]
        if ok and checks >= 3:
            hits.append((p, vn, checks))
print("  consistent:", hits or "NONE")
