# -*- coding: utf-8 -*-
"""«Слой два» K3 как ключ K4 при ДВУХ произвольных алфавитах: K[i] = T[(a*i + b) mod m], T - открытый текст или шифр K3,
m = 335..338, множители a - размеры рабочих сеток K3 и панели (7, 8, 14, 24, 31, 42, 192, 251), их минусы и обратные.
Отсев: два точных равенства + взаимная однозначность; уцелевшие перебираются целиком (4 параметра)."""
import io, contextlib, json, subprocess, sys
from math import gcd
from k4_polyphonic import CT
with contextlib.redirect_stdout(io.StringIO()): import k4_polyphonic3 as P3
from k4_q4prog_feas import feasible
import q4p8_driver as D
AZ = D.AZ; KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"; CRIBS = D.CRIBS; LOW = 0x00000040
clean = lambda t: "".join(ch for ch in t if ch in AZ)
T3p = clean(P3.TEXTS["K3 откр."]); T3c = clean(P3.TEXTS["K1-K3 шифр"])[-336:]
def quick(nums): return nums[27] == nums[65] and (nums[28] - nums[23] - nums[33] + nums[32]) % 26 == 0
total = q = 0; hits = {}
for tname, t in (("K3 откр.", T3p), ("K3 шифр", T3c)):
    n = len(t)
    for m in (335, 336, 337, 338):
        mult = set()
        for a0 in (7, 8, 14, 24, 31, 42, 192, 251):
            for a in (a0 % m, (-a0) % m):
                mult.add(a)
                if gcd(a, m) == 1: mult.add(pow(a, -1, m))
        for a in sorted(mult):
            for b in range(m):
                idx = [(a * i + b) % m for i in range(97)]
                if max(idx) >= n: continue
                key = "".join(t[j] for j in idx)
                for an, A in (("AZ", AZ), ("KA", KA)):
                    total += 1
                    nums = [A.index(ch) for ch in key]
                    if not quick(nums): continue
                    q += 1
                    r = feasible(1, nums)
                    if r == "да" or r.startswith("не найдено"): hits.setdefault((an, key), (tname, m, a, b))
print(f"ключей: {total}; прошли два равенства: {q}; прошли и однозначность: {len(hits)}", flush=True)
best = None
for n, ((an, key), tag) in enumerate(hits.items()):
    A = AZ if an == "AZ" else KA; offs = [A.index(ch) for ch in key]
    job = {"L": 1, "d": 0, "K1": 100000, "K2": 2000, "offs": offs, "noUnitGauge": True, "cribs": CRIBS, "name": f"dq{n}", "ct": CT}
    json.dump(job, open("dq_job.json", "w"))
    subprocess.run(["node", "--max-old-space-size=3000", "q4p8_enum.js", "dq_job.json", "dq_res.json"], check=True, stderr=subprocess.DEVNULL, creationflags=LOW)
    res = json.load(open("dq_res.json")); top = res["top"]
    if not top: print(n, tag, an, "противоречие", flush=True); continue
    b2 = max(top, key=lambda x: x["s2"]); b3 = max(top, key=lambda x: x["s3"])
    print(f"{n} {tag} {an}: решений {int(res['leaves'])} | этап 2 {b2['s2']:.1f} | четырёхбуквенная {b3['s3']:.1f} | {b2['text']}", flush=True)
    if best is None or b2["s2"] > best[0]: best = (b2["s2"], b3["s3"], tag, an, b2["text"])
print("ЛУЧШЕЕ:", best)
