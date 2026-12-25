# -*- coding: utf-8 -*-
"""Berlin 'set theory' clock (Mengenlehreuhr) as key generator: key_i = a * f(t0 + i*step) (mod 26),
f = lit lamps: (1) hour+minute rows, (2) the same + blinking seconds lamp, (3) minute rows only,
(4) 5*(5h-row) + (1h-row) ... i.e. several readings; step = 1 s, 1 min, 5 min, 1 h; any start time of day;
multiplier a = 1..25.  Checked with one arbitrary alphabet (Quagmire I/II, AZ/KA) -> covers standard tableaux."""
import io
from contextlib import redirect_stdout

import numpy as np

with redirect_stdout(io.StringIO()):
    src = open("k4_routes.py", encoding="utf-8").read().split("panels = {")[0]
    ns = {}
    exec(src, ns)
check, POS = ns["check"], ns["POS"]


def lamps(t):
    h, m, s = (t // 3600) % 24, (t // 60) % 60, t % 60
    hr5, hr1, mi5, mi1, sec = h // 5, h % 5, m // 5, m % 5, 1 - (s % 2)
    return {"h+m lamps": hr5 + hr1 + mi5 + mi1, "h+m+sec lamps": hr5 + hr1 + mi5 + mi1 + sec,
            "minute lamps": mi5 + mi1, "hour lamps": hr5 + hr1, "rows as base-5 hours": 5 * hr5 + hr1,
            "5min-row x 4 + 1min-row": 4 * mi5 + mi1}


hits, total = [], 0
for step, sname in ((1, "1s"), (60, "1min"), (300, "5min"), (3600, "1h")):
    starts = range(0, 86400, 1 if step == 1 else (1 if step == 60 else 60))
    starts = list(starts)[:: (1 if step != 1 else 1)]
    names = list(lamps(0).keys())
    F = {n: np.zeros((len(starts), 24), dtype=np.int64) for n in names}
    for si, t0 in enumerate(starts):
        for j, i in enumerate(POS):
            L = lamps(t0 + i * step)
            for n in names:
                F[n][si, j] = L[n]
    for n in names:
        for a in range(1, 26):
            ok = check((a * F[n]) % 26)
            total += len(starts)
            for si in np.nonzero(ok)[0][:3]:
                hits.append((sname, n, a, starts[si]))
print(f"settings tested: {total:,} (x 8 alphabet/sign combos)")
print("consistent:", hits[:10] if hits else "NONE")
