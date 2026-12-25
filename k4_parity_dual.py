# -*- coding: utf-8 -*-
"""Двойственный закон чётности. Закон 1: чётность (буква шифра в AZ + позиция) зависит только от буквы текста.
Закон 2 (новое): чётность (буква ТЕКСТА в AZ + позиция) зависит только от буквы ШИФРА.
Вместе: h_i = (c_i - p_i - i) mod 2 постоянна на связных компонентах графа «буква текста - буква шифра».
Здесь: прямая проверка, оценка случайности совместного выполнения, тип букв."""
import random
from k4_polyphonic import CT, AZ, KA, PT
P = sorted(PT)
def law(keyf, valf):
    seen = {}; ok = bad = 0
    for i in P:
        k = keyf(i); v = valf(i) % 2
        if k in seen:
            if seen[k] == v: ok += 1
            else: bad += 1
        else: seen[k] = v
    return ok, bad, seen
ok1, bad1, f1 = law(lambda i: PT[i], lambda i: AZ.index(CT[i]) + i)
ok2, bad2, f2 = law(lambda i: CT[i], lambda i: AZ.index(PT[i]) + i)
print(f"закон 1: {ok1} из {ok1 + bad1};  закон 2: {ok2} из {ok2 + bad2}")
h = {i: (AZ.index(CT[i]) - AZ.index(PT[i]) - i) % 2 for i in P}
print("h = 0:", " ".join(f"{i + 1}:{PT[i]}>{CT[i]}" for i in P if h[i] == 0))
print("h = 1:", " ".join(f"{i + 1}:{PT[i]}>{CT[i]}" for i in P if h[i] == 1))
print("буквы шифра с h = 0:", "".join(sorted({CT[i] for i in P if h[i] == 0})), "| с h = 1:", "".join(sorted({CT[i] for i in P if h[i] == 1})))
print("буквы текста с h = 0:", "".join(sorted({PT[i] for i in P if h[i] == 0})), "| с h = 1:", "".join(sorted({PT[i] for i in P if h[i] == 1})))
# оценка случайности: перемешиваем шифртекст; считаем оба закона для 4 признаков x 2 (с позицией и без) на каждой стороне
feats = [lambda ch: AZ.index(ch) % 2, lambda ch: KA.index(ch) % 2, lambda ch: AZ.index(ch) // 13, lambda ch: KA.index(ch) // 13]
rnd = random.Random(11); N = 300000; both_this = both_any = l2_this = 0
pt = [PT[i] for i in P]
for _ in range(N):
    s = list(CT); rnd.shuffle(s)
    ct = [s[i] for i in P]
    def holds(keys, vals):
        seen = {}
        for k, v in zip(keys, vals):
            if seen.setdefault(k, v) != v: return False
        return True
    a = holds(pt, [(AZ.index(c) + i) % 2 for c, i in zip(ct, P)])
    b = holds(ct, [(AZ.index(p) + i) % 2 for p, i in zip(pt, P)])
    l2_this += b
    if a and b: both_this += 1
    anyb = False
    for fc in feats:
        for pc in (0, 1):
            if not holds(pt, [(fc(c) + pc * i) % 2 for c, i in zip(ct, P)]): continue
            for fp in feats:
                for pp in (0, 1):
                    if holds(ct, [(fp(p) + pp * i) % 2 for p, i in zip(pt, P)]): anyb = True
    both_any += anyb
print(f"перемешанный K4, {N} раз: закон 2 сам по себе - {l2_this} (1 из {N // max(1, l2_this)}); оба закона в этом виде - {both_this}; оба в любом из 64 видов - {both_any}")
