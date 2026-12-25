# -*- coding: utf-8 -*-
"""Накопительный ключ: key[i+1] = key[i] + g(буква), где g - ЛЮБАЯ функция буквы (текущей или следующей,
открытого текста или шифра). Тогда приращение ключа на соседних позициях зависит только от этой буквы.
Обобщение: приращение через лаг d (key[i+d] - key[i] = g(буква на i+e)), d = 1..9, e = 0..d."""
import itertools, random
from k4_polyphonic import CT, ALPH, POS, PT

def keyvals(ct):
    out = {}
    for typ, pa, ca in itertools.product(("vig", "beau", "var"), ("AZ", "KA"), ("AZ", "KA")):
        P, C = ALPH[pa], ALPH[ca]
        f = {"vig": lambda c, p: (c - p) % 26, "beau": lambda c, p: (c + p) % 26, "var": lambda c, p: (p - c) % 26}[typ]
        out[(typ, pa, ca)] = {i: f(C.index(ct[i]), P.index(PT[i])) for i in POS}
    return out

def run(ct, minchecks=4):
    hits = []; S = set(POS)
    for tab, kv in keyvals(ct).items():
        for d in range(1, 10):
            for e in range(0, d + 1):
                for src in ("текст", "шифр"):
                    g = {}; ok = True; n = 0
                    for i in POS:
                        if i + d in S and (src == "шифр" or i + e in S):
                            letter = ct[i + e] if src == "шифр" else PT[i + e]
                            inc = (kv[i + d] - kv[i]) % 26; n += 1
                            if g.setdefault(letter, inc) != inc: ok = False; break
                    if ok and n - len(g) >= minchecks: hits.append((tab, d, e, src, n - len(g)))
    return hits

if __name__ == "__main__":
    h = run(CT); print("K4: совместимых (>= 4 проверок):", len(h)); [print("  ", x) for x in h[:20]]
    h1 = run(CT, 2); print("K4 при >= 2 проверках:", len(h1), h1[:8])
    rnd = random.Random(9); tot = tot2 = 0
    for _ in range(20):
        s = list(CT); rnd.shuffle(s); s = "".join(s); tot += len(run(s)); tot2 += len(run(s, 2))
    print("20 перемешанных: при >= 4 проверках", tot, "| при >= 2 проверках", tot2)
    # контроль: накопительный ключ от открытого текста
    AZ = ALPH["AZ"]; g = [rnd.randrange(26) for _ in range(26)]
    pt = "THEDEADDROPLIESJUSTTOEASTNORTHEASTOFTHESQUAREANDSOUTHOFTHEGREATBERLINCLOCKWHEREALLTHECROWDSGATHER"
    k = 5; out = []
    for ch in pt:
        out.append(AZ[(AZ.index(ch) + k) % 26]); k = (k + g[AZ.index(ch)]) % 26
    print("контроль:", [x for x in run("".join(out)) if x[0] == ("vig", "AZ", "AZ") and x[1] == 1][:3])
