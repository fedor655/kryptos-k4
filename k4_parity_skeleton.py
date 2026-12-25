# -*- coding: utf-8 -*-
"""Скелет открытого текста K4 из двойного закона чётности.

Гипотеза (a=3): буквы текста {A,B,C,H,K,R} шифруются только в {K,L,M,N,P,+1 чётная},
остальные 20 букв - в остальные 20. Внутри типа Y: c-p = i (mod 2), внутри X: c-p = i+1.
Тогда каждая позиция K4 попадает в одну из 4 клеток:
  0 = Y чётные {A,C,K}, 1 = Y нечётные {B,H,R},
  2 = X чётные {E,G,I,M,O,Q,S,U,W,Y}, 3 = X нечётные {D,F,J,L,N,P,T,V,X,Z}.
Проверка: похожа ли последовательность клеток на английский текст (марковская модель
клеток против независимых клеток), с контролями.

Запуск: python -I k4_parity_skeleton.py <путь к text8>
Файл корпуса - недоверенные данные: читаем только буквы a-z.
"""
import sys, math, random

CT = "OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTTMZFPKWGDKZXTJCDIGKUHUAUEKCAR"
CRIBS = {21: "EASTNORTHEAST", 63: "BERLINCLOCK"}          # 0-based начало
PT = {}
for s, w in CRIBS.items():
    for j, ch in enumerate(w):
        PT[s + j] = ch
AZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
YP = set("ABCHKR")


def pcell(ch):
    x = AZ.index(ch)
    return (0 if ch in YP else 2) + (x & 1)


def k4_cells(ct, extra):
    ycip = set("KLMNP") | {extra}
    out = []
    for i0, ch in enumerate(ct):
        i = i0 + 1
        c2 = AZ.index(ch) & 1
        if ch in ycip:
            out.append((c2 + i) & 1)
        else:
            out.append(2 + ((c2 + i + 1) & 1))
    return out


def main():
    path = sys.argv[1]
    N = 5_000_000
    with open(path, "rb") as f:
        raw = f.read(N)
    letters = [b - 97 for b in raw if 97 <= b <= 122]
    cellmap = [pcell(ch) for ch in AZ]
    seq = [cellmap[x] for x in letters]
    n = len(seq)
    split = int(n * 0.9)
    train, test = seq[:split], seq[split:]
    print("букв в корпусе:", n)

    uni = [0] * 4
    for c in train:
        uni[c] += 1
    tot = sum(uni)
    puni = [u / tot for u in uni]
    print("доли клеток в английском:", [round(p, 3) for p in puni])
    Hiid = -sum(p * math.log2(p) for p in puni)
    print("энтропия независимых клеток: %.3f бит/букву" % Hiid)

    K = 7
    # счётчики для всех порядков 0..K (интерполяция с откатом)
    counts = [dict() for _ in range(K + 1)]
    mods = [4 ** (k + 1) for k in range(K + 1)]
    full = 0
    big = 4 ** (K + 1)
    for pos_i, c in enumerate(train):
        full = (full * 4 + c) % big
        if pos_i < K:
            continue
        for k in range(K + 1):
            d = counts[k]
            key = full % mods[k]
            d[key] = d.get(key, 0) + 1
    ctxtot = [dict() for _ in range(K + 1)]
    for k in range(K + 1):
        d = ctxtot[k]
        for key, v in counts[k].items():
            d[key >> 2] = d.get(key >> 2, 0) + v

    def prob(hist, c, order):
        p = puni[c]
        for k in range(1, order + 1):
            if len(hist) < k:
                break
            ctx = 0
            for h in hist[len(hist) - k:]:
                ctx = ctx * 4 + h
            t = ctxtot[k].get(ctx, 0)
            if t == 0:
                break
            v = counts[k].get(ctx * 4 + c, 0)
            lam = t / (t + 8.0)
            p = lam * v / t + (1 - lam) * p
        return p

    def llr(cells, order):
        s = 0.0
        for i, c in enumerate(cells):
            s += math.log2(prob(cells[max(0, i - order):i], c, order)) - math.log2(puni[c])
        return s

    # энтропия марковской модели на отложенной части
    for order in (3, 5, 7):
        m = 200_000
        s = 0.0
        for i in range(order, m):
            s += -math.log2(prob(test[i - order:i], test[i], order))
        print("порядок %d: %.3f бит/букву на отложенном тексте" % (order, s / (m - order)))

    ORDER = 7
    rnd = random.Random(1)
    # положительный контроль: настоящие английские отрывки по 97 букв
    pos = []
    for _ in range(3000):
        a = rnd.randrange(0, len(test) - 97)
        pos.append(llr(test[a:a + 97], ORDER))
    pos.sort()
    print("английские отрывки (97 букв): медиана %.1f, 5%% %.1f, 95%% %.1f бит" %
          (pos[len(pos) // 2], pos[len(pos) // 20], pos[-len(pos) // 20]))

    free = [i for i in range(97) if i not in PT]
    print()
    for extra in "OACEIUW":
        cells = k4_cells(CT, extra)
        bad = [i + 1 for i in PT if cells[i] != pcell(PT[i])]
        val = llr(cells, ORDER)
        # нулевой контроль: перемешать буквы шифртекста вне подсказок
        null = []
        for _ in range(3000 if extra == "O" else 600):
            perm = free[:]
            rnd.shuffle(perm)
            ct = list(CT)
            for a, b in zip(free, perm):
                ct[a] = CT[b]
            null.append(llr(k4_cells(ct, extra), ORDER))
        null.sort()
        better = sum(1 for x in null if x >= val)
        cnt = [cells.count(k) for k in range(4)]
        print("доп. буква %s: несовпадений на подсказках %d; клетки %s; LLR %.1f бит; "
              "перемешанные: медиана %.1f, 95%% %.1f; доля не хуже %.4f" %
              (extra, len(bad), cnt, val, null[len(null) // 2], null[-len(null) // 20],
               better / len(null)))
        if extra == "O":
            print("  скелет:", "".join(str(c) for c in cells))


if __name__ == "__main__":
    main()
