# -*- coding: utf-8 -*-
"""«Достаточно уметь читать»: решённые K1-K3 как кодовая книга пар (буква шифра, буква текста на том же месте).
Расшифровка K4 без параметров: для каждой буквы шифра K4 найти её в шифре K1-K3 и прочесть букву открытого текста на том же месте.
Правило А («бегущий указатель»): следующее вхождение буквы после указателя (по кругу). Правило Б: k-е вхождение буквы в K4 -> k-е вхождение в книге.
Правило В: k-е вхождение, считая от стартовой точки по кругу. Все стартовые точки, оба направления, обе роли (шифр->текст и текст->шифр)."""
import io, contextlib
from k4_polyphonic import CT, AZ, PT
with contextlib.redirect_stdout(io.StringIO()): import k4_polyphonic3 as P3
clean = lambda t: "".join(ch for ch in t if ch in AZ)
P = clean(P3.TEXTS["K1-K3 откр."]); C = clean(P3.TEXTS["K1-K3 шифр"]); assert len(P) == len(C) == 768
POSN = sorted(PT)
books = {"K1-K3": (C, P), "K1": (C[:63], P[:63]), "K2": (C[63:432], P[63:432]), "K3": (C[432:], P[432:]), "K1-K2": (C[:432], P[:432])}
def score(out): return sum(1 for i in POSN if out[i] == PT[i])
best = (0, None); tested = 0
for bname, (c0, p0) in books.items():
    for role, (src, dst) in (("шифр->текст", (c0, p0)), ("текст->шифр", (p0, c0))):
        for rev in (False, True):
            s, d = (src[::-1], dst[::-1]) if rev else (src, dst); n = len(s)
            occ = {ch: [j for j in range(n) if s[j] == ch] for ch in AZ}
            for start in range(n):
                # правило А: бегущий указатель
                ptr = start; out = []
                for ch in CT:
                    if not occ[ch]: out.append("?"); continue
                    j = next((x for x in occ[ch] if x >= ptr), occ[ch][0]); out.append(d[j]); ptr = j + 1 if j + 1 < n else 0
                tested += 1; sc = score(out)
                if sc > best[0]: best = (sc, (bname, role, rev, "А", start, "".join(out)))
                # правило В: k-е вхождение, считая от стартовой точки
                cnt = {}; out = []
                for ch in CT:
                    o = occ[ch]
                    if not o: out.append("?"); continue
                    first = next((x for x in range(len(o)) if o[x] >= start), 0); k = cnt.get(ch, 0); cnt[ch] = k + 1
                    out.append(d[o[(first + k) % len(o)]])
                tested += 1; sc = score(out)
                if sc > best[0]: best = (sc, (bname, role, rev, "В", start, "".join(out)))
print("вариантов:", tested, "| лучшее совпадение с подсказками:", best[0], "из 24")
print(best[1])
