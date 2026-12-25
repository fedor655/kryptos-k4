# -*- coding: utf-8 -*-
"""Проверка «блочной» гипотезы (сетка шириной 7): модели, в которых буква шифра зависит от строки/столбца
сетки или от соседки по сетке. Запуск: python -X utf8 k4_blocks.py"""
import random, itertools
CT = ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTT"
      "MZFPKWGDKZXTJCDIGKUHUAUEKCAR")
AZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"; KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
IDX = {"AZ": {c: i for i, c in enumerate(AZ)}, "KA": {c: i for i, c in enumerate(KA)}}
ALPH = {"AZ": AZ, "KA": KA}
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
def known(ct):
    return {s + j: (ch, ct[s + j]) for s, w in CRIBS for j, ch in enumerate(w)}

# ---------- линейная совместность по модулю 26 (отдельно по модулям 2 и 13) ----------
def consistent(eqs, nvar):
    """eqs: список (dict var->coef, rhs). Совместна ли система по модулю 26."""
    for m in (2, 13):
        rows = []
        for co, rhs in eqs:
            v = [0] * (nvar + 1)
            for k, c in co.items():
                v[k] = (v[k] + c) % m
            v[nvar] = rhs % m
            rows.append(v)
        r = 0
        for col in range(nvar):
            piv = next((i for i in range(r, len(rows)) if rows[i][col]), None)
            if piv is None:
                continue
            rows[r], rows[piv] = rows[piv], rows[r]
            inv = pow(rows[r][col], -1, m)
            rows[r] = [(x * inv) % m for x in rows[r]]
            for i in range(len(rows)):
                if i != r and rows[i][col]:
                    f = rows[i][col]
                    rows[i] = [(x - f * y) % m for x, y in zip(rows[i], rows[r])]
            r += 1
        if any(all(x == 0 for x in row[:nvar]) and row[nvar] for row in rows):
            return False
    return True

def additive_hidden(ct, w, side, num):
    """side='P': idx_num(c) = tau(p) + C[col] + R[row];  side='C': sigma(c) = idx_num(p) + C[col] + R[row]."""
    kn = known(ct); var = {}
    def v(name):
        return var.setdefault(name, len(var))
    eqs = []
    for i, (p, c) in kn.items():
        r, col = divmod(i, w)
        if side == "P":
            eqs.append(({v(("t", p)): 1, v(("C", col)): 1, v(("R", r)): 1}, IDX[num][c]))
        else:
            eqs.append(({v(("s", c)): 1, v(("C", col)): -1, v(("R", r)): -1}, IDX[num][p]))
    return consistent(eqs, len(var))

def test_A():
    print("A. Сетка ширины w: сдвиг = ключ строки + ключ столбца, ОДИН скрытый алфавит (с любой стороны)")
    rnd = random.Random(1)
    for side, num in itertools.product("PC", ("AZ", "KA")):
        ok = [w for w in range(2, 49) if additive_hidden(CT, w, side, num)]
        # случайный уровень: доля перемешанных шифртекстов, совместных при той же ширине
        base = {}
        for w in ok[:6]:
            hits = 0
            for _ in range(100):
                s = list(CT); rnd.shuffle(s)
                hits += additive_hidden("".join(s), w, side, num)
            base[w] = hits
        lab = "скрыт алфавит открытого текста" if side == "P" else "скрыт алфавит шифра"
        print(f"  {lab}, второй {num}: совместные ширины {ok}; у случайных (из 100): {base}")

