# -*- coding: utf-8 -*-
"""Независимая проверка: существует ли у Quagmire IV с прогрессивным ключом хоть одно взаимно однозначное решение на подсказках.
Линейная система по модулям 13 и 2 (как в k4_freephase_q.py) + поиск инъективного решения."""
import itertools, random, sys
from k4_polyphonic import CT, POS, PT
from k4_freephase_q import nullspace

def feasible(L, offs, ct=CT, tries=300, rnd=random.Random(1)):
    var = {}
    def V(name): return var.setdefault(name, len(var))
    rows = []; rhs = []
    for i in sorted(POS):
        rows.append([(("y", ct[i]), 1), (("x", PT[i]), -1), (("k", i % L), -1)]); rhs.append(offs[i] % 26)
    for terms in rows:
        for name, _ in terms: V(name)
    n = len(var); dense = []
    for terms in rows:
        r = [0] * n
        for name, c in terms: r[var[name]] += c
        dense.append(r)
    p13, b13 = nullspace(dense, rhs, n, 13); p2, b2 = nullspace(dense, rhs, n, 2)
    if p13 is None or p2 is None: return "нет (линейное противоречие по модулю %s)" % ("13" if p13 is None else "2")
    classes = {}
    for name, idx in var.items():
        if name[0] != "k": classes.setdefault(name[0], []).append((idx, name[1]))
    pairs = [(a, b, na + "=" + nb) for g in classes.values() for (a, na), (b, nb) in itertools.combinations(g, 2)]
    def forced(part, basis, a, b, q): return (part[a] - part[b]) % q == 0 and all((v[a] - v[b]) % q == 0 for v in basis)
    bad = [nm for a, b, nm in pairs if forced(p13, b13, a, b, 13) and forced(p2, b2, a, b, 2)]
    if bad: return "нет (вынужденное совпадение мест букв: %s)" % ", ".join(bad[:4])
    def build(t, u):
        v13 = list(p13)
        for coef, bv in zip(t, b13):
            if coef: v13 = [(x + coef * y) % 13 for x, y in zip(v13, bv)]
        v2 = list(p2)
        for coef, bv in zip(u, b2):
            if coef: v2 = [(x + y) % 2 for x, y in zip(v2, bv)]
        return [(a * 14 + b * 13) % 26 for a, b in zip(v13, v2)]
    def coll(v): return sum(1 for a, b, _ in pairs if v[a] == v[b])
    for _ in range(tries):
        t = [rnd.randrange(13) for _ in b13]; u = [rnd.randrange(2) for _ in b2]; cur = coll(build(t, u)); imp = True
        while cur and imp:
            imp = False
            for j in rnd.sample(range(len(t)), len(t)):
                old = t[j]; best = (cur, old)
                for val in range(13):
                    if val == old: continue
                    t[j] = val; c = coll(build(t, u))
                    if c < best[0]: best = (c, val)
                t[j] = best[1]
                if best[0] < cur: cur = best[0]; imp = True
            for j in range(len(u)):
                u[j] ^= 1; c = coll(build(t, u))
                if c < cur: cur = c; imp = True
                else: u[j] ^= 1
        if cur == 0: return "да"
    return "не найдено (размерности: mod 13 - %d, mod 2 - %d)" % (len(b13), len(b2))

if __name__ == "__main__":
    for L in [int(x) for x in sys.argv[1].split(",")]:
        for r in (1, 2, 13):
            res = {}
            for ph in range(L):
                offs = [(r * ((i + ph) // L)) % 26 for i in range(97)]; res[ph] = feasible(L, offs)
            print(f"L={L}, r={r}:", "; ".join(f"ph{ph}: {v}" for ph, v in res.items()), flush=True)
