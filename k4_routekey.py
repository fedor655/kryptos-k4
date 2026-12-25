# -*- coding: utf-8 -*-
"""Периодический ключ (любое слово длины L), записанный в сетку ширины W ПО ДРУГОМУ МАРШРУТУ, чем текст:
по столбцам (4 направления), змейкой по строкам и по столбцам, по диагоналям. Текст остаётся на местах.
Тест A: 12 стандартных таблиц - в одном классе ключ обязан совпадать.
Тест B: любые алфавиты - в одном классе не должно быть противоречий (одна буква -> разные, разные -> одна)."""
import itertools, random
CT = ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTT"
      "MZFPKWGDKZXTJCDIGKUHUAUEKCAR")
AZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"; KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
ALPH = {"AZ": AZ, "KA": KA}
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
POS = [s + j for s, w in CRIBS for j in range(len(w))]
PT = {s + j: ch for s, w in CRIBS for j, ch in enumerate(w)}

def routes(N, W, off):
    """словарь: название -> список rank[i] для позиций текста i (0..N-1); сетка заполняется по строкам со сдвигом off"""
    cells = [((i + off) // W, (i + off) % W) for i in range(N)]
    H = max(r for r, c in cells) + 1
    out = {}
    def rank(order_key):
        srt = sorted(range(N), key=lambda i: order_key(*cells[i]))
        rk = [0] * N
        for n, i in enumerate(srt): rk[i] = n
        return rk
    out["столбцы сверху, слева"] = rank(lambda r, c: (c, r))
    out["столбцы снизу, слева"] = rank(lambda r, c: (c, -r))
    out["столбцы сверху, справа"] = rank(lambda r, c: (-c, r))
    out["столбцы снизу, справа"] = rank(lambda r, c: (-c, -r))
    out["змейка по строкам"] = rank(lambda r, c: (r, c if r % 2 == 0 else -c))
    out["змейка по столбцам"] = rank(lambda r, c: (c, r if c % 2 == 0 else -r))
    out["диагонали /"] = rank(lambda r, c: (r + c, r))
    out["диагонали \\"] = rank(lambda r, c: (r - c, r))
    out["строки справа налево"] = rank(lambda r, c: (r, -c))
    return out

def keyvals(ct):
    out = {}
    for typ, pa, ca in itertools.product(("vig", "beau"), ("AZ", "KA"), ("AZ", "KA")):
        P, C = ALPH[pa], ALPH[ca]
        out[(typ, pa, ca)] = {i: ((C.index(ct[i]) - P.index(PT[i])) % 26 if typ == "vig" else (C.index(ct[i]) + P.index(PT[i])) % 26) for i in POS}
    return out

def run(ct, verbose=False):
    KV = keyvals(ct)
    bad = [(i, j) for a, i in enumerate(POS) for j in POS[a + 1:]
           if (PT[i] == PT[j]) != (ct[i] == ct[j])]
    resA = []; resB = []
    seen = set()
    for W in range(2, 41):
        for off in (0, 1):
            for name, rk in routes(len(ct), W, off).items():
                for L in range(2, 41):
                    cls = tuple(rk[i] % L for i in POS)
                    if cls in seen: continue
                    seen.add(cls)
                    groups = {}
                    for i, c in zip(POS, cls): groups.setdefault(c, []).append(i)
                    red = len(POS) - len(groups)
                    if red >= 6:
                        for tab, kv in KV.items():
                            if all(len({kv[i] for i in g}) == 1 for g in groups.values()):
                                resA.append((W, off, name, L, red, tab))
                    cmap = dict(zip(POS, cls))
                    if L <= 12 and not any(cmap[i] == cmap[j] for i, j in bad):
                        resB.append((W, off, name, L, red, cmap[27] == cmap[65]))
    return resA, resB, len(seen)

if __name__ == "__main__":
    A, B, n = run(CT)
    print("разных разбиений на классы:", n)
    print("тест A (стандартные таблицы, >= 6 избыточных проверок): совместимых", len(A))
    for x in A[:20]: print("  ", x)
    print("тест B (любые алфавиты, период <= 12): без противоречий", len(B))
    from collections import Counter
    print("   по периоду:", sorted(Counter(x[3] for x in B).items()))
    for x in sorted(B, key=lambda x: (x[3], -x[4]))[:25]: print("  ", x)
    rnd = random.Random(12); base = []
    for _ in range(5):
        s = list(CT); rnd.shuffle(s); a, b, _ = run("".join(s))
        base.append((len(a), sorted(Counter(x[3] for x in b).items())[:6]))
    print("перемешанные шифртексты (A, B по малым периодам):")
    for x in base: print("  ", x)
