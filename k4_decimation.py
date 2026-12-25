# -*- coding: utf-8 -*-
"""Аналог K3: перестановка-«прореживание» j -> (a*j + b) mod n (n = 97, а также 98 с «?» в начале или в конце)
+ замена: (1) периодический ключ 1..16 на 12 стандартных таблицах, до или после перестановки; (2) любая простая замена.
Позиции подсказок считаются позициями В ОТКРЫТОМ ТЕКСТЕ (как сообщают нашедшие текст). Точная проверка."""
import itertools, math, random
from k4_polyphonic import CT, AZ, KA, PT
TABLES = []
for (na, Ap), (nc, Ac) in itertools.product((("AZ", AZ), ("KA", KA)), repeat=2):
    for mode in "VBX": TABLES.append((na + nc + mode, Ap, Ac, mode))
def kval(Ap, Ac, mode, p, c):
    a, b = Ap.index(p), Ac.index(c); return (b - a) % 26 if mode == "V" else (b + a) % 26 if mode == "B" else (a - b) % 26
def perms():
    for n, qpos in ((97, None), (98, 0), (98, 97)):
        for a in range(1, n):
            if math.gcd(a, n) != 1: continue
            for b in range(n):
                yield n, qpos, a, b
def run(ct, pt, report=True):
    hits_per = []; hits_mono = []; tested = 0
    for n, qpos, a, b in perms():
        if a == 1 and b == 0: continue
        off = 1 if qpos == 0 else 0                      # сдвиг индексов, если «?» стоит перед K4
        # пары (позиция в шифре j, позиция в тексте i) для букв подсказок
        inv = pow(a, -1, n); pairs = []
        okp = True
        for i, ch in pt.items():
            I = i + off; J = ((I - b) * inv) % n          # pi(J) = a*J + b = I
            j = J - off
            if not (0 <= j < 97): okp = False; break     # буква подсказки попала на место «?»
            pairs.append((i, j, ch, ct[j]))
        if not okp: continue
        tested += 1
        # (2) простая замена
        f = {}; g = {}; mono = True
        for i, j, p, c in pairs:
            if f.setdefault(p, c) != c or g.setdefault(c, p) != p: mono = False; break
        if mono: hits_mono.append((n, qpos, a, b))
        # (1) периодический ключ
        for name, Ap, Ac, mode in TABLES:
            ks = [(i, j, kval(Ap, Ac, mode, p, c)) for i, j, p, c in pairs]
            for L in range(1, 17):
                for idx in (0, 1):                        # ключ идёт по позициям текста (0) или шифра (1)
                    slot = {}; good = True
                    for t in ks:
                        if slot.setdefault(t[idx] % L, t[2]) != t[2]: good = False; break
                    if good and 24 - len(slot) >= 6: hits_per.append((n, qpos, a, b, name, L, idx, 24 - len(slot)))
    return tested, hits_per, hits_mono
t, hp, hm = run(CT, PT)
print("K4: перестановок проверено", t, "| периодический ключ (>= 6 избыточных равенств):", len(hp), "| простая замена:", len(hm))
for x in hp[:10]: print("  ", x)
rnd = random.Random(4); s = list(CT); rnd.shuffle(s); t2, hp2, hm2 = run("".join(s), PT)
print("перемешанный K4:", len(hp2), len(hm2))
