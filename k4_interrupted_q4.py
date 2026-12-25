# -*- coding: utf-8 -*-
"""«Прерываемый ключ» + две произвольные скрытые замены (Quagmire IV): ключ периода L начинается заново после каждой буквы X.
А) X - буква ШИФРТЕКСТА: раскладка ключа известна целиком. Б) X - буква ОТКРЫТОГО текста: внутри подсказок раскладка известна,
фаза до первого прерывания в каждой подсказке свободна. Точная проверка существования взаимно однозначного решения."""
import sys, random
from k4_polyphonic import CT, POS, PT
import k4_rowcol_q4 as R
AZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

def slots_cipher(ct, X, L, after=True):
    s = []; cur = 0
    for ch in ct:
        if not after and ch == X: cur = 0
        s.append(cur % L); cur += 1
        if after and ch == X: cur = 0
    return s

def slots_plain(X, L, a, b):
    """слоты только для позиций подсказок; a, b - фазы в начале первой и второй подсказки"""
    s = {}
    for start, end, ph in ((21, 33, a), (63, 73, b)):
        cur = ph
        for i in range(start, end + 1):
            s[i] = cur % L; cur += 1
            if PT[i] == X: cur = 0
    return s

def run(ct=CT, verbose=True):
    hits = []
    for L in range(2, 13):
        for X in AZ:
            for after in (True, False):
                sl = slots_cipher(ct, X, L, after)
                if X not in ct: continue
                res, free = R.feasible(lambda i: [("s", sl[i])], ct=ct, tries=25)
                if not res.startswith("нет"): hits.append(("шифр", X, L, after, None, None, free))
        for X in AZ:
            seen = set()
            for a in range(L):
                for b in range(L):
                    sl = slots_plain(X, L, a, b); key = tuple(sorted(sl.items()))
                    if key in seen: continue
                    seen.add(key)
                    res, free = R.feasible(lambda i: [("s", sl[i])], ct=ct, tries=25)
                    if not res.startswith("нет"): hits.append(("текст", X, L, None, a, b, free))
    return hits

if __name__ == "__main__":
    hits = run()
    for h in hits:
        kind, X, L, after, a, b, free = h
        if kind == "шифр": print(f"прерывание по букве шифра {X} ({'после неё' if after else 'на ней'}), период {L}: допустимо, параметров {free - 2}")
    pl = [h for h in hits if h[0] == "текст"]
    from collections import defaultdict
    g = defaultdict(list)
    for kind, X, L, after, a, b, free in pl: g[(X, L)].append((a, b, free - 2))
    for (X, L), v in sorted(g.items(), key=lambda t: (t[0][1], t[0][0])):
        print(f"прерывание по букве текста {X}, период {L}: допустимых фаз {len(v)}, параметров {min(t[2] for t in v)}–{max(t[2] for t in v)}; фазы: {[(a, b) for a, b, _ in v][:8]}")
    print("всего:", len(hits))
