# -*- coding: utf-8 -*-
"""Kryptos K4, round 2 - hypotheses not covered in round 1.

A. General periodic polyalphabetic substitution: ANY unrelated alphabet per key position
   (covers Porta, Quagmire with unknown alphabets, Gronsfeld, multi-layer tableaux...).
B. Two-stage tableau cipher: stage 1 in one alphabet (KA or AZ) with period p1, then
   stage 2 in the other alphabet with period p2 (exact constraint solving, p1,p2 <= 20).
C. 'Null letter' hypothesis: a letter (W first - it sits right before EASTNORTHEAST and
   right after BERLINCLOCK) is a separator/null that was not encrypted. Remove it and
   re-run every test, including transpositions.
"""
import itertools
import random
import string
import time

import numpy as np

K4 = ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSS"
      "EKZZWATJKLUDIAWINFBNYPVTTMZFPKWGDKZXTJCDIGKU"
      "HUAUEKCAR")
AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
ALPHAS = {"AZ": AZ, "KA": KA}
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
ENC = {"Vigenere": lambda p, k: (p + k) % 26,
       "Beaufort": lambda p, k: (k - p) % 26,
       "VarBeaufort": lambda p, k: (p - k) % 26}
KEY = {"Vigenere": lambda c, p: (c - p) % 26,
       "Beaufort": lambda c, p: (c + p) % 26,
       "VarBeaufort": lambda c, p: (p - c) % 26}

K1 = "BETWEENSUBTLESHADINGANDTHEABSENCEOFLIGHTLIESTHENUANCEOFIQLUSION"
K2 = ("ITWASTOTALLYINVISIBLEHOWSTHATPOSSIBLETHEYUSEDTHEEARTHSMAGNETICFIELDX"
      "THEINFORMATIONWASGATHEREDANDTRANSMITTEDUNDERGRUUNDTOANUNKNOWNLOCATIONX"
      "DOESLANGLEYKNOWABOUTTHISTHEYSHOULDITSBURIEDOUTTHERESOMEWHEREX"
      "WHOKNOWSTHEEXACTLOCATIONONLYWWTHISWASHISLASTMESSAGEX"
      "THIRTYEIGHTDEGREESFIFTYSEVENMINUTESSIXPOINTFIVESECONDSNORTH"
      "SEVENTYSEVENDEGREESEIGHTMINUTESFORTYFOURSECONDSWESTXLAYERTWO")
K3 = ("SLOWLYDESPARATLYSLOWLYTHEREMAINSOFPASSAGEDEBRISTHATENCUMBEREDTHELOWER"
      "PARTOFTHEDOORWAYWASREMOVEDWITHTREMBLINGHANDSIMADEATINYBREACHINTHEUPPER"
      "LEFTHANDCORNERANDTHENWIDENINGTHEHOLEALITTLEIINSERTEDTHECANDLEANDPEERED"
      "INTHEHOTAIRESCAPINGFROMTHECHAMBERCAUSEDTHEFLAMETOFLICKERBUTPRESENTLY"
      "DETAILSOFTHEROOMWITHINEMERGEDFROMTHEMISTXCANYOUSEEANYTHINGQ")


def hdr(t):
    print("\n" + "=" * 76 + "\n" + t + "\n" + "=" * 76, flush=True)


def full_crib():
    return K4, {s + i: ch for s, w in CRIBS for i, ch in enumerate(w)}


def reduce_text(ct, drop):
    keep = [i for i, ch in enumerate(ct) if ch not in drop]
    newpos = {old: new for new, old in enumerate(keep)}
    crib = {}
    for s, w in CRIBS:
        for i, ch in enumerate(w):
            if s + i not in newpos:
                return None, None
            crib[newpos[s + i]] = ch
    return "".join(ct[i] for i in keep), crib


# ----------------------------------------------------------------------------- tests
def periodic_shift(ct, crib, maxp=60):
    pos = sorted(crib)
    out = []
    for an, A in ALPHAS.items():
        for m, g in KEY.items():
            ks = {i: g(A.index(ct[i]), A.index(crib[i])) for i in pos}
            for p in range(1, maxp + 1):
                checks = len(pos) - len({i % p for i in pos})
                if checks == 0:
                    continue
                seen, ok = {}, True
                for i in pos:
                    if seen.setdefault(i % p, ks[i]) != ks[i]:
                        ok = False
                        break
                if ok:
                    out.append((an, m, p, checks))
    return out


def general_periodic(ct, crib, maxp=60):
    pos = sorted(crib)
    excluded, alive, untestable = [], [], []
    for L in range(1, maxp + 1):
        checks, ok = 0, True
        for a, b in itertools.combinations(pos, 2):
            if (b - a) % L:
                continue
            sp, sc = crib[a] == crib[b], ct[a] == ct[b]
            if sp or sc:
                checks += 1
                if sp != sc:
                    ok = False
        (excluded if not ok else alive if checks else untestable).append((L, checks))
    return excluded, alive, untestable


