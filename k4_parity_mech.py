# -*- coding: utf-8 -*-
"""Механизмы, которые ВЫНУЖДАЮТ закон чётности (чётность буквы шифра в AZ + чётность позиции = функция буквы текста).
1) Таблица 13 x 2: буква шифра = (строка 0..12, столбец 0/1); столбец чередуется, строка = строка буквы текста + ключ (mod 13),
   ключ периодический (+ прогрессия). Три способа нумеровать строки. Расклад букв текста по таблице произвольный.
2) «Строка» буквы шифра определяется буквой текста на расстоянии s (разнесённые потоки).
3) c = s(p) + k_i в AZ, ключ - линейная комбинация простых функций позиции (сетка: строка, столбец, их произведение и квадраты;
   «змейка»; суммы цифр по основаниям 2..12; многочлены) с неизвестными коэффициентами: точное решение линейной системы."""
from k4_polyphonic import CT, AZ, PT
P = sorted(PT)                                   # позиции с нуля
first = {}; pairs = []
for i in P:
    if PT[i] in first: pairs.append((first[PT[i]], i))
    else: first[PT[i]] = i
cz = [AZ.index(ch) for ch in CT]
def solve_mod(rows, rhs, q):
    """совместна ли система rows * x = rhs (mod q), q простое; возвращает (совместна, ранг)"""
    M = [r[:] + [b] for r, b in zip(rows, rhs)]; n = len(rows[0]) if rows else 0; rank = 0
    for col in range(n):
        piv = next((r for r in range(rank, len(M)) if M[r][col] % q), None)
        if piv is None: continue
        M[rank], M[piv] = M[piv], M[rank]; inv = pow(M[rank][col], -1, q); M[rank] = [(v * inv) % q for v in M[rank]]
        for r in range(len(M)):
            if r != rank and M[r][col] % q:
                f = M[r][col]; M[r] = [(a - f * b) % q for a, b in zip(M[r], M[rank])]
        rank += 1
    ok = all(any(v % q for v in r[:n]) or r[n] % q == 0 for r in M)
    return ok, rank
# ---------- 1
digs = {"пары AB,CD,…": lambda c, i: c // 2, "пары ZA,BC,…": lambda c, i: ((c + 1) % 26) // 2, "остаток по 13": lambda c, i: c % 13}
print("1) таблица 13 x 2, ключ на строках с периодом L (и прогрессией d): совместные случаи с числом проверок >= 2")
found1 = 0
for dn, D in digs.items():
    for d in range(13):
        for L in range(1, 49):
            rows = []; rhs = []
            for a, b in pairs:
                r = [0] * L; r[b % L] += 1; r[a % L] -= 1
                rows.append(r); rhs.append((D(cz[b], b) - D(cz[a], a) - d * (b - a)) % 13)
            ok, rank = solve_mod(rows, rhs, 13); checks = len(pairs) - rank
            if ok and checks >= 2: found1 += 1; print(f"    {dn}, d = {d}, L = {L}: проверок {checks}")
print("    найдено:", found1)
# ---------- 2
print("2) строка буквы шифра как функция буквы текста на расстоянии s: число противоречий")
for dn, D in digs.items():
    out = []
    for s in range(-10, 11):
        m = {}; bad = tot = 0
        for i in P:
            j = i + s
            if j in PT:
                tot += 1; v = D(cz[i], i)
                if m.setdefault(PT[j], v) != v: bad += 1
        out.append(f"{s}:{bad}/{tot}")
    print("   ", dn, " ".join(out))
# ---------- 3
def test_basis(funcs):
    """k_i = sum theta_j * funcs[j](i); уравнения на разности ключа по 11 парам; совместность по модулям 2 и 13"""
    rows = [[(g(b) - g(a)) for g in funcs] for a, b in pairs]; rhs = [cz[b] - cz[a] for a, b in pairs]
    ok2, r2 = solve_mod([[v % 2 for v in r] for r in rows], [v % 2 for v in rhs], 2)
    if not ok2: return False, 0
    ok13, r13 = solve_mod([[v % 13 for v in r] for r in rows], [v % 13 for v in rhs], 13)
    return ok13, len(pairs) - r13
print("3) ключ = комбинация функций позиции (коэффициенты любые): совместные случаи")
found3 = []
def digsum(n, b):
    s = 0
    while n: s += n % b; n //= b
    return s
for W in range(2, 98):
    for ph in range(W):
        r = lambda i: (i + ph) // W; c = lambda i: (i + ph) % W
        sn = lambda i: c(i) if r(i) % 2 == 0 else W - 1 - c(i)
        fams = {"строка, столбец, строка*столбец": [r, c, lambda i: r(i) * c(i)],
                "позиция, строка*столбец": [lambda i: i, lambda i: r(i) * c(i)],
                "строка, столбец, произведение, квадраты": [r, c, lambda i: r(i) * c(i), lambda i: r(i) ** 2, lambda i: c(i) ** 2],
                "змейка и строка": [sn, r], "змейка, строка, змейка*строка": [sn, r, lambda i: sn(i) * r(i)]}
        for fn, fs in fams.items():
            ok, chk = test_basis(fs)
            if ok and chk >= 3: found3.append((fn, W, ph, chk))
for b in range(2, 13):
    for ph in range(0, 400):
        for fn, fs in {"позиция и сумма цифр": [lambda i: i, lambda i: digsum(i + ph, b)],
                       "сумма цифр, сумма цифр удвоенного, позиция": [lambda i: i, lambda i: digsum(i + ph, b), lambda i: digsum(2 * (i + ph), b)]}.items():
            ok, chk = test_basis(fs)
            if ok and chk >= 3: found3.append((fn + f" по основанию {b}", ph, chk))
for deg in range(1, 7):
    for ph in (0, 1):
        ok, chk = test_basis([(lambda i, e=e: (i + ph) ** e) for e in range(1, deg + 1)])
        if ok and chk >= 3: found3.append((f"многочлен степени {deg}", ph, chk))
print("    найдено:", len(found3))
for f in found3[:20]: print("    ", f)
