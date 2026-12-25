# -*- coding: utf-8 -*-
"""«Ключ из частей»: ключ K4 = сумма ключей прежних разделов, каждый повторяется со своим периодом:
K[i] = ±W1[(i+a) mod L1] ± W2[(i+b) mod L2] (+ третий ключ: слово из списка или ЛЮБОЙ периодический ключ длины <= 12).
Стандартные таблицы (Виженер/Бофор, нумерации AZ и KA для текста, ключа и шифра). Мгновенная точная проверка."""
import itertools
from k4_polyphonic import CT, AZ, KA, PT
POSN = sorted(PT)
CORE = ["KRYPTOS", "PALIMPSEST", "ABSCISSA"]
EXTRA = ["BERLIN", "CLOCK", "BERLINCLOCK", "SHADOW", "FORCES", "LUCID", "MEMORY", "SANBORN", "SCHEIDT", "LANGLEY", "WEBSTER", "EAST", "NORTHEAST",
         "EASTNORTHEAST", "LAYERTWO", "IDBYROWS", "DIGETAL", "IQLUSION", "UNDERGRUUND", "DESPARATLY", "YAR", "DYAHR", "HILL", "EQUAL", "SOS", "RQ",
         "TISYOURPOSITION", "INVISIBLE", "VIRTUALLY", "POSITION", "ILLUSION", "NUANCE", "EGYPT", "CARTER", "WALL", "TIME", "WORLD", "URANIA", "CIA"]
def required(Ap, Ac, mode):
    out = {}
    for i in POSN:
        p, c = Ap.index(PT[i]), Ac.index(CT[i])
        out[i] = (c - p) % 26 if mode == "V" else (c + p) % 26        # Виженер: k = c - p; Бофор: k = c + p
    return out
def periodic(res, L):
    slot = {}
    for i, v in res.items():
        if slot.setdefault(i % L, v) != v: return False
    return True
found = 0; tested = 0
for Ap, Ac, Ak in itertools.product((AZ, KA), repeat=3):
    for mode in "VB":
        req = required(Ap, Ac, mode)
        for w1, w2 in itertools.combinations(CORE + EXTRA, 2):
            if w1 not in CORE and w2 not in CORE: continue
            v1 = [Ak.index(ch) for ch in w1]; v2 = [Ak.index(ch) for ch in w2]
            for a in range(len(w1)):
                for b in range(len(w2)):
                    for s2 in (1, -1):
                        tested += 1
                        res = {i: (req[i] - v1[(i + a) % len(w1)] - s2 * v2[(i + b) % len(w2)]) % 26 for i in POSN}
                        res2 = {i: (-req[i] - v1[(i + a) % len(w1)] - s2 * v2[(i + b) % len(w2)]) % 26 for i in POSN}   # общий знак минус
                        for rr in (res, res2):
                            for L in range(1, 13):
                                if periodic(rr, L):
                                    found += 1; print("СОВПАДЕНИЕ:", w1, a, w2, b, s2, "остаток с периодом", L, [rr[i] for i in POSN]); break
print("проверено сочетаний:", tested, "| остаток периодичен (период <= 12):", found)
