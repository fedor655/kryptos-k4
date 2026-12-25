# -*- coding: utf-8 -*-
"""Три ключевых слова (период НОК > 97): одно слово известно (список слов со скульптуры),
два других - ЛЮБЫЕ периодические ключи с периодами 2..13. Точная проверка совместимости с подсказками.
Ключ_i = s*W[(i+o) mod |W|] + A[i mod L2] + B[i mod L3] (в индексах AZ или KA), 12 таблиц."""
import itertools, random, sys
CT = ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTT"
      "MZFPKWGDKZXTJCDIGKUHUAUEKCAR")
AZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"; KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
ALPH = {"AZ": AZ, "KA": KA}
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
POS = [s + j for s, w in CRIBS for j in range(len(w))]
PT = {s + j: ch for s, w in CRIBS for j, ch in enumerate(w)}
WORDS = """KRYPTOS PALIMPSEST ABSCISSA SHADOW FORCES LUCID MEMORY VIRTUALLY INVISIBLE DIGETAL DIGITAL
INTERPRETATU INTERPRETATION POSITION SOS RQ BERLIN CLOCK BERLINCLOCK EAST NORTHEAST EASTNORTHEAST LAYER TWO LAYERTWO
IQLUSION ILLUSION UNDERGRUUND UNDERGROUND DESPARATLY DESPERATELY HILL DYAHR YAR SANBORN SCHEIDT WEBSTER LANGLEY
EGYPT CAIRO CARTER TUTANKHAMUN WORLDCLOCK WELTZEITUHR ALEXANDERPLATZ URANIA MENGENLEHREUHR COMPASS LODESTONE
SHADOWFORCES LUCIDMEMORY TISYOURPOSITION VIRTUALLYINVISIBLE MASK ENIGMA CIA AGENCY NORTH WEST SOUTH QUARTZ PETRIFIED
SLOWLY IDBYROWS XLAYERTWO CANYOUSEEANYTHING WONDERFULTHINGS MESSAGE DELIVER KEY SECRET MATRIX""".split()

def keystreams(ct=CT):
    out = {}
    for typ, pa, ca in itertools.product(("vig", "beau", "var"), ("AZ", "KA"), ("AZ", "KA")):
        P, C = ALPH[pa], ALPH[ca]
        ks = []
        for i in POS:
            p, c = P.index(PT[i]), C.index(ct[i])
            ks.append((c - p) % 26 if typ == "vig" else (c + p) % 26 if typ == "beau" else (p - c) % 26)
        out[(typ, pa, ca)] = ks
    return out

def two_periodic_ok(r, L2, L3):
    """r_i = A[i mod L2] + B[i mod L3] разрешимо? (двудольный граф, потенциалы)"""
    parent = {}; off = {}
    def find(x):
        path = []
        while parent[x] != x:
            path.append(x); x = parent[x]
        # сжатие с накоплением смещений
        root = x
        acc = 0
        for n in reversed(path):
            acc = (acc + off[n]) % 26; off[n] = acc; parent[n] = root
        return root
    extra = 0
    for idx, i in enumerate(POS):
        a = ("a", i % L2); b = ("b", i % L3)
        for n in (a, b):
            if n not in parent: parent[n] = n; off[n] = 0
        ra, rb = find(a), find(b)
        # значение узла: a = t_root + off, b = -t_root + off (знак по доле)
        if ra == rb:
            extra += 1
            if (off[a] + off[b]) % 26 != r[idx] % 26: return False, extra
        else:
            # связать rb с ra: нужно off'[b] такое, что off[a] + off'[b] = r
            # корень rb (доля ?) получает смещение d: все узлы его компоненты сдвигаются согласованно
            # для простоты перевесим: значение узла x компоненты rb: val = sign(x)*t_rb + off[x]
            # t_rb выражаем через t_ra: sign(b)*t_rb + off[b] = r - (sign(a)*t_ra + off[a])
            # в двудольном графе sign(a)=+1, sign(b)=-1 всегда, поэтому t_rb = t_ra + (off[a] + off[b] - r)
            d = (off[a] + off[b] - r[idx]) % 26
            # узел x компоненты rb: val = sign*t_ra + sign*d + off[x]; сохраняем как смещение корня со знаком
            parent[rb] = ra; off[rb] = ("shift", d)
            # развернём лениво: пересчитаем смещения всех узлов компоненты rb
            for n in list(parent):
                if n is rb: continue
            # простая, не ленивая реализация ниже
            return None, None
    return True, extra

