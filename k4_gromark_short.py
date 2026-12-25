# -*- coding: utf-8 -*-
"""Gromark с ДВУМЯ неизвестными алфавитами: затравки длины 2 и 3 (все основания 3..16 и 26, все правила),
длины 7 - затравки из ключевых слов (порядок букв по алфавиту, номера букв по модулю основания).
Чётность цепочки: длина 2 -> период 3, длина 3 -> период 7, длина 5 -> период 21."""
import itertools, sys, time
from k4_gromark2 import consistent
from k4_gromark3 import expand

def rank_primer(word, base):
    order = sorted(range(len(word)), key=lambda i: (word[i], i))
    r = [0] * len(word)
    for n, i in enumerate(order): r[i] = (n + 1) % base
    return tuple(r)

if __name__ == "__main__":
    t0 = time.time(); total = []
    for L in (2, 3):
        for base in list(range(3, 17)) + [26]:
            for t in range(1, L):
                for sign in (1, -1):
                    surv = [p for p in itertools.product(range(base), repeat=L)
                            if any(p) and consistent(expand(p, base, t, sign))]
                    if surv:
                        print(f"основание {base:2d}, затравка {L}, правило d[n-{L}] {'+' if sign > 0 else '-'} d[n-{L - t}]: выжило {len(surv)} из {base ** L - 1}:",
                              [''.join(map(str, p)) if base <= 10 else p for p in surv][:12], flush=True)
                    total += [(base, L, t, sign, p) for p in surv]
    print("длины 2-3: всего выживших", len(total), "(%.0f c)" % (time.time() - t0), flush=True)
    # затравки из ключевых слов (любая длина 4..12), основания 10 и 26, два способа перевода букв в цифры
    words = set()
    for fn in ("vocab.txt", "vocab_extra.txt", "vocab_wiki.txt", "vocab_surface.txt"):
        for line in open(fn, encoding="utf-8"):
            w = line.split("\t")[0].split()[0].strip().upper() if line.strip() else ""
            if 4 <= len(w) <= 12 and w.isalpha() and w.isascii(): words.add(w)
    from k4_triple import WORDS as SW
    words |= {w for w in SW if 4 <= len(w) <= 12}
    AZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"; KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
    seen = set(); kw = []
    for w in sorted(words):
        L = len(w)
        cands = {("порядок", 10): rank_primer(w, 10),
                 ("A=1", 10): tuple((AZ.index(c) + 1) % 10 for c in w), ("A=0", 10): tuple(AZ.index(c) % 10 for c in w),
                 ("KA", 10): tuple(KA.index(c) % 10 for c in w), ("KA+1", 10): tuple((KA.index(c) + 1) % 10 for c in w),
                 ("A=0", 26): tuple(AZ.index(c) for c in w), ("KA", 26): tuple(KA.index(c) for c in w)}
        for (how, base), p in cands.items():
            for t in range(1, L):
                for sign in ((1, -1) if t == 1 else (1,)):
                    key = (base, p, t, sign)
                    if key in seen or not any(p): continue
                    seen.add(key)
                    if t > 1 and L > 7: continue
                    if consistent(expand(p, base, t, sign)): kw.append((w, how, base, t, sign, p))
    print("затравки из слов: проверено", len(seen), "| выжило", len(kw), "(%.0f c)" % (time.time() - t0))
    for x in kw[:60]: print("  ", x)
    with open("gromark_short_surv.txt", "w", encoding="utf-8") as f:
        for x in total: f.write(repr(x) + "\n")
        for x in kw: f.write(repr(x) + "\n")
