# -*- coding: utf-8 -*-
"""EXACT test: running key taken from a GIVEN text (any offset, forward or backward) + a HAND-MADE (arbitrary)
alphabet in a Quagmire-style table.  Positions x_L of letters in the hidden alphabet are unknowns; the 24 crib letters
give linear equations mod 26:
   Vig:  C(c) = P(p) + K(k)     Beau: C(c) = K(k) - P(p)     VBeau: C(c) = P(p) - K(k)
where each of P, C, K is either the hidden alphabet (unknown x) or a fixed one (AZ / KRYPTOS index).
Solved mod 2 and mod 13 (Gaussian elimination) and recombined; a hit needs a solution that gives DIFFERENT
positions to different letters (a real alphabet).  With 24 equations a wrong offset almost never passes.
usage: python k4_rk_hidden_exact.py selftest | <text file> [layouts]"""
import itertools
import string
import sys
import time

from kryptos_text import K4

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
FIX = {"AZ": {ch: i for i, ch in enumerate(AZ)}, "KA": {ch: i for i, ch in enumerate(KA)}}
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
CRIB = {s + i: ch for s, w in CRIBS for i, ch in enumerate(w)}
POS = sorted(CRIB)
LAYOUTS = [("A", "A", "A"), ("AZ", "A", "AZ"), ("A", "AZ", "AZ"), ("AZ", "A", "A"), ("A", "A", "AZ"),
           ("A", "AZ", "A"), ("KA", "A", "KA"), ("A", "KA", "KA"), ("KA", "A", "A"), ("A", "A", "KA"), ("A", "KA", "A")]
SIGNS = {"Vig": (1, -1, -1), "Beau": (1, 1, -1), "VBeau": (1, -1, 1)}      # coefficients of C, P, K in C+..=0


def elim(rows, nv, q):
    """rows: list of (coef list len nv, rhs) mod prime q.  returns None if inconsistent else (particular, basis)"""
    M = [[c % q for c in r[0]] + [r[1] % q] for r in rows]
    piv_cols = []
    r = 0
    for col in range(nv):
        pr = next((i for i in range(r, len(M)) if M[i][col]), None)
        if pr is None:
            continue
        M[r], M[pr] = M[pr], M[r]
        inv = pow(M[r][col], q - 2, q)
        M[r] = [(v * inv) % q for v in M[r]]
        for i in range(len(M)):
            if i != r and M[i][col]:
                f = M[i][col]
                M[i] = [(a - f * b) % q for a, b in zip(M[i], M[r])]
        piv_cols.append(col)
        r += 1
        if r == len(M):
            break
    for i in range(r, len(M)):
        if M[i][nv] % q:
            return None
    free = [c for c in range(nv) if c not in piv_cols]
    part = [0] * nv
    for i, col in enumerate(piv_cols):
        part[col] = M[i][nv]
    basis = []
    for f in free:
        v = [0] * nv
        v[f] = 1
        for i, col in enumerate(piv_cols):
            v[col] = (-M[i][f]) % q
        basis.append(v)
    return part, basis


