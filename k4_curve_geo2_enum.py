# -*- coding: utf-8 -*-
"""Полный перебор для профилей изгиба, уцелевших в k4_curve_geo2.py (известный ключ, две скрытые замены: 4 параметра)."""
import json, subprocess
from k4_polyphonic import CT
import q4p8_driver as D
CRIBS = D.CRIBS; LOW = 0x00000040
def rc(i): j = i + 27; return 24 + j // 31, j % 31
cols = list(range(17, 31)) + list(range(0, 8)); rows = []
hits = json.load(open("k4_curve_geo2_hits.json")); print("вариантов:", len(hits), flush=True)
for n, h in enumerate(hits):
    F = dict(zip(cols, h["F"])); nums = [0] * 97
    for i in range(21, 34): nums[i] = F[rc(i)[1]] % 26
    for i in (63, 64, 65): nums[i] = (F[rc(i)[1]] + h["g1"]) % 26
    for i in range(66, 74): nums[i] = (F[rc(i)[1]] + h["g2"]) % 26
    job = {"L": 1, "d": 0, "K1": 100000, "K2": 200, "offs": nums, "noUnitGauge": True, "cribs": CRIBS, "name": f"geo{n}", "ct": CT}
    json.dump(job, open("rkq4_job_geo.json", "w"))
    subprocess.run(["node", "--max-old-space-size=3000", "q4p8_enum.js", "rkq4_job_geo.json", "rkq4_res_geo.json"], check=True, stderr=subprocess.DEVNULL, creationflags=LOW)
    res = json.load(open("rkq4_res_geo.json")); top = res["top"]
    if not top: continue
    for t in top: t["w"] = D.wordscore(t["text"])
    b2 = max(top, key=lambda t: t["s2"]); b3 = max(top, key=lambda t: t["s3"]); bw = max(top, key=lambda t: t["w"])
    rows.append((b2["s2"], b3["s3"], bw["w"], h["par"], h["g1"], h["g2"], b2["text"], b3["text"]))
    if n % 25 == 0: print(n, "готово", flush=True)
rows.sort(key=lambda r: -r[0]); print("лучшие по этапу 2 (у настоящих решений 73-80):")
for r in rows[:4]: print(f"  {r[0]:.1f} / {r[1]:.1f} / {r[2]:.1f} {r[3]} g1={r[4]} g2={r[5]} | {r[6]}")
rows.sort(key=lambda r: -r[1]); print("лучшие по четырёхбуквенной модели (у настоящих решений -418...-466):")
for r in rows[:4]: print(f"  {r[0]:.1f} / {r[1]:.1f} / {r[2]:.1f} {r[3]} g1={r[4]} g2={r[5]} | {r[7]}")
