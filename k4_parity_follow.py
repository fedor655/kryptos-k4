# -*- coding: utf-8 -*-
"""Следствия «закона чётности» (чётность номера буквы шифра в AZ + чётность позиции = функция буквы текста).
Модель: c = s(p) + k_i в стандартном алфавите, s - произвольная замена, ключ k_i с ВЫНУЖДЕННО чередующейся чётностью.
А) какие алфавиты по ключевому слову дают нужную чётность номеров букв текста;
Б) ключ = d*i + m*N(буква шифра на расстоянии L)  (автоключ с множителем, N - номер в AZ или KA), s - любая;
В) ключ = d*i + m*N(буква известного текста со сдвигом) (бегущий ключ с множителем), s - любая."""
import json, itertools
from k4_polyphonic import CT, AZ, KA, PT
import k4_polyphonic3 as P3
P = sorted(PT); N = len(CT)
first = {}; pairs = []
for i in P:
    if PT[i] in first: pairs.append((first[PT[i]], i))
    else: first[PT[i]] = i
cz = [AZ.index(ch) for ch in CT]
f = {PT[i]: (cz[i] + i) % 2 for i in P}
# ---------- А
words = json.load(open("words_text8.json", encoding="utf-8"))["words"]
def kwalph(w, base=AZ, rev=False):
    seen = []; 
    for ch in w:
        if ch not in seen: seen.append(ch)
    rest = [ch for ch in (base[::-1] if rev else base) if ch not in seen]
    return "".join(seen) + "".join(rest)
hits = []; total = 0
for w in words:
    W = w.upper()
    if not W.isalpha() or len(W) < 3: continue
    for rev in (False, True):
        al = kwalph(W, AZ, rev); total += 1
        par = {(al.index(ch) + f[ch]) % 2 for ch in f}
        if len(par) == 1: hits.append((words[w], W, "остаток обратно" if rev else "остаток прямо", al))
hits.sort(reverse=True)
print(f"А) алфавитов по слову: {total}; с нужной чётностью на 13 буквах: {len(hits)} (случайно ожидается около {total * 2 / 2 ** 13:.0f})")
for h in hits[:12]: print("    ", h[0], h[1], h[2], h[3])
for name, al in (("KRYPTOS", KA), ("AZ", AZ)):
    print("    ", name, "совпадений чётности:", max(sum((al.index(ch) + f[ch]) % 2 == b for ch in f) for b in (0, 1)), "из 13")
# ---------- Б
nb = {"AZ": [AZ.index(ch) for ch in AZ], "KA": [KA.index(ch) for ch in AZ]}
cntB = 0; bestB = (0, None)
for nm, num in nb.items():
    for L in list(range(1, 60)) + list(range(-60, 0)):
        prs = [(a, b) for a, b in pairs if 0 <= a - L < N and 0 <= b - L < N]
        if len(prs) < 8: continue
        for d in range(26):
            for m in range(1, 26):
                ok = sum((cz[b] - cz[a] - d * (b - a) - m * (num[cz[b - L]] - num[cz[a - L]])) % 26 == 0 for a, b in prs)
                cntB += 1
                if ok > bestB[0]: bestB = (ok, (nm, L, d, m, len(prs)))
print(f"Б) автоключ по шифртексту с множителем: вариантов {cntB}, лучшее совпадение {bestB[0]} из {bestB[1][4]} проверок {bestB[1][:4]} (нужно все)")
# ---------- В
cntC = 0; bestC = (0, None); full = []
texts = dict(P3.TEXTS)
for tn, t in list(texts.items()): texts[tn + " (обратно)"] = t[::-1]
for tn, t in texts.items():
    t = "".join(ch for ch in t if ch in AZ)
    for nm, num in nb.items():
        tv = [num[AZ.index(ch)] for ch in t]
        for off in range(-(P[0]), len(tv) - P[-1]):
            dk = [(tv[b + off] - tv[a + off]) % 26 for a, b in pairs]
            for d in range(26):
                base = [(cz[b] - cz[a] - d * (b - a)) % 26 for a, b in pairs]
                for m in range(1, 26):
                    ok = sum((x - m * y) % 26 == 0 for x, y in zip(base, dk)); cntC += 1
                    if ok > bestC[0]: bestC = (ok, (tn, nm, off, d, m))
                    if ok == len(pairs): full.append((tn, nm, off, d, m))
print(f"В) бегущий ключ с множителем и прогрессией: вариантов {cntC}, лучшее {bestC[0]} из {len(pairs)} {bestC[1]}; полных совпадений {len(full)}")
