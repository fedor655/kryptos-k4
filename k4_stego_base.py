# -*- coding: utf-8 -*-
"""«Немного стеганографии» + «сменить основание языка» + «как дают лётчикам на случай плена»: в кодах для писем военнопленных
(MI9 / MIS-X) скрытая буква передаётся ТРЕМЯ буквами-носителями: алфавит записан в три столбца, начиная с ключевой буквы,
столбец носителя = цифра 1-3, три цифры = номер скрытой буквы (основание 3). Проверка: читается ли так второе сообщение в самих
97 буквах K4 (32 тройки). Заодно основание 2 (пятёрки, как у Бэкона). Сравнение с перемешанным K4."""
import itertools, random
import numpy as np
from k4_polyphonic import CT, AZ, KA
Q = np.fromfile("quadgrams_big.f32", dtype=np.float32).reshape(26, 26, 26, 26).astype(np.float64)
def qscore(idx): return sum(Q[idx[i], idx[i + 1], idx[i + 2], idx[i + 3]] for i in range(len(idx) - 3)) / max(1, len(idx) - 3)
def decodings(ct):
    out = []
    for an, A in (("AZ", AZ), ("KA", KA), ("ZA", AZ[::-1]), ("AK", KA[::-1])):
        for rot in range(26):
            B = A[rot:] + A[:rot]; pos = {ch: i for i, ch in enumerate(B)}
            for cname, cls in (("блоки по 9", lambda i: min(i // 9, 2)), ("по кругу", lambda i: i % 3)):
                d = [cls(pos[ch]) for ch in ct]
                for frame in range(3):
                    tr = [d[i:i + 3] for i in range(frame, len(d) - 2, 3)]
                    for perm in itertools.permutations(range(3)):
                        nums = [9 * t[perm[0]] + 3 * t[perm[1]] + t[perm[2]] for t in tr]
                        for oname, O in (("тот же алфавит", B), ("AZ", AZ)):
                            if 26 in nums and nums.count(26) > 3: continue
                            idx = [AZ.index(O[v]) for v in nums if v < 26]
                            out.append((qscore(idx), f"осн. 3, {an} с буквы {A[rot]}, классы {cname}, сдвиг {frame}, порядок {perm}, выход {oname}", "".join(AZ[i] for i in idx)))
            for cname, cls in (("половины", lambda i: i // 13), ("чёт/нечет", lambda i: i % 2)):
                d = [cls(pos[ch]) for ch in ct]
                for frame in range(5):
                    fv = [d[i:i + 5] for i in range(frame, len(d) - 4, 5)]
                    for rev in (False, True):
                        nums = [int("".join(map(str, f[::-1] if rev else f)), 2) for f in fv]
                        if sum(v >= 26 for v in nums) > 2: continue
                        for oname, O in (("тот же алфавит", B), ("AZ", AZ)):
                            idx = [AZ.index(O[v]) for v in nums if v < 26]
                            out.append((qscore(idx), f"осн. 2, {an} с буквы {A[rot]}, классы {cname}, сдвиг {frame}, {'обратно' if rev else 'прямо'}, выход {oname}", "".join(AZ[i] for i in idx)))
    return out
res = decodings(CT); res.sort(reverse=True)
print("прочтений:", len(res)); 
for r in res[:5]: print(f"  {r[0]:.3f}  {r[1]}  {r[2]}")
rnd = random.Random(3); nulls = []
for _ in range(20):
    s = list(CT); rnd.shuffle(s); nulls.append(max(decodings("".join(s)))[0])
print("лучшее у 20 перемешанных K4:", f"{min(nulls):.3f} … {max(nulls):.3f}", "| у английского текста четырёхбуквенная оценка около -4.3 на букву")
