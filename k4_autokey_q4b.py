# -*- coding: utf-8 -*-
"""Автоключ с таблицей из ДВУХ произвольных алфавитов: алфавит ключа совпадает с алфавитом текста (z = x) или шифра (z = y).
Формы: y(c) = x(p) + z(q) (Виженер), y(c) = z(q) - x(p) (Бофор), y(c) = x(p) - z(q) (вариант). q - буква шифра или текста на расстоянии L.
Точная проверка: линейная система по модулям 13 и 2 + поиск взаимно однозначного решения."""
import itertools, random
from k4_polyphonic import CT, POS, PT
from k4_freephase_q import nullspace
def feasible(rows, tries=20, seed=1):
    rnd = random.Random(seed); var = {}
    for terms in rows:
        for name, _ in terms: var.setdefault(name, len(var))
    n = len(var); dense = []
    for terms in rows:
        r = [0] * n
        for name, c in terms: r[var[name]] += c
        dense.append(r)
    rhs = [0] * len(rows)
    p13, b13 = nullspace(dense, rhs, n, 13); p2, b2 = nullspace(dense, rhs, n, 2)
    if p13 is None or p2 is None: return "нет", 0
    classes = {}
    for name, idx in var.items():
        if name[0] in "xy": classes.setdefault(name[0], []).append((idx, name[1]))
    pairs = [(a, b) for g in classes.values() for (a, _), (b, _) in itertools.combinations(g, 2)]
    def forced(part, basis, a, b, q): return (part[a] - part[b]) % q == 0 and all((v[a] - v[b]) % q == 0 for v in basis)
    if any(forced(p13, b13, a, b, 13) and forced(p2, b2, a, b, 2) for a, b in pairs): return "нет", len(b13)
    def build(t, u):
        v13 = list(p13)
        for coef, bv in zip(t, b13):
            if coef: v13 = [(x + coef * y) % 13 for x, y in zip(v13, bv)]
        v2 = list(p2)
        for coef, bv in zip(u, b2):
            if coef: v2 = [(x + y) % 2 for x, y in zip(v2, bv)]
        return [(a * 14 + b * 13) % 26 for a, b in zip(v13, v2)]
    def coll(v): return sum(1 for a, b in pairs if v[a] == v[b])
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
        if cur == 0: return "да", len(b13)
    return "?", len(b13)
def rows_for(kind, tie, form, L, ct=CT):
    rows = []
    for i in sorted(POS):
        j = i - L
        if not 0 <= j < len(ct): q = ("k", "primer", j)
        elif kind == "шифр": q = (tie, ct[j])
        else: q = (tie, PT[j]) if j in PT else ("k", "u", j)
        sp, sq = {"V": (-1, -1), "B": (1, -1), "X": (-1, 1)}[form]        # y - x - z = 0;  y + x - z = 0;  y - x + z = 0
        rows.append([(("y", ct[i]), 1), (("x", PT[i]), sp), (q, sq)])
    return rows
if __name__ == "__main__":
    for kind in ("шифр", "текст"):
        for tie in "xy":
            for form in "VBX":
                yes = []; unk = []
                for L in list(range(1, 61)) + list(range(-60, 0)):
                    r, free = feasible(rows_for(kind, tie, form, L))
                    if r == "да": yes.append((L, free))
                    elif r == "?": unk.append((L, free))
                print(f"ключ = буква ({kind}), алфавит ключа = алфавит {'текста' if tie == 'x' else 'шифра'}, форма {form}: возможны {yes[:40]}{' …' if len(yes) > 40 else ''}; не решено {unk[:12]}", flush=True)
