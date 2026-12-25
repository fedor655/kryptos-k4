# -*- coding: utf-8 -*-
"""Слово-ключ длиной 13, 16, 19, 20, 23, 24 (все такие слова корпуса text8, включая редкие) + ДВА произвольных алфавита.
Этап 1 (python k4_longwords_q4.py filter): точный отсев (два равенства + взаимная однозначность) -> longwords_hits.json.
Этап 2 (python k4_longwords_q4.py enum): полный перебор уцелевших по одному, низкий приоритет."""
import json, sys, subprocess
from k4_polyphonic import CT
import q4p8_driver as D
from k4_q4prog_feas import feasible
AZ = D.AZ; KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"; CRIBS = D.CRIBS; LOW = 0x00000040
def quick(nums): return nums[27] == nums[65] and (nums[28] - nums[23] - nums[33] + nums[32]) % 26 == 0
if sys.argv[1] == "filter":
    words = json.load(open("longwords_text8.json")); old = json.load(open("words_text8.json", encoding="utf-8"))["words"]
    new = [w for w in words if w not in old]; print("слов:", len(words), "| новых (не было в прежней проверке):", len(new), flush=True)
    total = q = 0; hits = {}
    for w in new:
        L = len(w)
        for ph in range(L):
            key = "".join(w[(i + ph) % L] for i in range(97))
            for an, A in (("AZ", AZ), ("KA", KA)):
                total += 1; nums = [A.index(ch) for ch in key]
                if not quick(nums): continue
                q += 1; r = feasible(1, nums)
                if r == "да" or r.startswith("не найдено"): hits.setdefault((an, key), (w, ph, words[w]))
    print(f"выравниваний: {total}; два равенства: {q}; и однозначность: {len(hits)}")
    json.dump([{"alph": a, "key": k, "word": v[0], "ph": v[1], "freq": v[2]} for (a, k), v in hits.items()], open("longwords_hits.json", "w"))
else:
    hits = json.load(open("longwords_hits.json")); best = None; print("уцелевших:", len(hits), flush=True)
    for n, h in enumerate(hits):
        A = AZ if h["alph"] == "AZ" else KA; offs = [A.index(ch) for ch in h["key"]]
        job = {"L": 1, "d": 0, "K1": 100000, "K2": 200, "offs": offs, "noUnitGauge": True, "cribs": CRIBS, "name": f"lw{n}", "ct": CT}
        json.dump(job, open("lw_job.json", "w"))
        subprocess.run(["node", "--max-old-space-size=3000", "q4p8_enum.js", "lw_job.json", "lw_res.json"], check=True, stderr=subprocess.DEVNULL, creationflags=LOW)
        res = json.load(open("lw_res.json")); top = res["top"]
        if not top: continue
        b2 = max(top, key=lambda x: x["s2"]); b3 = max(top, key=lambda x: x["s3"])
        if best is None or b2["s2"] > best[0]: best = (b2["s2"], b3["s3"], h["word"], h["ph"], h["alph"], b2["text"])
        if b2["s2"] > 50 or b3["s3"] > -480 or n % 25 == 0:
            print(f"{n} {h['word']} фаза {h['ph']} {h['alph']}: решений {int(res['leaves'])} | этап 2 {b2['s2']:.1f} | четырёхбуквенная {b3['s3']:.1f} | {b2['text']}", flush=True)
    print("ИТОГ: лучшее", best, flush=True)
