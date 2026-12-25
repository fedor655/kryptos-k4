# -*- coding: utf-8 -*-
"""Периодический шифр с ОДНИМ сбоем фазы в любом месте (пропущенная или лишняя буква), любые алфавиты.
Статистика: число совпадений букв внутри столбцов периода L отдельно в каждой из двух частей текста.
Сравнение: K4 против перемешанных текстов и против подложенного английского текста с тем же устройством."""
import random
from k4_polyphonic import CT

def within(ct, L):
    cols = {}
    for i, ch in enumerate(ct): cols.setdefault(i % L, []).append(ch)
    c = pairs = 0
    for g in cols.values():
        n = len(g); pairs += n * (n - 1) // 2
        cnt = {}
        for ch in g: cnt[ch] = cnt.get(ch, 0) + 1
        c += sum(v * (v - 1) // 2 for v in cnt.values())
    return c, pairs

def best(ct, Ls=range(2, 27), splits=range(20, 78)):
    out = []
    for L in Ls:
        for s in splits:
            c1, p1 = within(ct[:s], L); c2, p2 = within(ct[s:], L)
            pairs = p1 + p2
            if pairs < 60: continue
            exp = pairs * 0.0385; z = (c1 + c2 - exp) / (exp ** 0.5)
            out.append((z, L, s, c1 + c2, pairs))
    return max(out)

if __name__ == "__main__":
    b = best(CT); print("K4: лучший z = %.2f при периоде %d, сбой после позиции %d (%d совпадений из %d пар)" % b)
    rnd = random.Random(6); zs = []
    for _ in range(300):
        x = list(CT); rnd.shuffle(x); zs.append(best("".join(x))[0])
    zs.sort(); print("перемешанные: медиана %.2f, 95%% = %.2f, максимум %.2f; доля >= K4: %.2f" % (zs[150], zs[285], zs[-1], sum(z >= b[0] for z in zs) / 300))
    # контроль: английский текст, Quagmire III с алфавитом KRYPTOS, период 14, выпала одна буква
    KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
    text = ("ITWASTHEBESTOFTIMESITWASTHEWORSTOFTIMESITWASTHEAGEOFWISDOMITWASTHEAGEOFFOOLISHNESSITWASTHEEPOCHOFBELIEFITWAS"
            "THEEPOCHOFINCREDULITYITWASTHESEASONOFLIGHTITWASTHESEASONOFDARKNESSITWASTHESPRINGOFHOPEITWASTHEWINTEROFDESPAIR")
    zc = []
    for trial in range(40):
        st = rnd.randrange(0, len(text) - 98); pt = text[st:st + 98]
        L = rnd.choice([8, 10, 12, 14]); key = [rnd.randrange(26) for _ in range(L)]
        full = "".join(KA[(KA.index(p) + key[i % L]) % 26] for i, p in enumerate(pt))
        cut = rnd.randrange(35, 63); ct = full[:cut] + full[cut + 1:]
        zc.append(best(ct)[0])
    zc.sort(); print("контроль (40 английских отрывков, период 8-14, одна выпавшая буква): медиана z = %.2f, минимум %.2f" % (zc[20], zc[0]))
