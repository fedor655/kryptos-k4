# -*- coding: utf-8 -*-
"""«Сменить основание языка» как смешанное основание 2 x 13 БЕЗ переноса: буква = (половина алфавита, место в половине),
ключ складывается по частям: половина - XOR, место - по модулю 13; у частей могут быть РАЗНЫЕ периоды.
Раскладки: 2x13 (половины) и 13x2 (пары соседних букв); порядки AZ, KA и обратные; текст и шифр - любые из них."""
import itertools
from k4_polyphonic import CT, AZ, KA, PT
POSN = sorted(PT)
orders = {"AZ": AZ, "KA": KA, "ZA": AZ[::-1], "AK": KA[::-1]}
def comps(order, layout, ch):
    i = order.index(ch)
    return (i // 13, i % 13) if layout == "2x13" else (i % 2, i // 2)
def conflicts(vals, L, lead=0):
    seen = {}; bad = 0; checks = 0
    for i, v in zip(POSN, vals):
        r = (i + lead) % L
        if r in seen:
            checks += 1
            if seen[r] != v: bad += 1
        else: seen[r] = v
    return bad, checks
rows = []
for (pn, po), (cn, co) in itertools.product(orders.items(), repeat=2):
    for layout in ("2x13", "13x2"):
        P = [comps(po, layout, PT[i]) for i in POSN]; C = [comps(co, layout, CT[i]) for i in POSN]
        for sign in (1, -1):
            kh = [a[0] ^ b[0] for a, b in zip(P, C)]
            kr = [(b[1] - sign * a[1]) % 13 for a, b in zip(P, C)]
            for L in range(1, 41):
                bh, ch = conflicts(kh, L); br, cr = conflicts(kr, L)
                rows.append((pn, cn, layout, sign, L, bh, ch, br, cr))
# лучшие периоды для каждой части по отдельности (0 конфликтов при наибольшем числе проверок)
okh = sorted((r for r in rows if r[5] == 0 and r[6] >= 3), key=lambda r: -r[6])[:8]
okr = sorted((r for r in rows if r[7] == 0 and r[8] >= 2), key=lambda r: -r[8])[:8]
print("часть «половина» (XOR): периоды без противоречий при >= 3 проверках:")
for r in okh: print("   текст", r[0], "шифр", r[1], r[2], "период", r[4], "проверок", r[6])
print("часть «место» (mod 13): периоды без противоречий при >= 2 проверках:")
for r in okr: print("   текст", r[0], "шифр", r[1], r[2], "знак", r[3], "период", r[4], "проверок", r[8])
mn = min(rows, key=lambda r: (r[7] / max(r[8], 1), -r[8]))
print("наименьшая доля противоречий у «места» при >= 6 проверках:", min((r for r in rows if r[8] >= 6), key=lambda r: r[7] / r[8]))
