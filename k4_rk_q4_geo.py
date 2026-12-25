# -*- coding: utf-8 -*-
"""Бегущий ключ из скульптуры при ГЕОМЕТРИЧЕСКОМ чтении (столбцы, зеркальные строки, змейка, диагонали, наложение строк и таблицы)
+ две произвольные скрытые замены. Только точный отсев; уцелевшие складываются в k4_rk_q4_geo_hits.json."""
import json
from kryptos_text import LEFT, TABLEAU
from k4_polyphonic import CT
from k4_q4prog_feas import feasible
AZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"; KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
def quick(nums): return nums[27] == nums[65] and (nums[28] - nums[23] - nums[33] + nums[32]) % 26 == 0

def grids():
    for name, rows in (("панель", LEFT), ("панель без ?", [r.replace("?", "") for r in LEFT]), ("таблица", TABLEAU)):
        W = max(len(r) for r in rows)
        yield name + ", по левому краю", [r.ljust(W) for r in rows]
        yield name + ", по правому краю", [r.rjust(W) for r in rows]
def streams():
    for gname, g in grids():
        H, W = len(g), len(g[0])
        def col(order_c, order_r): return "".join(g[r][c] for c in order_c for r in order_r)
        R, C = list(range(H)), list(range(W))
        yield gname + ": столбцы сверху вниз, слева направо", col(C, R)
        yield gname + ": столбцы снизу вверх, слева направо", col(C, R[::-1])
        yield gname + ": столбцы сверху вниз, справа налево", col(C[::-1], R)
        yield gname + ": столбцы снизу вверх, справа налево", col(C[::-1], R[::-1])
        yield gname + ": строки зеркально (вид сзади)", "".join(r[::-1] for r in g)
        yield gname + ": строки зеркально, снизу вверх", "".join(r[::-1] for r in g[::-1])
        yield gname + ": строки снизу вверх", "".join(g[::-1])
        yield gname + ": змейка по строкам", "".join(r if k % 2 == 0 else r[::-1] for k, r in enumerate(g))
        yield gname + ": змейка по столбцам", "".join("".join(g[r][c] for r in (R if c % 2 == 0 else R[::-1])) for c in C)
        for dr, dc, nm in ((1, 1, "вниз-вправо"), (1, -1, "вниз-влево"), (-1, 1, "вверх-вправо"), (-1, -1, "вверх-влево")):
            out = []
            starts = [(r, c) for r in R for c in C if not (0 <= r - dr < H and 0 <= c - dc < W)]
            starts.sort(key=lambda t: (t[1] - t[0] * dc * dr, t[0]))
            for r, c in starts:
                while 0 <= r < H and 0 <= c < W: out.append(g[r][c]); r += dr; c += dc
            yield gname + ": диагонали " + nm, "".join(out)

def overlays():
    """ключ для позиции K4 = буква в той же клетке другой строки / таблицы"""
    for align in ("L", "R"):
        W = max(len(r) for r in LEFT); pos = []
        for r in range(24, 28):
            row = LEFT[r]; pad = 0 if align == "L" else W - len(row)
            for c, ch in enumerate(row):
                if (r, c) > (24, row.index("?") if r == 24 else -1): pos.append((r, c + pad))
        assert len(pos) == 97
        for src_name, src in (("панель", LEFT), ("таблица", TABLEAU)):
            Ws = max(len(r) for r in src)
            for al2 in ("L", "R"):
                G = [(r.ljust(Ws) if al2 == "L" else r.rjust(Ws)) for r in src]
                for dr in range(-27, 28):
                    for mirror in (False, True):
                        for dc in range(-3, 4):
                            key = []
                            for r, c in pos:
                                rr = r + dr; cc = (Ws - 1 - c if mirror else c) + dc
                                key.append(G[rr][cc] if 0 <= rr < len(G) and 0 <= cc < Ws else " ")
                            yield f"наложение на {src_name} ({align}/{al2}), сдвиг строк {dr}, столбцов {dc}, {'зеркально' if mirror else 'прямо'}", "".join(key)

hits = []; total = 0
def check(tag, key):
    global total
    if any(key[i] not in AZ for i in (23, 27, 28, 32, 33, 65)): return
    for an, A in (("AZ", AZ), ("KA", KA)):
        total += 1
        nums = [A.index(ch) if ch in A else 0 for ch in key]
        if not quick(nums): continue
        # все позиции подсказок должны быть буквами
        if any(key[i] not in AZ for i in list(range(21, 34)) + list(range(63, 74))): continue
        if feasible(1, nums) == "да": hits.append({"tag": tag, "alph": an, "key": key})
for name, s in streams():
    s2 = s.replace(" ", "").replace("?", "")
    for o in range(len(s2) - 96): check(f"{name}, смещение {o}", s2[o:o + 97])
n_streams = total
for name, key in overlays(): check(name, key)
uniq = {}
for h in hits: uniq.setdefault((h["alph"], h["key"]), h)
print(f"выравниваний: чтения {n_streams}, наложения {total - n_streams}; прошли точный отсев: {len(uniq)} (случайно ожидается {total * 0.0003:.0f})")
json.dump(list(uniq.values()), open("k4_rk_q4_geo_hits.json", "w"), ensure_ascii=False)
for h in list(uniq.values())[:12]: print("  ", h["tag"], h["alph"])
