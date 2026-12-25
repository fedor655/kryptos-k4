# -*- coding: utf-8 -*-
"""«Матричная система»: текст записан в сетку шириной w, сдвиг = ключ СТОЛБЦА + ключ СТРОКИ (два независимых ключа),
алфавиты открытого текста и шифра - ДВА ПРОИЗВОЛЬНЫХ (как Quagmire IV). Точная проверка: есть ли на подсказках хоть одно
взаимно однозначное решение (линейная система по модулям 13 и 2 + поиск инъективного решения).
Ключ строк может быть периодическим с периодом m (m = 0 - у каждой строки свой ключ).
  python k4_rowcol_q4.py [wmin] [wmax]"""
import itertools, random, sys
from k4_polyphonic import CT, POS, PT
from k4_freephase_q import nullspace

def feasible(keyvars, ct=CT, tries=200, seed=1):
    """keyvars(i) -> список имён ключевых переменных, входящих в уравнение позиции i: y(c) = x(p) + сумма ключей."""
    rnd = random.Random(seed); var = {}
    def V(name): return var.setdefault(name, len(var))
    rows = []
    for i in sorted(POS):
        terms = [(("y", ct[i]), 1), (("x", PT[i]), -1)] + [(("k",) + tuple(kv), -1) for kv in keyvars(i)]
        for name, _ in terms: V(name)
        rows.append(terms)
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
        if name[0] != "k": classes.setdefault(name[0], []).append((idx, name[1]))
    pairs = [(a, b, na + "=" + nb) for g in classes.values() for (a, na), (b, nb) in itertools.combinations(g, 2)]
    def forced(part, basis, a, b, q): return (part[a] - part[b]) % q == 0 and all((v[a] - v[b]) % q == 0 for v in basis)
    bad = [nm for a, b, nm in pairs if forced(p13, b13, a, b, 13) and forced(p2, b2, a, b, 2)]
    free = len(b13)                     # размерность семейства решений по модулю 13 (включая калибровочные сдвиги)
    if bad: return "нет (" + ", ".join(bad[:3]) + ")", free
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
        if cur == 0: return "да", free
    return "?", free

def rowcol(w, off, m):
    def kv(i):
        r, c = divmod(i + off, w)
        return [("c", c), ("r", r % m if m else r)]
    return kv

if __name__ == "__main__":
    wmin = int(sys.argv[1]) if len(sys.argv) > 1 else 2; wmax = int(sys.argv[2]) if len(sys.argv) > 2 else 14
    shuf = []
    rnd = random.Random(7)
    for _ in range(40):
        rest = [CT[i] for i in range(97)]; rnd.shuffle(rest); shuf.append("".join(rest))
    for w in range(wmin, wmax + 1):
        for off in range(w):
            out = []
            for m in [0] + list(range(1, 15)):
                res, free = feasible(rowcol(w, off, m))
                if res.startswith("да") or res == "?":
                    # сколько перемешанных шифртекстов проходят ту же проверку (сила проверки)
                    ok = sum(1 for s in shuf if feasible(rowcol(w, off, m), ct=s, tries=40)[0] != "нет" and not feasible(rowcol(w, off, m), ct=s, tries=40)[0].startswith("нет"))
                    out.append(f"m={m or 'своб.'}: {res} (семейство {free}, перемешанных проходит {ok}/40)")
            print(f"ширина {w}, сдвиг сетки {off}: " + ("; ".join(out) if out else "исключено при любом ключе строк"), flush=True)
