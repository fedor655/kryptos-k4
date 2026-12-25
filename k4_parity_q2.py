# -*- coding: utf-8 -*-
"""Толкование двойного закона чётности: текст в стандартном алфавите, шифр в алфавите N по ключевому слову,
N(c_i) = AZ(p_i) + k_i, чётность k_i чередуется с позицией. Ищем слова, у которых чётность номеров 14 букв шифра
совпадает с требуемой, и смотрим получившийся ключ на подсказках."""
import json, collections
from k4_polyphonic import CT, AZ, KA, PT
P = sorted(PT)
need = {}
for i in P: need[CT[i]] = (AZ.index(PT[i]) + i) % 2
words = json.load(open("words_text8.json", encoding="utf-8"))["words"]
extra = [w.strip().upper() for w in open("vocab_surface.txt", encoding="utf-8").read().split() if w.strip().isalpha()]
def alph(w, rev):
    k = "".join(dict.fromkeys(w)); rest = [ch for ch in (AZ[::-1] if rev else AZ) if ch not in k]
    return k + "".join(rest)
seen = {}; 
for w in list(words) + extra:
    W = w.upper()
    if not W.isalpha() or len(W) < 2: continue
    for rev in (False, True):
        a = alph(W, rev)
        if a not in seen: seen[a] = (words.get(w, words.get(w.lower(), 0)), W + ("/обр" if rev else ""))
hits = []
for a, (fr, nm) in seen.items():
    par = {(a.index(ch) + need[ch]) % 2 for ch in need}
    if len(par) != 1: continue
    key = [(a.index(CT[i]) - AZ.index(PT[i])) % 26 for i in P]
    # размах ключа по кругу: наименьшая дуга, покрывающая все значения
    vals = sorted(set(key)); gaps = [(vals[(j + 1) % len(vals)] - vals[j]) % 26 for j in range(len(vals))]
    span = 26 - max(gaps) if len(vals) > 1 else 0
    hits.append((span, len(vals), -fr, nm, a, key))
hits.sort()
print(f"алфавитов: {len(seen)}; с нужной чётностью на 14 буквах шифра: {len(hits)}")
print("распределение размаха ключа:", sorted(collections.Counter(h[0] for h in hits).items()))
for span, nv, fr, nm, a, key in hits[:25]:
    print(f"  размах {span:2d}, разных значений {nv:2d}  {nm:18s} {a}  ключ: {' '.join(map(str, key[:13]))} | {' '.join(map(str, key[13:]))}")
