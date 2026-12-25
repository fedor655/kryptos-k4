# -*- coding: utf-8 -*-
"""Известное ПЕРИОДИЧЕСКОЕ слово-ключ + две произвольные скрытые замены (Quagmire IV с известным ключом):
y(c_i) = x(p_i) + K[(i + фаза) mod L]. Длины ключа - только периоды, не исключённые для латинских квадратов
(13, 16, 19, 20, 23, 24, 26+). Кандидаты: словарные слова таких длин и склейки тематических слов.
Отсев точный (k4_rk_q4.quick + проверка взаимной однозначности), уцелевшие - полный перебор (4 параметра)."""
import json, subprocess, sys, io, contextlib
from k4_polyphonic import CT
import q4p8_driver as D
from k4_q4prog_feas import feasible
AZ = D.AZ; KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"; CRIBS = D.CRIBS; LOW = 0x00000040
OPEN = {13, 16, 19, 20, 23, 24} | set(range(26, 41))
def quick(nums): return nums[27] == nums[65] and (nums[28] - nums[23] - nums[33] + nums[32]) % 26 == 0

words = json.load(open("words_text8.json"))["words"]
cands = {w.upper() for w in words if len(w) in OPEN and w.isalpha()}
theme = [l.strip().upper() for l in open("vocab_surface.txt", encoding="utf-8") if l.strip().isalpha()]
theme += """KRYPTOS PALIMPSEST ABSCISSA BERLIN CLOCK BERLINCLOCK EAST NORTHEAST EASTNORTHEAST NORTH WEST SOUTH SANBORN SCHEIDT WEBSTER LANGLEY
SHADOW FORCES LUCID MEMORY VIRTUALLY INVISIBLE DIGETAL INTERPRETATU INTERPRETATION DIGITAL POSITION ILLUSION IQLUSION UNDERGROUND UNDERGRUUND
DESPERATELY DESPARATLY SLOWLY EGYPT CAIRO TUTANKHAMUN CARTER WALL ALEXANDERPLATZ WELTZEITUHR URANIA WORLD TIME WORLDCLOCK WORLDTIMECLOCK
MENGENLEHREUHR CHECKPOINT CHARLIE GERMANY COMPASS LODESTONE MAGNETIC FIELD MESSAGE DELIVERY SECRET AGENCY INTELLIGENCE CENTRAL CIA
PYRAMID GIZA SPHINX PHARAOH TOMB DOORWAY CANDLE FLAME WONDERFUL THINGS NUANCE SUBTLE SHADING ABSENCE LIGHT LAYER TWO LAYERTWO IDBYROWS
NOVEMBER NINETEEN EIGHTYNINE EIGHTYSIX ANTIPODES CYRILLIC PROJECTOR MEDUSA TENJ SHADOWFORCES LUCIDMEMORY VIRTUALLYINVISIBLE
DIGETALINTERPRETATU TISYOURPOSITION YAR DYAHR HILL EQUAL SOS RQ""".split()
theme = sorted(set(theme))
for a in theme:
    if len(a) in OPEN: cands.add(a)
    for b in theme:
        if len(a) + len(b) in OPEN: cands.add(a + b)
        if a in ("KRYPTOS", "PALIMPSEST", "ABSCISSA") and b in ("KRYPTOS", "PALIMPSEST", "ABSCISSA"):
            for c in ("KRYPTOS", "PALIMPSEST", "ABSCISSA"):
                if len(a) + len(b) + len(c) in OPEN: cands.add(a + b + c)
cands = sorted(cands); print("ключей-кандидатов:", len(cands), "| тематических слов:", len(theme), flush=True)
hits = []; total = 0
for w in cands:
    L = len(w)
    for an, A in (("AZ", AZ), ("KA", KA)):
        v = [A.index(ch) for ch in w]
        for ph in range(L):
            total += 1
            nums = [v[(i + ph) % L] for i in range(97)]
            if not quick(nums): continue
            if feasible(1, nums) == "да": hits.append((w, an, ph, nums))
print(f"выравниваний: {total}; прошли точный отсев: {len(hits)} (случайно ожидается {total * 0.0003:.0f})", flush=True)
def run(job, tag):
    jf, rf = f"rkq4_job_{tag}.json", f"rkq4_res_{tag}.json"; json.dump(job, open(jf, "w"))
    subprocess.run(["node", "--max-old-space-size=3000", "q4p8_enum.js", jf, rf], check=True, stderr=subprocess.DEVNULL, creationflags=LOW)
    return json.load(open(rf))
for h in json.load(open("k4_rk_q4_geo_hits.json")):
    A = AZ if h["alph"] == "AZ" else KA; hits.append(("ГЕО: " + h["tag"], h["alph"], 0, [A.index(ch) for ch in h["key"]]))
rows = []
for n, (w, an, ph, nums) in enumerate(hits):
    res = run({"L": 1, "d": 0, "K1": 100000, "K2": 200, "offs": nums, "noUnitGauge": True, "cribs": CRIBS, "name": f"kk{n}", "ct": CT}, "kk")
    top = res["top"]
    if not top: continue
    for t in top: t["w"] = D.wordscore(t["text"])
    b2 = max(top, key=lambda t: t["s2"]); b3 = max(top, key=lambda t: t["s3"]); bw = max(top, key=lambda t: t["w"])
    rows.append((b2["s2"], b3["s3"], bw["w"], w, an, ph, bw["text"]))
    print(f"  {w} {an} фаза {ph}: этап 2 {b2['s2']:.1f} | четырёхбуквенная {b3['s3']:.1f} | слова {bw['w']:.1f}", flush=True)
rows.sort(reverse=True)
print("лучшие по этапу 2:")
for r in rows[:5]: print(f"  {r[0]:.1f} / {r[1]:.1f} / {r[2]:.1f}  {r[3]} {r[4]} фаза {r[5]} | {r[6]}")
print("лучшие по четырёхбуквенной модели:")
for r in sorted(rows, key=lambda r: -r[1])[:3]: print(f"  {r[0]:.1f} / {r[1]:.1f} / {r[2]:.1f}  {r[3]} {r[4]} фаза {r[5]} | {r[6]}")