def two_stage(ct, crib, A1, m1, A2, m2, p1, p2):
    """Exact test: x = E1(p, k1[i%p1]) in A1, c = E2(x, k2[i%p2]) in A2."""
    adj = {}
    for i in sorted(crib):
        pi, ci = A1.index(crib[i]), A2.index(ct[i])
        h = [KEY[m2](ci, A2.index(A1[ENC[m1](pi, k)])) for k in range(26)]
        hinv = [0] * 26
        for k, v in enumerate(h):
            hinv[v] = k
        a, b = ("a", i % p1), ("b", i % p2)
        adj.setdefault(a, []).append((b, h))
        adj.setdefault(b, []).append((a, hinv))
    seen, checks = set(), 0
    for start in adj:
        if start in seen:
            continue
        comp, stack = [], [start]
        seen.add(start)
        while stack:
            u = stack.pop()
            comp.append(u)
            for v, _ in adj[u]:
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        checks += sum(len(adj[u]) for u in comp) // 2 - len(comp) + 1
        found = False
        for root in range(26):
            val, stack, ok = {start: root}, [start], True
            while stack and ok:
                u = stack.pop()
                for v, h in adj[u]:
                    nv = h[val[u]]
                    if v in val:
                        if val[v] != nv:
                            ok = False
                            break
                    else:
                        val[v] = nv
                        stack.append(v)
            if ok:
                found = True
                break
        if not found:
            return False, None
    return True, checks


def two_stage_sweep(ct, crib, maxp=20, min_checks=6):
    n, hits, weak = 0, [], 0
    for (n1, A1), (n2, A2) in ((("KA", KA), ("AZ", AZ)), (("AZ", AZ), ("KA", KA))):
        for m1 in ENC:
            for m2 in ENC:
                for p1 in range(1, maxp + 1):
                    for p2 in range(1, maxp + 1):
                        n += 1
                        ok, checks = two_stage(ct, crib, A1, m1, A2, m2, p1, p2)
                        if ok:
                            if checks >= min_checks:
                                hits.append((n1, m1, p1, n2, m2, p2, checks))
                            else:
                                weak += 1
    return n, hits, weak


def running_key(ct, crib):
    pos = sorted(crib)
    sources = {"K1": K1, "K2": K2, "K3": K3, "K123": K1 + K2 + K3}
    sources.update({k + "-rev": v[::-1] for k, v in list(sources.items())})
    best, trials = (0,), 0
    for sn, S in sources.items():
        L = len(S)
        for an, A in ALPHAS.items():
            Sidx = [A.index(ch) for ch in S]
            for m, g in KEY.items():
                ks = [g(A.index(ct[i]), A.index(crib[i])) for i in pos]
                for o in range(L):
                    sc = sum(Sidx[(o + i) % L] == k for i, k in zip(pos, ks))
                    trials += 1
                    if sc > best[0]:
                        best = (sc, sn, an, m, o)
    return trials, best


def perm_search(ct, crib, SRC, names, periods=range(1, 13)):
    pos = np.array(sorted(crib))
    iu0, iu1 = np.triu_indices(len(pos), 1)
    INV = np.argsort(SRC, axis=1)
    pairsA = {}
    for per in periods:
        first, a_idx, b_idx = {}, [], []
        for k, q in enumerate(pos):
            r = int(q) % per
            if r in first:
                a_idx.append(first[r]); b_idx.append(k)
            else:
                first[r] = k
        pairsA[per] = (np.array(a_idx), np.array(b_idx))
    hits, n_cfg = [], 0
    for dname, J in (("T", INV[:, pos]), ("T^-1", SRC[:, pos])):
        for an, A in ALPHAS.items():
            c = np.array([A.index(ch) for ch in ct])[J]
            p = np.array([A.index(crib[i]) for i in pos])[None, :]
            for m, S in (("Vigenere", (c - p) % 26), ("Beaufort", (c + p) % 26),
                         ("VarBeaufort", (p - c) % 26)):
                for per in periods:
                    a_idx, b_idx = pairsA[per]
                    Rm = J % per
                    okA = np.all(S[:, a_idx] == S[:, b_idx], axis=1)
                    okB = ~np.any((Rm[:, iu0] == Rm[:, iu1]) & (S[:, iu0] != S[:, iu1]), axis=1)
                    n_cfg += 2 * len(J)
                    for case, ok in (("C=T(Sub(P))", okA), ("C=Sub(T(P))", okB)):
                        hits += [(names[r], dname, case, an, m, per) for r in np.nonzero(ok)[0]]
    return hits, n_cfg


def columnar_family(n, wmax=8):
    rows, names = [], []
    for w in range(2, wmax + 1):
        cols = [list(range(c, n, w)) for c in range(w)]
        for o in itertools.permutations(range(w)):
            rows.append([i for c in o for i in cols[c]])
            names.append(("columnar", w, o))
    return np.array(rows, dtype=np.int32), names


