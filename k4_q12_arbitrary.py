# -*- coding: utf-8 -*-
"""Quagmire I / II with ONE arbitrary (hand-made) alphabet and one standard alphabet (AZ or KA).

   Q1:  c = T[ a(p) + k_i ]      a = arbitrary bijection on plaintext letters, T known
   Q2:  c = B[ T^-1(p) + k_i ]   B = arbitrary bijection on cipher letters,    T known
Keys: periodic (any letters, L = 1..60), progressive k_i = k0 + b*i, running key from sculpture texts.
Exact test: union-find with potentials (val(u) - val(v) = d mod 26) + injectivity of the arbitrary alphabet.
With one alphabet arbitrary, Vig/Beau/VarBeau collapse to one form for free keys (negate the alphabet);
for known running keys two forms remain (y - k, y + k)."""
import random
import string

from kryptos_text import K4, LEFT, TABLEAU, MORSE

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
CRIB = {21 + i: ch for i, ch in enumerate("EASTNORTHEAST")}
CRIB.update({63 + i: ch for i, ch in enumerate("BERLINCLOCK")})
POS = sorted(CRIB)


def consistent(edges, letters):
    par, pot = {}, {}

    def find(x):
        if x not in par:
            par[x] = x; pot[x] = 0
        off = 0
        while par[x] != x:
            off += pot[x]; x = par[x]
        return x, off % 26

    for u, v, d in edges:
        ru, ou = find(u); rv, ov = find(v)
        if ru == rv:
            if (ou - ov - d) % 26:
                return False
        else:
            par[ru] = rv; pot[ru] = (d - ou + ov) % 26
    groups = {}
    for x in letters:
        r, o = find(x)
        groups.setdefault(r, []).append(o)
    gl = []
    for offs in groups.values():
        if len(set(offs)) != len(offs):
            return False
        gl.append(offs)
    gl.sort(key=len, reverse=True)
    used = [False] * 26

    def bt(k):
        if k == len(gl):
            return True
        for r in range(26 if k else 1):
            vals = [(o + r) % 26 for o in gl[k]]
            if not any(used[v] for v in vals):
                for v in vals:
                    used[v] = True
                if bt(k + 1):
                    return True
                for v in vals:
                    used[v] = False
        return False

    return bt(0)


def edges_for(ct, side, T, keyidx):
    """keyidx(i) -> (slot node, known key offset). side 'Q1' (plain arbitrary) or 'Q2' (cipher arbitrary)."""
    E, letters = [], set()
    for i in POS:
        node, kk = keyidx(i)
        if side == "Q1":
            u, d = ("L", CRIB[i]), T.index(ct[i]) - kk
        else:
            u, d = ("L", ct[i]), T.index(CRIB[i]) + kk
        E.append((u, node, d % 26)); letters.add(u)
    return E, letters


def checks(E, letters):
    nodes = {u for u, _, _ in E} | {v for _, v, _ in E}
    par = {x: x for x in nodes}

    def f(x):
        while par[x] != x:
            x = par[x]
        return x
    comps = len(nodes)
    for u, v, _ in E:
        a, b = f(u), f(v)
        if a != b:
            par[a] = b; comps -= 1
    return len(E) - (len(nodes) - comps)


def run(ct):
    out = {}
    for tn, T in (("AZ", AZ), ("KA", KA)):
        for side in ("Q1", "Q2"):
            for L in range(1, 61):
                E, lt = edges_for(ct, side, T, lambda i, L=L: (("S", i % L), 0))
                out[("periodic", tn, side, L)] = consistent(E, lt)
            for b in range(26):
                E, lt = edges_for(ct, side, T, lambda i, b=b: ("G", b * i))
                out[("progressive", tn, side, b)] = consistent(E, lt)
    return out


if __name__ == "__main__":
    res = run(K4)
    rnd = random.Random(5)
    nulls = [run("".join(K4[i] if i not in CRIB else rnd.choice(AZ) for i in range(97))) for _ in range(300)]
    print("family / table / side / parameter : K4 consistent?  (random-text pass rate, cycle checks)")
    alive = []
    for key, ok in res.items():
        rate = sum(n[key] for n in nulls) / len(nulls)
        if key[0] == "periodic":
            E, lt = edges_for(K4, key[2], AZ if key[1] == "AZ" else KA, lambda i, L=key[3]: (("S", i % L), 0))
        else:
            E, lt = edges_for(K4, key[2], AZ if key[1] == "AZ" else KA, lambda i: ("G", 0))
        if ok:
            alive.append((key, rate, checks(E, lt)))
    for key, rate, ch in alive:
        flag = "  <-- informative" if rate < 0.05 else ""
        print(f"  {key}: CONSISTENT  (random passes {rate:.0%}, {ch} cycle checks){flag}")
    excluded = [k for k, ok in res.items() if not ok]
    print(f"excluded: {len(excluded)} of {len(res)} settings")

    # running keys from sculpture texts, arbitrary alphabet on one side
    import k4_panel_overlay as PO
    srcs = {"K1": PO.K1, "K2": PO.k2p.replace("?", ""), "K3": PO.K3, "K1K2K3": PO.K1 + PO.k2p.replace("?", "") + PO.K3,
            "sculptureCT": "".join(LEFT).replace("?", ""), "tableau": "".join(TABLEAU),
            "morse": "".join(ch for ch in "".join(MORSE) if ch.isalpha()), "K4": K4}
    hits, trials = [], 0
    for sn, S in list(srcs.items()):
        for rev in (False, True):
            S2 = (S[::-1] if rev else S) * 3
            for off in range(len(S)):
                for nn, N in (("AZ", AZ), ("KA", KA)):
                    ks = {i: N.index(S2[off + i]) for i in POS}
                    for sgn in (1, -1):
                        for tn, T in (("AZ", AZ), ("KA", KA)):
                            for side in ("Q1", "Q2"):
                                E, lt = edges_for(K4, side, T, lambda i: ("G", sgn * ks[i]))
                                trials += 1
                                if consistent(E, lt):
                                    hits.append((sn, rev, off, nn, sgn, tn, side))
    print(f"running key (sculpture texts, any offset, both directions) + one arbitrary alphabet: "
          f"{trials:,} settings -> consistent: {hits[:10] if hits else 'NONE'}")
