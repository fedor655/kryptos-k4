# -*- coding: utf-8 -*-
"""Скользящее линейное окно (шифр Хилла без блоков, «свёртка»):
  (1) p_i = сумма a_j * c_(i+j) + b      по окну j = -L..R (шифртекст известен целиком -> 24 уравнения на m + 1 неизвестных)
  (2) c_i = сумма a_j * p_(i+j) + b      (окно должно целиком лежать внутри подсказки)
  (3) p_i = a_0 * c_i + сумма a_j * p_(i-j) + b   (обратная связь по открытому тексту, j = 1..m)
Нумерации AZ и KA независимо для текста и шифра. Точное решение по модулям 2 и 13. Один процесс, секунды."""
import random
from k4_polyphonic import CT, AZ, KA, PT
from k4_freephase_q import nullspace
N = len(CT)

def solvable(eqs, nvar):
    A = [e[0] for e in eqs]; b = [e[1] for e in eqs]
    free = 0
    for q in (13, 2):
        p, basis = nullspace([[x % q for x in r] for r in A], [x % q for x in b], nvar, q)
        if p is None: return None
        free += len(basis)
    return free

def test(ct, pt, verbose=False):
    hits = []
    for an_p, Ap in (("AZ", AZ), ("KA", KA)):
        for an_c, Ac in (("AZ", AZ), ("KA", KA)):
            c = [Ac.index(ch) for ch in ct]; p = {i: Ap.index(ch) for i, ch in pt.items()}
            # (1) окно по шифртексту
            for L in range(0, 19):
                for R in range(0, 19 - L):
                    m = L + R + 1
                    if m < 2 or m > 19: continue
                    eqs = [([c[i + j] for j in range(-L, R + 1)] + [1], v) for i, v in p.items() if i - L >= 0 and i + R < N]
                    if len(eqs) - (m + 1) < 4: continue
                    f = solvable(eqs, m + 1)
                    if f is not None: hits.append((1, an_p, an_c, L, R, len(eqs), f))
            # (2) окно по открытому тексту
            for L in range(0, 7):
                for R in range(0, 7 - L):
                    m = L + R + 1
                    if m < 2: continue
                    eqs = [([p[i + j] for j in range(-L, R + 1)] + [1], c[i]) for i in p if all((i + j) in p for j in range(-L, R + 1))]
                    if len(eqs) - (m + 1) < 4: continue
                    f = solvable(eqs, m + 1)
                    if f is not None: hits.append((2, an_p, an_c, L, R, len(eqs), f))
            # (3) обратная связь по открытому тексту
            for m in range(1, 6):
                eqs = [([c[i]] + [p[i - j] for j in range(1, m + 1)] + [1], p[i]) for i in p if all((i - j) in p for j in range(1, m + 1))]
                if len(eqs) - (m + 2) < 4: continue
                f = solvable(eqs, m + 2)
                if f is not None: hits.append((3, an_p, an_c, m, 0, len(eqs), f))
    return hits

if __name__ == "__main__":
    h = test(CT, PT)
    print("K4: совместных систем:", len(h))
    for x in h[:20]: print("  ", x)
    # ложные срабатывания на перемешанном шифртексте
    rnd = random.Random(3); tot = 0
    for _ in range(30):
        s = list(CT); rnd.shuffle(s); tot += len(test("".join(s), PT))
    print("перемешанный K4 (30 раз): совместных систем всего", tot)
    # контроль: настоящая «свёртка» по шифртексту должна находиться
    import json
    passages = json.load(open("q4p8_passages.json")); found = 0
    for t in range(20):
        p = list(passages[t]);
        for i, ch in PT.items(): p[i] = ch
        m = rnd.randrange(2, 6); a = [rnd.choice([1, 3, 5, 7, 9, 11, 15, 17, 19, 21, 23, 25])] + [rnd.randrange(26) for _ in range(m)]; b = rnd.randrange(26)
        # шифрование с обратной связью: c_i = a0 * p_i + сумма a_j * c_(i-j) + b  <=>  p_i линейно по окну шифртекста
        c = []
        for i, ch in enumerate(p):
            v = a[0] * AZ.index(ch) + b + sum(a[j] * c[i - j] for j in range(1, m + 1) if i - j >= 0)
            c.append(v % 26)
        ct = "".join(AZ[v] for v in c)
        hh = [x for x in test(ct, PT) if x[0] == 1 and x[1] == "AZ" and x[2] == "AZ"]
        found += bool(hh)
    print("контроль (обратная связь по шифртексту, окно 2-5): найдено", found, "из 20")
