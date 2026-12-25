"""Baseline: implied key/shift at the 24 known positions under every simple tableau convention,
periodicity tests, two-overlaid-keys test."""
import itertools
from kdata import *

POS = sorted(KNOWN)
ALPHAS = {"STD": STD, "KA": KA}


def shifts(pa, ca, variant):
    """return dict pos-> shift value (0..25) for given plaintext alphabet, cipher alphabet, variant"""
    out = {}
    for i in POS:
        p = pa.index(KNOWN[i])
        c = ca.index(K4[i])
        if variant == "vig":      # c = p + k
            k = (c - p) % 26
        elif variant == "beau":   # c = k - p
            k = (c + p) % 26
        else:                     # variant beaufort: c = p - k
            k = (p - c) % 26
        out[i] = k
    return out


def fmt(sh, alpha):
    a = "".join(alpha[sh[i]] for i in range(21, 34))
    b = "".join(alpha[sh[i]] for i in range(63, 74))
    return a + " | " + b


MODELS = {}
for (pn, pa), (cn, ca) in itertools.product(ALPHAS.items(), ALPHAS.items()):
    for v in ("vig", "beau", "var"):
        MODELS[f"{v}:P={pn},C={cn}"] = shifts(pa, ca, v)

if __name__ == "__main__":
    print("== implied key streams (positions 22-34 | 64-74) ==")
    for name, sh in MODELS.items():
        nums = " ".join(f"{sh[i]:2d}" for i in POS)
        print(f"{name:22s} asSTD {fmt(sh, STD)}   asKA {fmt(sh, KA)}")
        print(f"{'':22s} {nums}")

    print("\n== single periodic key: which periods are consistent? ==")
    for name, sh in MODELS.items():
        ok = []
        for p in range(1, 49):
            cls = {}
            good = True
            for i in POS:
                r = i % p
                if r in cls and cls[r] != sh[i]:
                    good = False
                    break
                cls[r] = sh[i]
            if good:
                ok.append(p)
        print(f"{name:22s} consistent periods<=48: {ok}")

    # tableau-agnostic: any fixed set of alphabets indexed by period class (general polyalphabetic)
    print("\n== general polyalphabetic (independent alphabets per residue): consistent periods ==")
    ok = []
    for p in range(1, 49):
        good = True
        fwd = {}
        bwd = {}
        for i in POS:
            r = i % p
            a, b = KNOWN[i], K4[i]
            if fwd.setdefault((r, a), b) != b or bwd.setdefault((r, b), a) != a:
                good = False
                break
        if good:
            ok.append(p)
    print("independent alphabets:", ok)

    # Quagmire-type with ONE unknown mixed alphabet slid by key (cipher alphabets are shifts of one
    # unknown sequence, plaintext alphabet std or KA): necessary condition check via difference consistency
    print("\n== two overlaid periodic keys k_i = a[i%p] + b[i%q] (linear over Z26) ==")
    import numpy as np

    def solvable(sh, p, q):
        # gaussian elimination over Z26 is awkward (not a field): do it mod 2 and mod 13 separately
        for m in (2, 13):
            rows = []
            for i in POS:
                v = [0] * (p + q + 1)
                v[i % p] = 1
                v[p + i % q] = 1
                v[-1] = sh[i] % m
                rows.append(v)
            M = np.array(rows, dtype=np.int64) % m
            r = 0
            ncol = p + q
            for c in range(ncol):
                piv = None
                for rr in range(r, len(M)):
                    if M[rr, c] % m:
                        piv = rr
                        break
                if piv is None:
                    continue
                M[[r, piv]] = M[[piv, r]]
                inv = pow(int(M[r, c]), -1, m)
                M[r] = (M[r] * inv) % m
                for rr in range(len(M)):
                    if rr != r and M[rr, c]:
                        M[rr] = (M[rr] - M[rr, c] * M[r]) % m
                r += 1
            for rr in range(r, len(M)):
                if M[rr, -1] % m:
                    return False
        return True

    for name, sh in MODELS.items():
        hits = []
        for p in range(2, 27):
            for q in range(p, 27):
                # only informative if unknowns < equations
                if p + q - 1 >= 22:
                    continue
                if solvable(sh, p, q):
                    hits.append((p, q))
        print(f"{name:22s} consistent (p,q) with p+q<=22: {hits}")