# ---------- B: сдвиг по строкам, затем произвольные алфавиты столбцов ----------
def row_then_col(ct, w, num, sign):
    """c = H_col( y ), y = idx(p)+R_row (sign=+1) или R_row-idx(p) (sign=-1); H_col — произвольные подстановки.
    Возвращает список решений (dict row->R) с точностью до общего сдвига, либо None если строк-компонент > 1."""
    kn = known(ct); A = IDX[num]
    rows = sorted({i // w for i in kn})
    par = {r: r for r in rows}; off = {r: 0 for r in rows}      # R[r] = R[root] + off[r]
    def find(r):
        if par[r] == r:
            return r, 0
        root, o = find(par[r])
        par[r] = root; off[r] = (off[r] + o) % 26
        return root, off[r]
    cells = {}
    for i, (p, c) in kn.items():
        cells.setdefault((i % w, c), []).append((i // w, A[p]))
    for lst in cells.values():
        r0, a0 = lst[0]
        for r1, a1 in lst[1:]:
            # sign*a0 + R0 = sign*a1 + R1  ->  R1 - R0 = sign*(a0 - a1)
            d = (sign * (a0 - a1)) % 26
            (g0, o0), (g1, o1) = find(r0), find(r1)
            if g0 == g1:
                if (o1 - o0) % 26 != d:
                    return []
            else:
                par[g1] = g0; off[g1] = (o0 + d - o1) % 26
    comps = {}
    for r in rows:
        g, o = find(r); comps.setdefault(g, []).append((r, o))
    if len(comps) > 3:
        return None
    roots = list(comps)
    sols = []
    for extra in itertools.product(range(26), repeat=len(roots) - 1):
        R = {}
        for g, e in zip(roots, (0,) + extra):
            for r, o in comps[g]:
                R[r] = (o + e) % 26
        seen = {}; good = True
        for i, (p, c) in kn.items():
            y = (sign * A[p] + R[i // w]) % 26
            key = (i % w, y)
            if seen.setdefault(key, c) != c:
                good = False; break
        if good:
            # разные y в одном столбце -> разные c
            inv = {}
            for i, (p, c) in kn.items():
                y = (sign * A[p] + R[i // w]) % 26
                if inv.setdefault((i % w, c), y) != y:
                    good = False; break
        if good:
            sols.append(R)
    return sols

def structured_second(ct, w, num, sign, R, num2, sign2):
    """Есть ли общий сдвиг t, при котором вторая ступень — простой сдвиг столбца в алфавите num2."""
    kn = known(ct); A = IDX[num]; B = IDX[num2]; out = []
    for t in range(26):
        col = {}; good = True
        for i, (p, c) in kn.items():
            y = ALPH[num][(sign * A[p] + R[i // w] + t) % 26]
            k = (B[c] - sign2 * B[y]) % 26
            if col.setdefault(i % w, k) != k:
                good = False; break
        if good:
            out.append(t)
    return out

def test_B():
    print("B. Сначала сдвиг строки (ключ по строкам), затем алфавиты столбцов")
    for num, sign in itertools.product(("AZ", "KA"), (1, -1)):
        line = []
        for w in range(2, 21):
            sols = row_then_col(CT, w, num, sign)
            if sols is None:
                line.append(f"{w}:мало связей"); continue
            if not sols:
                continue
            hit = []
            for R in sols:
                for num2, sign2 in itertools.product(("AZ", "KA"), (1, -1)):
                    if structured_second(CT, w, num, sign, R, num2, sign2):
                        hit.append((num2, sign2))
            line.append(f"{w}:{len(sols)} реш., простой сдвиг столбца: {'ДА ' + str(hit) if hit else 'нет'}")
        print(f"  строка: {num}, {'p+R' if sign == 1 else 'R-p'} -> ширины с произвольными алфавитами столбцов: {line}")

# ---------- C: «серийные» шифры по вертикальным парам (период L) ----------
def slidefair(t, b, k, typ, num):
    A = IDX[num]; L = ALPH[num]; a, bb = A[t], A[b]
    if typ == "vig":   col = (bb - k) % 26; under = (a + k) % 26
    elif typ == "var": col = (bb + k) % 26; under = (a - k) % 26
    else:              col = (k - bb) % 26; under = (k - a) % 26
    if col == a:
        return L[(a + 1) % 26], L[(bb + 1) % 26]
    return L[col], L[under]

def portax(t, b, s, variant):
    t, b = AZ.index(t), AZ.index(b); pi = b % 2
    if variant == "X":      # сдвигаются нижние алфавиты
        ct_, rt = t % 13, t // 13; cb = (b // 2 - s) % 13
        if ct_ == cb:
            return AZ[ct_ + 13 * (1 - rt)], AZ[b ^ 1]
        return AZ[cb + 13 * rt], AZ[2 * ((ct_ + s) % 13) + pi]
    else:                   # сдвигается алфавит N-Z
        if t < 13: ct_, rt = t, 0
        else:      ct_, rt = (t - 13 - s) % 13, 1
        cb = b // 2
        if ct_ == cb:
            top = 13 + ((ct_ + s) % 13) if rt == 0 else ct_
            return AZ[top], AZ[b ^ 1]
        top = cb if rt == 0 else 13 + ((cb + s) % 13)
        return AZ[top], AZ[2 * ct_ + pi]

def seriated(ct, L, phase, enc, nkeys, swap=False):
    """Пары (i, i+L) внутри блоков по 2L, начиная с позиции phase*L. enc(t,b,k)->(c1,c2). True если каждый столбец имеет ключ."""
    kn = known(ct); n = len(ct)
    for col in range(L):
        okkeys = set(range(nkeys))
        i = col + phase * L
        while i + L < n and okkeys:
            pt, pb = kn.get(i), kn.get(i + L)
            if pt or pb:
                good = set()
                for k in okkeys:
                    # перебор неизвестной буквы пары
                    tops = [pt[0]] if pt else AZ
                    bots = [pb[0]] if pb else AZ
                    hit = False
                    for t in tops:
                        for b in bots:
                            c1, c2 = enc(t, b, k)
                            if swap: c1, c2 = c2, c1
                            if c1 == ct[i] and c2 == ct[i + L]:
                                hit = True; break
                        if hit: break
                    if hit: good.add(k)
                okkeys = good
            i += 2 * L
        if not okkeys:
            return False
    return True

def test_C():
    print("C. «Серийные» шифры по вертикальным парам (буквы i и i+L шифруются вместе), L = 2..20, обе фазы")
    fams = []
    for typ in ("vig", "var", "beau"):
        for num in ("AZ", "KA"):
            for swap in (False, True):
                fams.append((f"Slidefair-{typ}-{num}{'-обр' if swap else ''}",
                             (lambda t, b, k, typ=typ, num=num: slidefair(t, b, k, typ, num)), 26, swap))
    for v in "XY":
        fams.append((f"Portax-{v}", (lambda t, b, k, v=v: portax(t, b, k, v)), 13, False))
    rnd = random.Random(2)
    for name, enc, nk, swap in fams:
        ok = [(L, ph) for L in range(2, 21) for ph in (0, 1) if seriated(CT, L, ph, enc, nk, swap)]
        print(f"  {name}: совместные (L, фаза): {ok}")
    # контроль: Portax-X с периодом 7 на подложенном тексте
    pt = ("THISISACONTROLTEXTFORPEASTNORTHEASTANDSOMEMOREWORDSTOFILLUPTHEBERLINCLOCKLINEWITHLETTERSUNTILTHEENDX")[:97]
    pt = pt[:21] + "EASTNORTHEAST" + pt[34:63] + "BERLINCLOCK" + pt[74:]
    key = [3, 7, 1, 12, 5, 0, 9]; out = list(pt)
    for col in range(7):
        i = col
        while i + 7 < 97:
            out[i], out[i + 7] = portax(pt[i], pt[i + 7], key[col], "X"); i += 14
    print("  контроль (подложен Portax-X, L=7):", seriated("".join(out), 7, 0, (lambda t, b, k: portax(t, b, k, "X")), 13))

# ---------- D: линейная зависимость от соседки по сетке, свои коэффициенты в каждом столбце ----------
def test_D():
    print("D. Ширина 7: c = a*p + b*сосед + d (mod 26) со своими (a, b, d) в каждом столбце")
    rnd = random.Random(3)
    def count(ct, num, delta):
        kn = known(ct); A = IDX[num]; res = []
        for col in range(7):
            data = [(A[kn[i][0]], A[kn[i + delta][0]], A[kn[i][1]]) for i in kn if i % 7 == col and (i + delta) in kn]
            if len(data) < 4:
                res.append(None); continue
            n = sum(1 for a in (1, 3, 5, 7, 9, 11, 15, 17, 19, 21, 23, 25) for b in range(26)
                    if len({(c - a * p - b * q) % 26 for p, q, c in data}) == 1)
            res.append(n)
        return res
    for num in ("AZ", "KA"):
        for name, delta in (("слева", -1), ("справа", 1), ("сверху", -7), ("снизу", 7)):
            res = count(CT, num, delta)
            tested = [x for x in res if x is not None]
            if not tested:
                print(f"  {num}, сосед {name}: проверяемых столбцов нет"); continue
            base = 0
            for _ in range(200):
                s = list(CT); rnd.shuffle(s)
                base += sum(1 for x in count("".join(s), num, delta) if x)
            print(f"  {num}, сосед {name}: решений по столбцам {res}; у случайных в среднем {base/200:.2f} столбца с решением")

if __name__ == "__main__":
    test_A(); test_B(); test_C(); test_D()
