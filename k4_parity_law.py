# -*- coding: utf-8 -*-
"""Наблюдение (kryptosbot.com, проверяю сам): на подсказках чётность (номер буквы шифра в AZ + номер позиции) зависит только
от буквы открытого текста. Здесь: 1) прямая проверка; 2) честная оценка случайности с поправкой на перебор признаков;
3) какие ещё двоичные признаки буквы шифра дают то же."""
import random, itertools
from k4_polyphonic import CT, AZ, KA, POS, PT
P = sorted(PT)
def checks(feat, posterm):
    """число независимых проверок и число согласий: признак(буква шифра, позиция) должен зависеть только от буквы текста"""
    seen = {}; ok = bad = 0
    for i in P:
        v = (feat(CT[i]) + posterm(i)) % 2
        if PT[i] in seen:
            if seen[PT[i]] == v: ok += 1
            else: bad += 1
        else: seen[PT[i]] = v
    return ok, bad, seen
feats = {"чётность в AZ": lambda ch: AZ.index(ch) % 2, "чётность в KA": lambda ch: KA.index(ch) % 2,
         "половина AZ": lambda ch: AZ.index(ch) // 13, "половина KA": lambda ch: KA.index(ch) // 13}
posts = {"без позиции": lambda i: 0, "+ позиция": lambda i: i % 2}
for fn, f in feats.items():
    for pn, g in posts.items():
        ok, bad, seen = checks(f, g)
        print(f"{fn:15s} {pn:12s}: согласий {ok} из {ok + bad}")
ok, bad, seen = checks(feats["чётность в AZ"], posts["+ позиция"])
print("классы букв текста:", "".join(sorted(k for k, v in seen.items() if v == 1)), "|", "".join(sorted(k for k, v in seen.items() if v == 0)), "(позиции с нуля)")
# оценка случайности: перемешиваем шифртекст, считаем долю случаев, когда ХОТЯ БЫ ОДИН из 8 признаков даёт 11 из 11
rnd = random.Random(1); N = 200000; hit1 = hitany = 0
ctl = list(CT)
fa = [[f(ch) for ch in AZ] for f in feats.values()]
pairs = []
first = {}
for i in P:
    if PT[i] in first: pairs.append((first[PT[i]], i))
    else: first[PT[i]] = i
for _ in range(N):
    rnd.shuffle(ctl); idx = [ord(ch) - 65 for ch in ctl]; anyh = False
    for fi, tab in enumerate(fa):
        for pt in (0, 1):
            if all((tab[idx[a]] + pt * a) % 2 == (tab[idx[b]] + pt * b) % 2 for a, b in pairs):
                anyh = True
                if fi == 0 and pt == 1: hit1 += 1
    hitany += anyh
print(f"перемешанный K4, {N} раз: именно этот признак - {hit1} (1 из {N // max(hit1, 1)}); хотя бы один из 8 - {hitany} (1 из {N // max(hitany, 1)})")
# весь шифртекст: последовательность признака
b = [(AZ.index(CT[i]) + i) % 2 for i in range(97)]
print("признак по всему K4:", "".join(map(str, b)), "| единиц", sum(b))
