# -*- coding: utf-8 -*-
"""Цифровой ключ (сдвиги 0..9, не обязательно периодический) на алфавите с ключевым словом.
Для каждого слова строится алфавит (слово + остаток по порядку / в обратном порядке); считается, сколько из 24 пар
подсказок имеют сдвиг из множества D. Случайный алфавит: 24*|D|/26 в среднем; все 24 - вероятность (|D|/26)^24."""
import json, sys, random
from k4_polyphonic import CT, AZ, KA, PT
POSN = sorted(PT); PAIRS = [(PT[i], CT[i]) for i in POSN]
W = json.load(open("words_text8.json", encoding="utf-8"))
words = [w.upper() for w in (W["words"] if isinstance(W, dict) else W)]
words = [w for w in words if w.isalpha() and 3 <= len(w) <= 20]
import io, contextlib
extra = ["KRYPTOS", "PALIMPSEST", "ABSCISSA", "BERLIN", "CLOCK", "BERLINCLOCK", "WELTZEITUHR", "SHADOW", "IQLUSION", "ILLUSION",
         "SANBORN", "SCHEIDT", "LANGLEY", "WEBSTER", "EGYPT", "CARTER", "TUTANKHAMUN", "NORTHEAST", "EASTNORTHEAST", "MENGENLEHREUHR"]
words = list(dict.fromkeys(extra + words))
def mixed(word, rev=False, base=AZ):
    seen = []; 
    for ch in word:
        if ch not in seen: seen.append(ch)
    rest = [c for c in (base[::-1] if rev else base) if c not in seen]
    return "".join(seen + rest)
SETS = {"0..9": set(range(10)), "-9..0": set((-d) % 26 for d in range(10)), "|d|<=4": set(d % 26 for d in range(-4, 5)), "0..5": set(range(6)), "-5..0": set((-d) % 26 for d in range(6))}
def shifts(Mp, Mc):
    ip = {c: i for i, c in enumerate(Mp)}; ic = {c: i for i, c in enumerate(Mc)}
    return [(ic[c] - ip[p]) % 26 for p, c in PAIRS]
best = {}; hist = {}
def consider(tag, word, sh):
    for name, D in SETS.items():
        m = sum(1 for d in sh if d in D)
        key = (tag, name)
        if m > best.get(key, (0,))[0]: best[key] = (m, word, sh)
n = 0
for w in words:
    for rev in (False, True):
        M = mixed(w, rev); n += 1
        consider("Q3 (оба в M)", w + ("/обр" if rev else ""), shifts(M, M))
        consider("Q1 (текст в M, шифр AZ)", w + ("/обр" if rev else ""), shifts(M, AZ))
        consider("Q2 (текст AZ, шифр в M)", w + ("/обр" if rev else ""), shifts(AZ, M))
        consider("текст в M, шифр KA", w + ("/обр" if rev else ""), shifts(M, KA))
        consider("текст KA, шифр в M", w + ("/обр" if rev else ""), shifts(KA, M))
print("алфавитов:", n)
for key in sorted(best):
    m, w, sh = best[key]
    print(f"{key[0]:28s} D={key[1]:7s} лучшее {m}/24  слово {w}  сдвиги {sh}")
# контроль уровня случайности: случайные алфавиты
random.seed(1); rb = {name: 0 for name in SETS}
for _ in range(200000):
    L = list(AZ); random.shuffle(L); M = "".join(L); sh = shifts(M, M)
    for name, D in SETS.items():
        m = sum(1 for d in sh if d in D); rb[name] = max(rb[name], m)
print("лучшее у 200 тыс. СЛУЧАЙНЫХ алфавитов (Q3):", rb)
