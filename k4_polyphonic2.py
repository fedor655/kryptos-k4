# -*- coding: utf-8 -*-
"""Полифоническая маска d(p) + ИЗВЕСТНОЕ слово (любое смещение, знак, нумерация) + произвольный периодический ключ (период 1..9)."""
import random
from k4_polyphonic import CT, AZ, KA, ALPH, POS, PT
from k4_triple import WORDS

def solve_vals(cvals, L):
    adj = {}
    for idx, i in enumerate(POS):
        a = ("k", i % L); b = ("d", PT[i]); r = cvals[idx]
        adj.setdefault(a, []).append((b, r)); adj.setdefault(b, []).append((a, r))
    val = {}; comps = 0
    for start in adj:
        if start in val: continue
        comps += 1; val[start] = 0; stack = [start]
        while stack:
            x = stack.pop()
            for y, r in adj[x]:
                want = (r - val[x]) % 26
                if y in val:
                    if val[y] != want: return False, 0, None
                else:
                    val[y] = want; stack.append(y)
    return True, len(POS) - (len(adj) - comps), val

def run(ct):
    hits = []; tested = 0
    for ca in ("AZ", "KA"):
        cv = [ALPH[ca].index(ct[i]) for i in POS]
        for w in WORDS:
            for wa in ("AZ", "KA"):
                wv = [ALPH[wa].index(ch) for ch in w]
                for o in range(len(w)):
                    for s in (1, -1):
                        r = [(cv[idx] - s * wv[(i + o) % len(w)]) % 26 for idx, i in enumerate(POS)]
                        for L in range(1, 10):
                            tested += 1
                            ok, extra, val = solve_vals(r, L)
                            if ok and extra >= 4: hits.append((ca, w, wa, o, s, L, extra, val))
    return hits, tested

if __name__ == "__main__":
    hits, tested = run(CT)
    print("проверено:", tested, "| совместимых (>= 4 избыточных проверок):", len(hits))
    for h in hits[:20]:
        ds = {n[1]: v for n, v in h[7].items() if n[0] == "d"}
        print("  ", h[:7], dict(sorted(ds.items())))
    rnd = random.Random(2); tot = 0
    for _ in range(5):
        s = list(CT); rnd.shuffle(s); tot += len(run("".join(s))[0])
    print("у перемешанных шифртекстов в среднем:", tot / 5)
