from trifid import *
def equations_rev(ct, pt, p):
    # plaintext produced by applying the trifid ENCRYPT procedure to the ciphertext (i.e. roles swapped)
    n = len(ct); eqs = []
    for g0 in range(0, n, p):
        L = min(p, n - g0)
        for j in range(L):
            if pt[g0 + j] is None: continue
            for t in range(3):
                m = 3 * j + t; r, x = m // L, m % L
                eqs.append(((ct[g0 + x], r), (pt[g0 + j], t)))
    return eqs
found = []
tested = 0
for with_q in (True, False):
    for vi in range(3 if with_q else 1):
        label, ct, pt = blocks(with_q)[vi]
        for p in range(2, len(ct) + 1):
            for mode, fn in (("enc", equations), ("rev", equations_rev)):
                eqs = fn(ct, pt, p); tested += 1
                ok, cube = feasible(eqs, tlimit=20.0)
                if ok is None: found.append((label, p, mode, "TIMEOUT"))
                elif ok: found.append((label, p, mode, len(eqs)))
        # also '?' appended at the END of the block instead of the front
    if with_q:
        for vi in range(1):
            ct = list(K4) + ["?"]; pt = [None] * 98
            for i, ch in KNOWN.items(): pt[i] = ch
            for p in range(2, 99):
                for mode, fn in (("enc", equations), ("rev", equations_rev)):
                    ok, _ = feasible(fn(ct, pt, p), tlimit=20.0); tested += 1
                    if ok or ok is None: found.append(("? at end", p, mode, ok))
print("configurations tested:", tested)
print("feasible (alignment, period, direction):", found)
