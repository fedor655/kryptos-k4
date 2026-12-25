# -*- coding: utf-8 -*-
"""«Матричная система» с ИЗВЕСТНЫМИ словами: текст записан в сетку шириной W = длина слова-столбца; ключ буквы =
буква слова-столбца +/- буква слова-строки (слово строк идёт по кругу, одна буква на строку сетки). Два произвольных алфавита.
Слова - со скульптуры и вокруг неё (vocab_surface.txt). Этап filter: точный отсев; этап enum: перебор уцелевших."""
import json, sys, subprocess
from k4_polyphonic import CT
import q4p8_driver as D
from k4_q4prog_feas import feasible
AZ = D.AZ; KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"; CRIBS = D.CRIBS; LOW = 0x00000040
def quick(nums): return nums[27] == nums[65] and (nums[28] - nums[23] - nums[33] + nums[32]) % 26 == 0
if sys.argv[1] == "filter":
    vocab = [l.strip().upper() for l in open("vocab_surface.txt", encoding="utf-8") if l.strip().isalpha()]
    vocab = list(dict.fromkeys(vocab)); total = q = 0; hits = {}
    for cw in vocab:
        W = len(cw)
        if not 3 <= W <= 31: continue
        for rw in vocab:
            for lead in (0, 1):                      # 1: перед K4 в сетке стоит «?»
                for an, A in (("AZ", AZ), ("KA", KA)):
                    for sign in (1, -1):
                        total += 1
                        nums = [(A.index(cw[(i + lead) % W]) + sign * A.index(rw[((i + lead) // W) % len(rw)])) % 26 for i in range(97)]
                        if not quick(nums): continue
                        q += 1; r = feasible(1, nums)
                        if r == "да" or r.startswith("не найдено"): hits.setdefault(tuple(nums), (cw, rw, lead, an, sign))
    print(f"сочетаний: {total}; два равенства: {q}; и однозначность: {len(hits)}")
    json.dump([{"nums": list(k), "tag": list(v)} for k, v in hits.items()], open("matrixkey_hits.json", "w"))
else:
    hits = json.load(open("matrixkey_hits.json")); best = None; print("уцелевших:", len(hits), flush=True)
    for n, h in enumerate(hits):
        job = {"L": 1, "d": 0, "K1": 100000, "K2": 200, "offs": h["nums"], "noUnitGauge": True, "cribs": CRIBS, "name": f"mk{n}", "ct": CT}
        json.dump(job, open("mk_job.json", "w"))
        subprocess.run(["node", "--max-old-space-size=3000", "q4p8_enum.js", "mk_job.json", "mk_res.json"], check=True, stderr=subprocess.DEVNULL, creationflags=LOW)
        res = json.load(open("mk_res.json")); top = res["top"]
        if not top: continue
        b2 = max(top, key=lambda x: x["s2"]); b3 = max(top, key=lambda x: x["s3"])
        if best is None or b2["s2"] > best[0]: best = (b2["s2"], b3["s3"], h["tag"], b2["text"])
        if b2["s2"] > 50 or b3["s3"] > -480 or n % 20 == 0:
            print(f"{n} {h['tag']}: решений {int(res['leaves'])} | этап 2 {b2['s2']:.1f} | четырёхбуквенная {b3['s3']:.1f} | {b2['text']}", flush=True)
    print("ИТОГ: лучшее", best, flush=True)