def rotation_family(n):
    def rot(w, cw):
        rows = -(-n // w)
        cols = range(w) if cw else range(w - 1, -1, -1)
        return np.array([r * w + c for c in cols
                         for r in (range(rows - 1, -1, -1) if cw else range(rows))
                         if r * w + c < n])
    singles = [((w, cw), rot(w, cw)) for w in range(2, n // 2 + 1) for cw in (True, False)]
    rows = [s for _, s in singles]
    names = [("rot",) + k for k, _ in singles]
    for k1, s1 in singles:
        for k2, s2 in singles:
            rows.append(s1[s2])
            names.append(("rot2",) + k1 + k2)
    return np.stack(rows), names


# ----------------------------------------------------------------------------- controls
def controls():
    rnd = random.Random(11)
    base = ("CONTROLTEXTFORTHETWOSTAGESOLVERWHICHMUSTFINDTHEPLANTEDKEYSOTHERWISE"
            "THENEGATIVERESULTSMEANNOTHINGATALL") * 2
    pt = list(base[:97])
    for s, w in CRIBS:
        pt[s:s + len(w)] = w
    pt = "".join(pt)
    _, crib = full_crib()
    k1, k2 = "PALIM", "BERLINC"
    x = "".join(KA[ENC["Vigenere"](KA.index(ch), KA.index(k1[i % 5]))] for i, ch in enumerate(pt))
    ct = "".join(AZ[ENC["Beaufort"](AZ.index(ch), AZ.index(k2[i % 7]))] for i, ch in enumerate(x))
    n, hits, weak = two_stage_sweep(ct, crib)
    print("two-stage control (KA-Vigenere p=5 then AZ-Beaufort p=7) found:",
          any(h[:6] == ("KA", "Vigenere", 5, "AZ", "Beaufort", 7) for h in hits))
    # null-letter control: insert W nulls into a columnar+Vigenere ciphertext
    w, order = 7, tuple(rnd.sample(range(7), 7))
    cols = [list(range(c, 92, w)) for c in range(w)]
    src = [i for c in order for i in cols[c]]
    pt92 = pt[:21] + pt[22:]          # pretend plaintext of 92 letters
    pt92 = list((pt92 * 2)[:92])
    ct_w, crib_w = reduce_text(K4, "W")
    for i, ch in crib_w.items():
        pt92[i] = ch
    pt92 = "".join(pt92)
    t = "".join(pt92[i] for i in src)
    c92 = "".join(KA[ENC["Vigenere"](KA.index(ch), KA.index("KRYPTOS"[i % 7]))] for i, ch in enumerate(t))
    SRC, names = columnar_family(92, 8)
    hits, _ = perm_search(c92, crib_w, SRC, names)
    print("null-variant transposition control found:",
          (("columnar", w, order), "T", "C=Sub(T(P))", "KA", "Vigenere", 7) in hits)


# ----------------------------------------------------------------------------- main
if __name__ == "__main__":
    t0 = time.time()
    hdr("Controls (planted keys must be found)")
    controls()

    ct, crib = full_crib()
    hdr("A. General periodic polyalphabetic (arbitrary alphabet per key slot), period 1..60")
    ex, alive, unt = general_periodic(ct, crib)
    print("excluded periods        :", [L for L, _ in ex])
    print("not excluded (checks)   :", alive)
    print("untestable by the cribs :", [L for L, _ in unt])

    hdr("B. Two-stage tableau cipher, stage alphabets KA->AZ or AZ->KA, 3x3 models, p1,p2 = 1..20")
    n, hits, weak = two_stage_sweep(ct, crib)
    print(f"{n} configurations; consistent with >=6 independent checks: {hits or 'NONE'}")
    print(f"consistent but too weakly constrained to judge (<6 checks): {weak}")

    hdr("C. Null-letter hypothesis (letter removed as unencrypted separator)")
    fixed = set(K4[s + i] for s, w in CRIBS for i in range(len(w)))
    candidates = [ch for ch in AZ if ch in K4 and ch not in fixed]
    print("Letters that never occur under the cribs (possible nulls):", "".join(candidates))
    for ch in candidates:
        r_ct, r_crib = reduce_text(K4, ch)
        ps = periodic_shift(r_ct, r_crib)
        ex, alive, _ = general_periodic(r_ct, r_crib, 24)
        n2, h2, _ = two_stage_sweep(r_ct, r_crib, maxp=12)
        tr, best = running_key(r_ct, r_crib)
        print(f"  null={ch}: len {len(r_ct)} | periodic shift hits {ps or 'none'} | "
              f"general periodic alive {[L for L, _ in alive] or 'none'} | "
              f"two-stage hits {h2 or 'none'} | running key best {best[0]}/24")

    hdr("C2. W as null: transpositions x periodic substitution on the 92-letter text")
    r_ct, r_crib = reduce_text(K4, "W")
    print("reduced text:", r_ct)
    SRC, names = columnar_family(len(r_ct), 8)
    h, n_cfg = perm_search(r_ct, r_crib, SRC, names)
    print(f"columnar widths 2..8, all orders: {n_cfg:,} configs -> {h[:10] or 'NONE'}")
    SRC, names = rotation_family(len(r_ct))
    h, n_cfg = perm_search(r_ct, r_crib, SRC, names)
    print(f"grid rotations (single+double): {n_cfg:,} configs -> {h[:10] or 'NONE'}")
    print(f"\ntotal time {time.time() - t0:.1f}s")
