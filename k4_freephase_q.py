# -*- coding: utf-8 -*-
"""Точная проверка Quagmire с НЕИЗВЕСТНЫМИ алфавитами при свободной фазе второй подсказки.
Уравнения по модулю 26: y(c_i) = s*x(p_i) + k[слот(i)], x и y инъективны.
Q4: x и y разные.  Q3: x = y.  Q1: y = AZ/KA (скрыт алфавит текста).  Q2: x = AZ/KA (скрыт алфавит шифра).
Метод: линейная система отдельно по модулю 13 и по модулю 2 (китайская теорема), затем поиск инъективного решения.
Ответы: 'нет' - какая-то пара букв вынужденно совпадает (строго); 'да' - найдено решение; '?' - не найдено, но и не доказано."""
import random, itertools
from k4_polyphonic import CT, ALPH, POS, PT

def nullspace(rows, rhs, n, q):
    """решение A v = b над GF(q): (частное решение или None, базис ядра)"""
    M = [[c % q for c in r] + [b % q] for r, b in zip(rows, rhs)]
    piv = []; r = 0
    for c in range(n):
        p = next((i for i in range(r, len(M)) if M[i][c]), None)
        if p is None: continue
        M[r], M[p] = M[p], M[r]
        inv = pow(M[r][c], -1, q); M[r] = [(v * inv) % q for v in M[r]]
        for i in range(len(M)):
            if i != r and M[i][c]:
                f = M[i][c]; M[i] = [(a - f * b) % q for a, b in zip(M[i], M[r])]
        piv.append(c); r += 1
        if r == len(M): break
    if any(row[n] for row in M[r:]): return None, []
    part = [0] * n
    for i, c in enumerate(piv): part[c] = M[i][n]
    free = [c for c in range(n) if c not in piv]; basis = []
    for f in free:
        v = [0] * n; v[f] = 1
        for i, c in enumerate(piv): v[c] = (-M[i][f]) % q
        basis.append(v)
    return part, basis

def feasible(L, d, mode, sign=1, ct=CT, tries=400, rnd=random.Random(1)):
    var = {}
    def V(name): return var.setdefault(name, len(var))
    rows = []; rhs = []; fixedA = None
    if isinstance(mode, tuple): fixedA = ALPH[mode[1]]
    for i in POS:
        s = ("k", (i + (d if i >= 63 else 0)) % L)
        if mode == "Q3": terms = [(("a", ct[i]), 1), (("a", PT[i]), -sign), (s, -1)]; b = 0
        elif mode == "Q4": terms = [(("y", ct[i]), 1), (("x", PT[i]), -sign), (s, -1)]; b = 0
        elif mode[0] == "Q1": terms = [(("x", PT[i]), sign), (s, 1)]; b = fixedA.index(ct[i])
        else: terms = [(("y", ct[i]), 1), (s, -1)]; b = sign * fixedA.index(PT[i])
        rows.append(terms); rhs.append(b)
    for terms in rows:
        for name, _ in terms: V(name)
    n = len(var)
    dense = []
    for terms in rows:
        r = [0] * n
        for name, c in terms: r[var[name]] += c
        dense.append(r)
    p13, b13 = nullspace(dense, rhs, n, 13); p2, b2 = nullspace(dense, rhs, n, 2)
    if p13 is None or p2 is None: return "нет"
    classes = {}
    for name, idx in var.items():
        if name[0] != "k": classes.setdefault(name[0], []).append(idx)
    pairs = [(a, b) for g in classes.values() for a, b in itertools.combinations(g, 2)]
    def forced(part, basis, a, b, q): return (part[a] - part[b]) % q == 0 and all((v[a] - v[b]) % q == 0 for v in basis)
    if any(forced(p13, b13, a, b, 13) and forced(p2, b2, a, b, 2) for a, b in pairs): return "нет"
    # поиск инъективного решения: случайные старты + покоординатный спуск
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
        t = [rnd.randrange(13) for _ in b13]; u = [rnd.randrange(2) for _ in b2]
        cur = coll(build(t, u))
        improved = True
        while cur and improved:
            improved = False
            for j in rnd.sample(range(len(t)), len(t)):
                old = t[j]; best = (cur, old)
                for val in range(13):
                    if val == old: continue
                    t[j] = val; c = coll(build(t, u))
                    if c < best[0]: best = (c, val)
                t[j] = best[1]
                if best[0] < cur: cur = best[0]; improved = True
            for j in range(len(u)):
                u[j] ^= 1; c = coll(build(t, u))
                if c < cur: cur = c; improved = True
                else: u[j] ^= 1
        if cur == 0: return "да"
    return "?"

if __name__ == "__main__":
    for mode in ("Q3", ("Q1", "AZ"), ("Q1", "KA"), ("Q2", "AZ"), ("Q2", "KA"), "Q4"):
        for sign in (1, -1):
            out = []
            for L in range(2, 15):
                res = {d: feasible(L, d, mode, sign) for d in range(L)}
                yes = [d for d, r in res.items() if r == "да"]; unk = [d for d, r in res.items() if r == "?"]
                if yes or unk: out.append(f"L={L}: да при сдвигах {yes}" + (f", не решено {unk}" if unk else ""))
            print(mode, "Виженер" if sign == 1 else "Бофор", "|", "; ".join(out) if out else "нет допустимых при L = 2..14", flush=True)
