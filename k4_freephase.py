# -*- coding: utf-8 -*-
"""Гипотеза: шифрование шло в порядке ОТКРЫТОГО текста, а потом блоки (полосы) переставили, либо между подсказками
пропущена/вставлена буква (как пропущенная S в K2). Тогда фаза ключа у второй подсказки неизвестна.
Тест 1: периодический ключ, 12 стандартных таблиц, период 2..22, любой сдвиг фазы второй подсказки.
Тест 2: то же с ПРОИЗВОЛЬНЫМИ алфавитами (в одном классе: одна буква -> одна буква, разные -> разные).
Тест 3: как тест 1, но независимая фаза у каждой строки сетки шириной 7 (четыре куска подсказок)."""
import itertools, random
from k4_polyphonic import CT, ALPH, POS, PT

C1 = list(range(21, 34)); C2 = list(range(63, 74))

def keyvals(ct):
    out = {}
    for typ, pa, ca in itertools.product(("vig", "beau", "var"), ("AZ", "KA"), ("AZ", "KA")):
        P, C = ALPH[pa], ALPH[ca]
        f = {"vig": lambda c, p: (c - p) % 26, "beau": lambda c, p: (c + p) % 26, "var": lambda c, p: (p - c) % 26}[typ]
        out[(typ, pa, ca)] = {i: f(C.index(ct[i]), P.index(PT[i])) for i in POS}
    return out

def test1(ct, maxL=22, minred=4):
    hits = []
    for tab, kv in keyvals(ct).items():
        for L in range(2, maxL + 1):
            for d in range(L):
                slot = {}; ok = True
                for i in C1 + C2:
                    r = (i + (d if i >= 63 else 0)) % L
                    if slot.setdefault(r, kv[i]) != kv[i]: ok = False; break
                if ok:
                    red = 24 - len(slot)
                    if red >= minred: hits.append((tab, L, d, red))
    return hits

def test2(ct, maxL=26):
    res = {}
    for L in range(2, maxL + 1):
        good = []
        for d in range(L):
            cls = {}
            for i in C1 + C2: cls.setdefault((i + (d if i >= 63 else 0)) % L, []).append(i)
            ok = True
            for g in cls.values():
                for a, b in itertools.combinations(g, 2):
                    if (PT[a] == PT[b]) != (ct[a] == ct[b]): ok = False
            if ok: good.append((d, 24 - len(cls)))
        res[L] = good
    return res

def test3(ct, maxL=19, minred=5):
    pieces = [list(range(21, 28)), list(range(28, 34)), list(range(63, 70)), list(range(70, 74))]
    hits = []
    for tab, kv in keyvals(ct).items():
        for L in range(2, maxL + 1):
            # кусок 0 задаёт фазу; остальные три - свободные сдвиги
            base = {}; ok = True
            for i in pieces[0]:
                if base.setdefault(i % L, kv[i]) != kv[i]: ok = False
            if not ok: continue
            def extend(slot, k):
                if k == 4:
                    red = 24 - len(slot)
                    if red >= minred: hits.append((tab, L, red))
                    return
                for d in range(L):
                    s2 = dict(slot); good = True
                    for i in pieces[k]:
                        if s2.setdefault((i + d) % L, kv[i]) != kv[i]: good = False; break
                    if good: extend(s2, k + 1)
            extend(base, 1)
    return hits

if __name__ == "__main__":
    h1 = test1(CT); print("тест 1 (стандартные таблицы, свободная фаза второй подсказки, >= 4 проверок): совместимых", len(h1)); [print("  ", x) for x in h1[:20]]
    r2 = test2(CT)
    print("тест 2 (любые алфавиты): периоды, где есть хоть один допустимый сдвиг фазы:")
    for L, good in r2.items():
        if good: print(f"   период {L}: сдвиги (сдвиг, избыточных проверок) {good}")
    h3 = test3(CT); print("тест 3 (ширина 7, свободная фаза у каждого из 4 кусков, >= 5 проверок): совместимых", len(h3)); [print("  ", x) for x in h3[:20]]
    rnd = random.Random(3); a = b = 0; per = {}
    for _ in range(20):
        s = list(CT); rnd.shuffle(s); s = "".join(s)
        a += len(test1(s)); b += len(test3(s))
        for L, good in test2(s).items():
            if good and L <= 12: per[L] = per.get(L, 0) + 1
    print("20 перемешанных шифртекстов: тест 1 -", a, "| тест 3 -", b, "| тест 2, число текстов с допустимым периодом <= 12:", sorted(per.items()))
