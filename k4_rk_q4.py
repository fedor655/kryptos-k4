# -*- coding: utf-8 -*-
"""Бегущий ключ из ИЗВЕСТНОГО текста (тексты скульптуры) + ДВЕ произвольные скрытые замены: y(c) = x(p) + K[i].
Подсказки дают на ключ всего два точных равенства (K[28] = K[66]; K[29] - K[24] = K[34] - K[33], позиции с 1) плюс условия
взаимной однозначности. Отсев мгновенный; уцелевшие выравнивания печатаются для полной проверки перебором (у них 4-5 параметров)."""
import sys, json, random, io, contextlib
from k4_polyphonic import CT, POS, PT
with contextlib.redirect_stdout(io.StringIO()): import k4_polyphonic3 as P3
from k4_q4prog_feas import feasible
AZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"; KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"

def streams():
    for name, t in P3.TEXTS.items():
        t = "".join(ch for ch in t if ch in AZ)
        for rev in (False, True):
            s = t[::-1] if rev else t
            for step in (1, 2, 3, 4, 5, 7):
                for start in range(step):
                    u = s[start::step]
                    for o in range(0, len(u) - 96):
                        yield (name, rev, step, start, o), u[o:o + 97]
            # короткий текст повторяется по кругу (K1, Морзе)
            if len(s) < 200:
                for o in range(len(s)):
                    yield (name + " по кругу", rev, 1, 0, o), "".join(s[(o + i) % len(s)] for i in range(97))

def quick(nums):
    return nums[27] == nums[65] and (nums[28] - nums[23] - nums[33] + nums[32]) % 26 == 0

if __name__ == "__main__":
    total = 0; q = 0; hits = []
    for tag, key in streams():
        for an, A in (("AZ", AZ), ("KA", KA)):
            for sign in (1, -1):               # ключ прибавляется или вычитается
                total += 1
                nums = [(sign * A.index(ch)) % 26 for ch in key]
                if not quick(nums): continue
                q += 1
                res = feasible(1, nums)
                if res == "да" or res.startswith("не найдено"): hits.append((tag, an, sign, key, res))
    print(f"выравниваний ключа: {total}; прошли два равенства: {q}; прошли и взаимную однозначность: {len(hits)}")
    json.dump([{"tag": list(h[0]), "alph": h[1], "sign": h[2], "key": h[3]} for h in hits], open("k4_rk_q4_hits.json", "w"), ensure_ascii=False)
    for h in hits[:40]: print("  ", h[0], h[1], "+" if h[2] > 0 else "-", h[3][:40], h[4])
    # для сравнения: случайные «ключи» той же длины
    rnd = random.Random(1); ok = 0; N = 20000
    for _ in range(N):
        nums = [rnd.randrange(26) for _ in range(97)]
        if quick(nums) and feasible(1, nums) == "да": ok += 1
    print(f"случайный ключ проходит в {ok} случаях из {N}")
