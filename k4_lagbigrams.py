# -*- coding: utf-8 -*-
"""Повторяющиеся «вертикальные биграммы» (c_i, c_{i+L}) для всех L — наблюдение Бина (2021) для L = 21."""
import random
from collections import defaultdict
CT = ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTT"
      "MZFPKWGDKZXTJCDIGKUHUAUEKCAR")
def rep(ct, L):
    d = defaultdict(list)
    for i in range(len(ct) - L):
        d[ct[i] + ct[i + L]].append(i)
    return {k: v for k, v in d.items() if len(v) > 1}
def score(ct, L):               # число различных повторяющихся биграмм (счёт Бина)
    return len(rep(ct, L))
rnd = random.Random(21); N = 4000
shuf = []
for _ in range(N):
    s = list(CT); rnd.shuffle(s); shuf.append("".join(s))
print("L: повторяющихся биграмм | среднее у перемешанных | доля перемешанных не хуже")
best = []
for L in range(1, 49):
    k = score(CT, L)
    vals = [score(s, L) for s in shuf]
    p = sum(v >= k for v in vals) / N
    best.append((p, L, k))
    flag = "  <<<" if p < 0.01 else ""
    print(f"{L:2d}: {k:2d} | {sum(vals)/N:4.1f} | {p:.4f}{flag}")
# поправка на выбор лучшего из 48 расстояний
mins = 0
pm = min(b[0] for b in best)
kk = {L: score(CT, L) for L in range(1, 49)}
import bisect
# эмпирические распределения по каждому L
dist = {L: sorted(score(s, L) for s in shuf[:1500]) for L in range(1, 49)}
def pval(L, k):
    a = dist[L]; return (len(a) - bisect.bisect_left(a, k)) / len(a)
cnt = 0; M = 1500
for t in range(M):
    s = list(CT); rnd.shuffle(s); s = "".join(s)
    if min(pval(L, score(s, L)) for L in range(1, 49)) <= pm + 1e-12:
        cnt += 1
print(f"лучшее p = {pm:.4f}; у перемешанных лучшее из 48 расстояний не хуже в {cnt}/{M} случаев")
print("\nПовторы при L = 21 (позиции с 1):")
for k, v in sorted(rep(CT, 21).items(), key=lambda x: x[1]):
    print("  ", k, [i + 1 for i in v], "разности:", [v[j] - v[0] for j in range(1, len(v))],
          "столбцы по mod 7:", [i % 7 + 1 for i in v])
print("\nПовторы при L = 7:")
for k, v in sorted(rep(CT, 7).items(), key=lambda x: x[1]):
    print("  ", k, [i + 1 for i in v], "столбцы:", [i % 7 + 1 for i in v])
