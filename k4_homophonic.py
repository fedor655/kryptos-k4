# -*- coding: utf-8 -*-
"""Гомофонная маска + ключевое слово: буква текста -> одна из НЕСКОЛЬКИХ букв-заместителей (частые буквы имеют
несколько заместителей), затем обычная таблица с периодическим ключом-словом. При верном слове промежуточная
буква однозначно определяет букву текста. Перебор: слова из словарей (длина 4..20), 12 таблиц, все фазы."""
import itertools, sys, random
import numpy as np
CT = ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTT"
      "MZFPKWGDKZXTJCDIGKUHUAUEKCAR")
AZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"; KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
ALPH = {"AZ": AZ, "KA": KA}
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
POS = np.array([s + j for s, w in CRIBS for j in range(len(w))])
PTL = np.array([ord(ch) - 65 for s, w in CRIBS for ch in w])
Q = np.load("quad_text8.npy"); PSET = set(int(x) for x in POS)
words = set()
for fn in ("vocab.txt", "vocab_extra.txt", "vocab_wiki.txt", "vocab_surface.txt"):
    for line in open(fn, encoding="utf-8"):
        w = line.split("\t")[0].split()[0].strip().upper() if line.strip() else ""
        if 4 <= len(w) <= 20 and w.isalpha() and all(c in AZ for c in w): words.add(w)
from k4_triple import WORDS as SW
words |= {w for w in SW if len(w) >= 3}
words = sorted(words)
print("слов:", len(words))
# пары позиций подсказок с РАЗНЫМИ буквами текста: промежуточные буквы обязаны различаться
I, J = np.triu_indices(24, 1); diff = PTL[I] != PTL[J]; I, J = I[diff], J[diff]

def mids(ctidx, kv, typ):
    """промежуточная буква m (индекс в алфавите шифра) по шифру и ключу"""
    if typ == "vig": return (ctidx - kv) % 26
    if typ == "beau": return (kv - ctidx) % 26
    return (ctidx + kv) % 26

def run(ct, collect=True):
    out = []; tested = 0
    for typ, ca, ka_ in itertools.product(("vig", "beau", "var"), ("AZ", "KA"), ("AZ", "KA")):
        cidx = np.array([ALPH[ca].index(ch) for ch in ct])
        for w in words:
            L = len(w); kw = np.array([ALPH[ka_].index(ch) for ch in w])
            for ph in range(L):
                tested += 1
                kv = kw[(POS + ph) % L]
                m = mids(cidx[POS], kv, typ)
                if (m[I] == m[J]).any(): continue
                # расшифровка остального текста
                mp = {}
                for a, b in zip(m.tolist(), PTL.tolist()): mp[a] = b
                allm = mids(cidx, kw[(np.arange(97) + ph) % L], typ)
                dec = [mp.get(int(x), -1) for x in allm]
                known = sum(1 for x in dec if x >= 0)
                # оценка: квадграммы только по полностью известным четвёркам вне подсказок
                sc = 0.0; n4 = 0
                for i in range(94):
                    q = dec[i:i + 4]
                    if min(q) >= 0 and not all((i + t) in PSET for t in range(4)):
                        sc += float(Q[q[0]*17576 + q[1]*676 + q[2]*26 + q[3]]); n4 += 1
                out.append((sc / n4 if n4 else -99, n4, known, len(set(m.tolist())), typ, ca, ka_, w, ph,
                            "".join(AZ[x] if x >= 0 else "." for x in dec)))
    return out, tested

if __name__ == "__main__":
    out, tested = run(CT)
    print("проверено ключей:", tested, "| прошли условие однозначности:", len(out))
    good = [o for o in out if o[1] >= 8]
    good.sort(key=lambda o: -o[0])
    print("лучшие по среднему квадграммному счёту (>= 8 полных четвёрок вне подсказок):")
    for o in good[:15]:
        print("  %.2f n4=%d известно=%d заместителей=%d %s %s/%s %s фаза %d\n      %s" % o)
    rnd = random.Random(8); s = list(CT); rnd.shuffle(s)
    o2, _ = run("".join(s)); g2 = sorted([o for o in o2 if o[1] >= 8], key=lambda o: -o[0])
    print("перемешанный шифртекст: прошли", len(o2), "| лучший счёт:", "%.2f" % g2[0][0] if g2 else None)
    print("для справки: английский текст даёт в среднем около", "%.2f" % float(np.mean([Q[4*17576+0*676+18*26+19], Q[13*17576+14*676+17*26+19], Q[1*17576+4*676+17*26+11], Q[2*17576+11*676+14*26+2]])), "на четвёрку")