def injective_np(p2, b2, p13, b13, max13=6 * 10 ** 7):
    """vectorised search of the CRT solution set for an injective vector (used when the kernel is large)"""
    import numpy as np
    n13 = 13 ** len(b13)
    if n13 > max13:
        return "undetermined"
    P13 = np.array(p13, dtype=np.int64)
    B13 = np.array(b13, dtype=np.int64).reshape(len(b13), -1)
    nv = len(p13)
    chunk = 2 ** 20
    B2 = np.array(b2, dtype=np.int64).reshape(len(b2), -1)
    combos2 = np.array(list(itertools.product(range(2), repeat=len(b2))), dtype=np.int64).reshape(-1, len(b2))
    V2 = (np.array(p2, dtype=np.int64)[None] + combos2 @ B2) % 2                      # (2^d2, nv)
    for s in range(0, n13, chunk):
        idx = np.arange(s, min(n13, s + chunk), dtype=np.int64)
        coefs = np.stack([(idx // 13 ** t) % 13 for t in range(len(b13))], axis=1) if len(b13) else np.zeros((len(idx), 0), np.int64)
        V = (P13[None] + coefs @ B13) % 13                                           # (m, nv)
        # each mod-13 value may be shared by at most 2 letters
        counts = np.zeros((len(V), 13), dtype=np.int64)
        np.add.at(counts, (np.repeat(np.arange(len(V)), nv), V.reshape(-1)), 1)
        good = np.nonzero(counts.max(axis=1) <= 2)[0]
        for g in good:
            v13 = V[g]
            order = np.argsort(v13, kind="stable")
            sv = v13[order]
            dup = np.nonzero(sv[1:] == sv[:-1])[0]
            pa, pb = order[dup], order[dup + 1]
            ok = np.all(V2[:, pa] != V2[:, pb], axis=1) if len(dup) else np.ones(len(V2), bool)
            if ok.any():
                v2 = V2[int(np.nonzero(ok)[0][0])]
                return [int((13 * a + 14 * b) % 26) for a, b in zip(v2, v13)]
    return None


def injective_solution(rows, nv, limit=200000):
    s2 = elim(rows, nv, 2)
    if s2 is None:
        return None
    s13 = elim(rows, nv, 13)
    if s13 is None:
        return None
    (p2, b2), (p13, b13) = s2, s13
    if 2 ** len(b2) * 13 ** len(b13) > limit:
        return injective_np(p2, b2, p13, b13)
    sols13 = []
    for coefs in itertools.product(range(13), repeat=len(b13)):
        v = list(p13)
        for c, b in zip(coefs, b13):
            if c:
                v = [(x + c * y) % 13 for x, y in zip(v, b)]
        sols13.append(v)
    sols2 = []
    for coefs in itertools.product(range(2), repeat=len(b2)):
        v = list(p2)
        for c, b in zip(coefs, b2):
            if c:
                v = [(x + y) % 2 for x, y in zip(v, b)]
        sols2.append(v)
    for v13 in sols13:
        groups = {}
        ok = True
        for i, x in enumerate(v13):
            groups.setdefault(x, []).append(i)
            if len(groups[x]) > 2:
                ok = False
                break
        if not ok:
            continue
        pairs = [g for g in groups.values() if len(g) == 2]
        for v2 in sols2:
            if all(v2[a] != v2[b] for a, b in pairs):
                return [(a * 13 + b * 14) % 26 for a, b in zip(v2, v13)]   # CRT: x = 13*x2 + 14*x13 mod 26
    return None


def equations(keyletters, layout, form):
    """keyletters: dict pos -> key letter.  returns (rows, nv, letter list) for the unknown positions"""
    cP, cC, cK = SIGNS[form][1], SIGNS[form][0], SIGNS[form][2]
    letters = []
    rows = []
    for j in POS:
        coef = {}
        const = 0
        for role, ch, sgn in (("P", CRIB[j], cP), ("C", K4[j], cC), ("K", keyletters[j], cK)):
            al = layout["PCK".index(role)]
            if al == "A":
                coef[ch] = coef.get(ch, 0) + sgn
            else:
                const += sgn * FIX[al][ch]
        for ch in coef:
            if ch not in letters:
                letters.append(ch)
        rows.append((coef, -const))
    nv = len(letters)
    out = [([r[0].get(ch, 0) for ch in letters], r[1]) for r in rows]
    return out, nv, letters


def test_text(text, layouts=LAYOUTS, forms=("Vig", "Beau", "VBeau"), report=True):
    hits = []
    und = 0
    total = 0
    t0 = time.time()
    for direction, T in (("fwd", text), ("rev", text[::-1])):
        for o in range(0, len(T) - 96):
            kl = {j: T[o + j] for j in POS}
            for lay in layouts:
                for form in forms:
                    rows, nv, letters = equations(kl, lay, form)
                    total += 1
                    r = injective_solution(rows, nv)
                    if r == "undetermined":
                        und += 1
                    elif r is not None:
                        hits.append((direction, o, lay, form, "".join(sorted(letters, key=lambda L: r[letters.index(L)]))))
    if report:
        print(f"  {total:,} (offset, layout, form) tests in {time.time() - t0:.0f}s: hits {len(hits)}, undetermined {und}")
    return hits


def selftest():
    import random
    wiki = open("wiki_letters.txt", encoding="ascii").read()
    rnd = random.Random(5)
    ok = 0
    for trial in range(6):
        lay = rnd.choice(LAYOUTS)
        form = rnd.choice(list(SIGNS))
        A = list(AZ)
        rnd.shuffle(A)
        pos = {ch: i for i, ch in enumerate(A)}
        start = rnd.randrange(0, 200000)
        src = wiki[start:start + 3000]
        o = rnd.randrange(0, 2000)
        key = src[o:o + 97]
        pt = list(wiki[start + 5000:start + 5097])
        for j, ch in CRIB.items():
            pt[j] = ch
        def idx(al, ch):
            return pos[ch] if al == "A" else FIX[al][ch]
        ct = []
        for p, k in zip(pt, key):
            P, Kk = idx(lay[0], p), idx(lay[2], k)
            cval = (P + Kk) if form == "Vig" else ((Kk - P) if form == "Beau" else (P - Kk))
            cval %= 26
            ct.append(A[cval] if lay[1] == "A" else (AZ[cval] if lay[1] == "AZ" else KA[cval]))
        global K4
        saved = K4
        K4 = "".join(ct)
        hits = test_text(src, layouts=[lay], forms=(form,), report=False)
        K4 = saved
        found = any(h[1] == o and h[0] == "fwd" for h in hits)
        ok += found
        print(f"  planted {lay} {form} offset {o}: {'FOUND' if found else 'MISSED'}; total hits {len(hits)} "
              f"(false: {sum(1 for h in hits if not (h[1] == o and h[0] == 'fwd'))})")
    print(f"selftest: {ok}/6 recovered")


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] == "selftest":
        selftest()
    else:
        raw = open(sys.argv[1], encoding="utf-8", errors="ignore").read().upper()
        text = "".join(ch for ch in raw if "A" <= ch <= "Z")
        print(f"{sys.argv[1]}: {len(text):,} letters")
        hits = test_text(text)
        for h in hits[:30]:
            print("  HIT", h)
