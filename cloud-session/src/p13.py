"""Quagmire I / II (one known alphabet, one unknown mixed alphabet) with key period p: the cribs determine the column
shifts and the unknown alphabet on crib letters up to one free offset per connected component. Enumerate and inspect."""
import itertools, math, sys
from kdata import *
POS = sorted(KNOWN)
FREQ = dict(zip("ETAOINSHRDLCUMWFGYPBVKJXQZ", [12.7,9.1,8.2,7.5,7.0,6.7,6.3,6.1,6.0,4.3,4.0,2.8,2.8,2.4,2.4,2.2,2.0,2.0,1.9,1.5,1.0,0.8,0.15,0.15,0.1,0.07]))
def solve(p, side, alpha, e):
    # equations: X(letter) + S(col) = w   where
    #  side 'plain' : X = e*sigma(P), w = idx(C)          (C = e*sigma(P) + s)
    #  side 'cipher': X = tau(C),     S' = -s, w = e*idx(P) (tau(C) = e*idx(P) + s)
    eqs = []
    for i in POS:
        if side == "plain": eqs.append((KNOWN[i], i % p, alpha.index(K4[i])))
        else: eqs.append((K4[i], i % p, (e * alpha.index(KNOWN[i])) % 26))
    # connected components over bipartite graph
    adjL, adjC = {}, {}
    for L, c, w in eqs:
        adjL.setdefault(L, []).append((c, w)); adjC.setdefault(c, []).append((L, w))
    seenL, seenC, comps = {}, {}, []
    for L0 in adjL:
        if L0 in seenL: continue
        comp = {"L": {L0: 0}, "C": {}}; stack = [("L", L0)]; seenL[L0] = 0; ok = True
        while stack:
            kind, x = stack.pop()
            if kind == "L":
                for c, w in adjL[x]:
                    v = (w - comp["L"][x]) % 26
                    if c in comp["C"]:
                        if comp["C"][c] != v: ok = False
                    else: comp["C"][c] = v; seenC[c] = 1; stack.append(("C", c))
            else:
                for L, w in adjC[x]:
                    v = (w - comp["C"][x]) % 26
                    if L in comp["L"]:
                        if comp["L"][L] != v: ok = False
                    else: comp["L"][L] = v; seenL[L] = 1; stack.append(("L", L))
        if not ok: return None
        comps.append(comp)
    return comps
def enumerate_pt(p, side, alpha, e, comps, max_comp=3):
    if len(comps) > max_comp: return None
    out = []
    for offs in itertools.product(range(26), repeat=len(comps)):
        X, S = {}, {}
        for comp, o in zip(comps, offs):
            for L, v in comp["L"].items(): X[L] = (v + o) % 26
            for c, v in comp["C"].items(): S[c] = (v - o) % 26
        if len(set(X.values())) != len(X): continue
        inv = {v: L for L, v in X.items()}
        pt = []
        for i, ch in enumerate(K4):
            r = i % p
            if r not in S: pt.append("."); continue
            if side == "plain":
                pt.append(inv.get((alpha.index(ch) - S[r]) % 26, "."))
            else:
                if ch not in X: pt.append("."); continue
                pt.append(alpha[(e * (X[ch] + S[r])) % 26])
        s = "".join(pt)
        assert all(s[i] == KNOWN[i] for i in POS)
        rev = [c for i, c in enumerate(s) if c != "." and i not in KNOWN]
        ll = sum(math.log(FREQ[c] / 100) for c in rev) / max(len(rev), 1)
        out.append((len(rev), ll, s, offs))
    return out
for p in (13, 16, 18, 19, 20, 23, 24, 25, 26, 8, 11, 12):
    for side in ("plain", "cipher"):
        for an, al in (("STD", STD), ("KA", KA)):
            for e in (1, -1):
                comps = solve(p, side, al, e)
                if comps is None: continue
                res = enumerate_pt(p, side, al, e, comps)
                if res is None:
                    print(f"p={p} {side} {an} e={e:+d}: consistent but {len(comps)} free offsets (too many to pin down)"); continue
                if not res: print(f"p={p} {side} {an} e={e:+d}: no injective solution"); continue
                key = (lambda x: -x[0]) if side == "plain" else (lambda x: -x[1])
                res.sort(key=key)
                seen=set(); uniq=[]
                for k in res:
                    if k[2] not in seen: seen.add(k[2]); uniq.append(k)
                print(f"p={p} {side} {an} e={e:+d}: {len(uniq)} distinct candidates, components={len(comps)}; best:")
                for k in uniq[:6]: print(f"    revealed={k[0]:2d} avgloglik={k[1]:.2f} {k[2]}")
                sys.stdout.flush()
