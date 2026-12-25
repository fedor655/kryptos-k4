# -*- coding: utf-8 -*-
"""Короткий периодический ключ, записанный в сетку по ДРУГОМУ маршруту, чем текст, + две произвольные скрытые замены (Quagmire IV).
Точная проверка разрешимости на подсказках; печатает уцелевшие раскладки с числом свободных параметров."""
import json, sys, random
import k4_routekey as RK
import k4_rowcol_q4 as R
from k4_polyphonic import CT

def scan(ct, Ls, grids, quiet=False):
    seen = set(); out = []
    for W, off in grids:
        for name, rk in RK.routes(97, W, off).items():
            for L in Ls:
                sl = tuple(r % L for r in rk)
                sig = tuple(sl[i] for i in sorted(R.POS))
                # одна и та же раскладка на подсказках с точностью до переименования слотов - тот же тест
                ren = {}; canon = tuple(ren.setdefault(s, len(ren)) for s in sig)
                if (L, canon) in seen: continue
                seen.add((L, canon))
                res, free = R.feasible(lambda i: [("s", sl[i])], ct=ct, tries=20)
                if not res.startswith("нет"): out.append({"W": W, "off": off, "route": name, "L": L, "params": free - 2, "slots": list(sl)})
    return out, len(seen)

if __name__ == "__main__":
    grids = [(31, 27)] + [(W, off) for W in range(2, 41) for off in (0, 1)]
    Ls = [5, 6, 7, 8, 9, 10]
    hits, total = scan(CT, Ls, grids)
    json.dump(hits, open("k4_routekey_q4_hits.json", "w"), ensure_ascii=False)
    print(f"разных раскладок на подсказках: {total}; допустимых: {len(hits)}")
    from collections import Counter
    print("по периодам:", dict(Counter(h["L"] for h in hits))); print("по числу параметров:", dict(sorted(Counter(h["params"] for h in hits).items())))
    for h in hits:
        if h["W"] in (7, 14, 21, 31) or h["params"] <= 8: print(f"  ширина {h['W']}, сдвиг {h['off']}, {h['route']}, период {h['L']}: параметров {h['params']}")
    rnd = random.Random(5); cnt = []
    for _ in range(6):
        s = list(CT); rnd.shuffle(s); cnt.append(len(scan("".join(s), Ls, grids)[0]))
    print("у перемешанных шифртекстов допустимых:", cnt)
