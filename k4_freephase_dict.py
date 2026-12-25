# -*- coding: utf-8 -*-
"""Quagmire I-IV с алфавитами из ключевых слов (как KRYPTOS: слово + остаток алфавита) и периодическим ключом,
фаза второй подсказки свободна (переставленные полосы или пропущенная/лишняя буква между подсказками).
Период 2..16, Виженер и Бофор.  Алфавиты: слово/AZ, AZ/слово, слово/слово, слово/KA, KA/слово."""
import sys, random
import numpy as np
from k4_polyphonic import CT, POS, PT
AZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"; KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"

def load_words():
    words = set()
    for fn in ("vocab.txt", "vocab_extra.txt", "vocab_wiki.txt", "vocab_surface.txt"):
        for line in open(fn, encoding="utf-8"):
            w = line.split("\t")[0].split()[0].strip().upper() if line.strip() else ""
            if 3 <= len(w) <= 20 and w.isalpha() and w.isascii(): words.add(w)
    from k4_triple import WORDS as SW
    return sorted(words | set(SW))

def keyed(w, base=AZ):
    seen = []
    for ch in w + base:
        if ch not in seen: seen.append(ch)
    return "".join(seen)

def run(ct, alphs, names, maxL=16, minred=6):
    N = len(alphs)
    idx = np.zeros((N, 26), dtype=np.int16)          # idx[n, буква] = место буквы в алфавите n
    for n, a in enumerate(alphs):
        for p, ch in enumerate(a): idx[n, ord(ch) - 65] = p
    pl = np.array([ord(PT[i]) - 65 for i in POS]); cl = np.array([ord(ct[i]) - 65 for i in POS])
    azp = pl; azc = cl
    kap = np.array([KA.index(PT[i]) for i in POS]); kac = np.array([KA.index(ct[i]) for i in POS])
    P = {"слово": idx[:, pl], "AZ": np.broadcast_to(azp, (N, 24)), "KA": np.broadcast_to(kap, (N, 24))}
    C = {"слово": idx[:, cl], "AZ": np.broadcast_to(azc, (N, 24)), "KA": np.broadcast_to(kac, (N, 24))}
    hits = []
    plans = {}
    for L in range(2, maxL + 1):
        for d in range(L):
            slot = {}
            for j, i in enumerate(POS): slot.setdefault((i + (d if i >= 63 else 0)) % L, []).append(j)
            pairs = [(g[0], g[t]) for g in slot.values() for t in range(1, len(g))]
            if len(pairs) >= minred: plans[(L, d)] = pairs
    for pa, ca in (("слово", "AZ"), ("AZ", "слово"), ("слово", "слово"), ("слово", "KA"), ("KA", "слово")):
        for typ in ("vig", "beau"):
            kv = (C[ca] - P[pa]) % 26 if typ == "vig" else (C[ca] + P[pa]) % 26
            for (L, d), pairs in plans.items():
                a = np.array([x for x, _ in pairs]); b = np.array([y for _, y in pairs])
                ok = np.all(kv[:, a] == kv[:, b], axis=1)
                for n in np.nonzero(ok)[0]:
                    hits.append((names[n], pa, ca, typ, L, d, len(pairs)))
    return hits

if __name__ == "__main__":
    words = load_words()
    alphs = [keyed(w) for w in words]
    # ещё: слово + остаток в порядке KA, и алфавит задом наперёд
    alphs2 = [keyed(w, KA) for w in words]; alphs3 = [a[::-1] for a in alphs]
    allA = alphs + alphs2 + alphs3
    names = words + [w + "/KA" for w in words] + [w + "/обратный" for w in words]
    print("слов:", len(words), "| алфавитов:", len(allA), flush=True)
    h = run(CT, allA, names)
    print("K4: совместимых (>= 6 избыточных проверок):", len(h))
    for x in h[:40]: print("  ", x)
    rnd = random.Random(8); tot = 0
    for _ in range(3):
        s = list(CT); rnd.shuffle(s); tot += len(run("".join(s), allA, names))
    print("3 перемешанных шифртекста: совместимых", tot)
    # контроль: KRYPTOS-алфавит (Q3), ключ ABSCISSA (период 8), пропущена одна буква между подсказками
    pt = "THEDEADDROPLIESJUSTTOEASTNORTHEASTOFTHESQUAREANDSOUTHOFTHEGREATXBERLINCLOCKWHEREALLTHECROWDSGATHER"
    key = "ABSCISSA"
    full = "".join(KA[(KA.index(p) + KA.index(key[i % 8])) % 26] for i, p in enumerate(pt))
    ctl = full[:50] + full[51:]                    # выпала буква № 51 -> вторая подсказка снова на местах 64..74
    assert len(ctl) == 97 and all(pt[:50] + pt[51:] == (pt[:50] + pt[51:]) for _ in [0])
    ptl = pt[:50] + pt[51:]
    assert ptl[21:34] == "EASTNORTHEAST" and ptl[63:74] == "BERLINCLOCK", (ptl[21:34], ptl[63:74])
    hc = run(ctl, allA, names)
    print("контроль (KRYPTOS + ABSCISSA, выпала одна буква): найдено", [x for x in hc if x[0].startswith("KRYPTOS")][:4], "| всего", len(hc))