def two_periodic_ok_simple(r, L2, L3):
    """Простая точная реализация: обход в ширину по компонентам двудольного графа."""
    adj = {}
    for idx, i in enumerate(POS):
        a = ("a", i % L2); b = ("b", i % L3)
        adj.setdefault(a, []).append((b, r[idx])); adj.setdefault(b, []).append((a, r[idx]))
    val = {}; comps = 0
    for start in adj:
        if start in val: continue
        comps += 1; val[start] = 0; stack = [start]
        while stack:
            x = stack.pop()
            for y, rr in adj[x]:
                want = (rr - val[x]) % 26        # x + y = rr
                if y in val:
                    if val[y] != want: return False, 0
                else:
                    val[y] = want; stack.append(y)
    extra = len(POS) - (len(adj) - comps)
    return True, extra

def run(ct=CT, words=WORDS, minextra=5, verbose=True):
    hits = []
    KS = keystreams(ct)
    for (typ, pa, ca), ks in KS.items():
        for w in words:
            for ial, alph in ALPH.items():
                wv = [alph.index(ch) for ch in w]
                for o in range(len(w)):
                    for s in (1, -1):
                        r = [(ks[idx] - s * wv[(i + o) % len(w)]) % 26 for idx, i in enumerate(POS)]
                        for L2 in range(1, 14):
                            for L3 in range(L2, 14):
                                ok, extra = two_periodic_ok_simple(r, L2, L3)
                                if ok and extra >= minextra:
                                    hits.append((typ, pa, ca, w, ial, o, s, L2, L3, extra))
    return hits

if __name__ == "__main__":
    # 1) три известных слова, все смещения, знаки, индексы
    KS = keystreams()
    three = ["KRYPTOS", "PALIMPSEST", "ABSCISSA"]
    n3 = 0; tested3 = 0
    for (typ, pa, ca), ks in KS.items():
        for ials in itertools.product(("AZ", "KA"), repeat=3):
            vals = [[ALPH[a].index(ch) for ch in w] for a, w in zip(ials, three)]
            for o1 in range(7):
                for o2 in range(10):
                    for o3 in range(8):
                        for s in itertools.product((1, -1), repeat=3):
                            tested3 += 1
                            if all((s[0] * vals[0][(i + o1) % 7] + s[1] * vals[1][(i + o2) % 10] + s[2] * vals[2][(i + o3) % 8]) % 26 == ks[idx]
                                   for idx, i in enumerate(POS)):
                                n3 += 1; print("СОВПАДЕНИЕ:", typ, pa, ca, ials, o1, o2, o3, s)
    print("три известных слова KRYPTOS+PALIMPSEST+ABSCISSA: проверено", tested3, "совпадений", n3)
    # 2) одно известное слово + два произвольных периодических ключа
    hits = run()
    print("слов:", len(WORDS), "| совместимых (>= 5 избыточных проверок):", len(hits))
    from collections import Counter
    print("по числу избыточных проверок:", sorted(Counter(h[-1] for h in hits).items()))
    for h in sorted(hits, key=lambda x: -x[-1])[:25]: print("  ", h)
    # нулевая линия: перемешанный шифртекст
    rnd = random.Random(11); base = []
    for _ in range(3):
        s = list(CT); rnd.shuffle(s)
        hh = run("".join(s))
        base.append((len(hh), max([x[-1] for x in hh], default=0)))
    print("перемешанные шифртексты (число совместимых, наибольшая избыточность):", base)
