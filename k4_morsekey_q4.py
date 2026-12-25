# -*- coding: utf-8 -*-
"""Куски азбуки Морзе со скульптуры (вместе с «пустыми» E) как ПОВТОРЯЮЩИЙСЯ ключ + две произвольные скрытые замены.
Длины - только неисключённые периоды. Вперёд и назад, обе версии конца (INTERPRETATIT / INTERPRETATU), нумерации AZ и KA."""
import json, subprocess
from k4_polyphonic import CT
import q4p8_driver as D
from k4_q4prog_feas import feasible
AZ = D.AZ; KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"; CRIBS = D.CRIBS; LOW = 0x00000040
OPEN = [13, 16, 19, 20, 23, 24] + list(range(26, 41))
def quick(nums): return nums[27] == nums[65] and (nums[28] - nums[23] - nums[33] + nums[32]) % 26 == 0
phr = ["EEVIRTUALLYEEEEEEEINVISIBLE", "DIGETALEEEINTERPRETATIT", "DIGETALEEEINTERPRETATU", "EESHADOWEEFORCESEEEEE", "LUCIDEEEMEMORYE", "TISYOURPOSITIONE", "SOS", "RQ"]
streams = set()
import itertools
for order in itertools.permutations([0, 3, 4, 5, 6, 7]):          # фразы без DIGETAL (две версии подставляются отдельно)
    pass
base = ["".join(phr[i] for i in (0, 1, 3, 4, 5, 6, 7)), "".join(phr[i] for i in (0, 2, 3, 4, 5, 6, 7))]
base += [p for p in phr] + [a + b for a in phr for b in phr if a != b]
keys = set()
for s in base:
    for t in (s, s[::-1]):
        for L in OPEN:
            for o in range(len(t) - L + 1): keys.add(t[o:o + L])
keys = sorted(keys); print("ключей:", len(keys), flush=True)
hits = []; total = 0
for w in keys:
    L = len(w)
    for an, A in (("AZ", AZ), ("KA", KA)):
        v = [A.index(ch) for ch in w]
        for ph in range(L):
            total += 1; nums = [v[(i + ph) % L] for i in range(97)]
            if quick(nums) and feasible(1, nums) == "да": hits.append((w, an, ph, nums))
print(f"выравниваний: {total}; прошли точный отсев: {len(hits)}", flush=True)
rows = []
for n, (w, an, ph, nums) in enumerate(hits):
    json.dump({"L": 1, "d": 0, "K1": 100000, "K2": 200, "offs": nums, "noUnitGauge": True, "cribs": CRIBS, "name": f"mk{n}", "ct": CT}, open("rkq4_job_mk.json", "w"))
    subprocess.run(["node", "--max-old-space-size=2000", "q4p8_enum.js", "rkq4_job_mk.json", "rkq4_res_mk.json"], check=True, stderr=subprocess.DEVNULL, creationflags=LOW)
    top = json.load(open("rkq4_res_mk.json"))["top"]
    if not top: continue
    b2 = max(top, key=lambda t: t["s2"]); b3 = max(top, key=lambda t: t["s3"])
    rows.append((b2["s2"], b3["s3"], w, an, ph, b2["text"]))
rows.sort(reverse=True)
print("лучшие по этапу 2 (у настоящих решений 73-80):")
for r in rows[:4]: print(f"  {r[0]:.1f} / {r[1]:.1f}  {r[2]} {r[3]} фаза {r[4]} | {r[5]}")
print("лучшая четырёхбуквенная:", max(r[1] for r in rows) if rows else None)
