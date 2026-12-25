# -*- coding: utf-8 -*-
"""Kryptos K4, серия 22.12.2026: точные тесты семейств, которых не было в журнале.

T1  Криптограф Уитстона («часовой» шифр: внешнее кольцо 27+, внутреннее 26),
    ход стрелки по открытому тексту и по шифртексту, произвольный внутренний алфавит.
T2  Сумма/разность ДВУХ бегущих ключей из текстов скульптуры и тематических слов.
T3  «Почти периодический» ключ: минимальное окно разброса по классам вычетов.
T4  Генераторы: LCG x->(a*x+b) mod m, квадратичный x->x^2+c mod m.
T5  Синтез формул от номера позиции: a*u+b*v+c и a*u + произвольный периодический ключ.
T6  Периодический аффинный шифр c = a_j*p + b_j.
T10 Накопительный автоключ: приращение ключа = любая функция соседней буквы.

Запуск: python -X utf8 k4_batch_2212.py [t1 t2 ...]
"""
import itertools
import random
import string
import sys
import time

import numpy as np

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
CT = ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTT"
      "MZFPKWGDKZXTJCDIGKUHUAUEKCAR")
assert len(CT) == 97
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
CRIB = {s + i: ch for s, w in CRIBS for i, ch in enumerate(w)}
POS = sorted(CRIB)
PT_L = [CRIB[i] for i in POS]
CT_L = [CT[i] for i in POS]
NC = len(POS)

MODELS = {
    "Vig": lambda c, p: (c - p) % 26,
    "Beau": lambda c, p: (c + p) % 26,
    "VarB": lambda c, p: (p - c) % 26,
}
ALPHAS = {"AZ": AZ, "KA": KA}
TABLES = []
for mname, f in MODELS.items():
    for pa in ALPHAS:
        for ca in ALPHAS:
            TABLES.append((f"{mname}/{pa}>{ca}", f, ALPHAS[pa], ALPHAS[ca]))


def key_vec(f, PA, CA, pt=PT_L, ct=CT_L):
    return np.array([f(CA.index(c), PA.index(p)) for c, p in zip(ct, pt)], dtype=np.int64)


TARGETS = {name: key_vec(f, PA, CA) for name, f, PA, CA in TABLES}


def hdr(t):
    print("\n" + "=" * 78 + "\n" + t + "\n" + "=" * 78, flush=True)


# ----------------------------------------------------------------------------- texts
def quag3_decrypt(ct, key):
    out, j = [], 0
    for ch in ct:
        if ch == "?":
            continue
        out.append(KA[(KA.index(ch) - KA.index(key[j % len(key)])) % 26])
        j += 1
    return "".join(out)


from kryptos_text import LEFT, TABLEAU, MORSE  # noqa: E402

FULL = "".join(LEFT)
K1_CT = FULL[:63]
# K2 идёт до начала K3 (ENDYAHROHNLSRHEOCPTEOIBIDYSHNAIA...)
k3_start = FULL.index("ENDYAHROHNLSRHEOCPTEOIBIDYSHNAIA")
K2_CT = FULL[63:k3_start]
K1_PT = quag3_decrypt(K1_CT, "PALIMPSEST")
K2_PT = quag3_decrypt(K2_CT, "ABSCISSA")
K3_PT = ("SLOWLYDESPARATLYSLOWLYTHEREMAINSOFPASSAGEDEBRISTHATENCUMBEREDTHELOWERPARTOF"
         "THEDOORWAYWASREMOVEDWITHTREMBLINGHANDSIMADEATINYBREACHINTHEUPPERLEFTHANDCORNER"
         "ANDTHENWIDENINGTHEHOLEALITTLEIINSERTEDTHECANDLEANDPEEREDINTHEHOTAIRESCAPINGFROM"
         "THECHAMBERCAUSEDTHEFLAMETOFLICKERBUTPRESENTLYDETAILSOFTHEROOMWITHINEMERGEDFROM"
         "THEMISTXCANYOUSEEANYTHINGQ")
assert K1_PT.startswith("BETWEENSUBTLESHADING"), K1_PT
assert K2_PT.startswith("ITWASTOTALLYINVISIBLE"), K2_PT[:40]
PANEL = FULL.replace("?", "")
TAB_ROWS = "".join(r[1:] for r in TABLEAU[1:-1])
TAB_COLS = "".join("".join(r[1:][c] for r in TABLEAU[1:-1] if c < len(r) - 1) for c in range(30))
THEME_WORDS = """KRYPTOS PALIMPSEST ABSCISSA SHADOW FORCES LUCID MEMORY VIRTUALLY INVISIBLE DIGETAL
INTERPRETATIT TISYOURPOSITION SOS RQ BERLIN CLOCK BERLINCLOCK EAST NORTHEAST EASTNORTHEAST
WELTZEITUHR ALEXANDERPLATZ SANBORN SCHEIDT WEBSTER LANGLEY EGYPT CAIRO GIZA TUTANKHAMUN CARTER
CARNARVON PHARAOH PYRAMID SPHINX LUXOR THEBES NILE WALL BERLINWALL CHECKPOINT CHARLIE
BRANDENBURG REICHSTAG IQLUSION ILLUSION UNDERGRUUND UNDERGROUND DESPARATLY DESPERATELY LAYERTWO
IDBYROWS XLAYERTWO HILL YAR DYAHR EQUAL MATRIX MASK CIPHER SECRET HIDDEN MESSAGE DELIVER
COMPASS LODESTONE MAGNETIC FIELD NORTH SOUTH WEST POSITION CENTRAL INTELLIGENCE AGENCY CIA
MENGENLEHREUHR WORLDCLOCK WORLD TIME ZONE QUARTZ PETRIFIED WOOD COPPER GRANITE NINETEENEIGHTYSIX
NINETEENEIGHTYNINE NOVEMBER NINTH ANTIPODES CYRILLIC PROJECTOR MEDUSA TEN""".split()

TEXTS = {
    "K1pt": K1_PT, "K2pt": K2_PT, "K3pt": K3_PT, "K123pt": K1_PT + K2_PT + K3_PT,
    "K321pt": K3_PT + K2_PT + K1_PT, "PANEL": PANEL, "TAB_ROWS": TAB_ROWS, "TAB_COLS": TAB_COLS,
    "MORSE": MORSE, "K4ct": CT, "K4ct_x3": CT * 3,
}
for w in THEME_WORDS:
    TEXTS["rep:" + w] = (w * (200 // len(w) + 2))[:200 + len(w)]


# ============================================================================= T1
def wheat_rel(letters, order, No, breaks):
    """relative inner index for a run of plaintext letters; breaks[j]=True => blank visited
    between letters j-1 and j."""
    a = {ch: order.index(ch) + 1 for ch in order}
    r = [0]
    for j in range(1, len(letters)):
        ap, ac = a[letters[j - 1]], a[letters[j]]
        if breaks and breaks[j]:
            d = ((0 - ap - 1) % No) + 1 + ((ac - 0 - 1) % No) + 1
        else:
            d = ((ac - ap - 1) % No) + 1
        r.append(r[-1] + d)
    return r


def bij_consistent(pairs):
    """pairs: list of (index mod 26, letter). True if index<->letter is a partial bijection."""
    f, g = {}, {}
    for i, ch in pairs:
        if f.setdefault(i, ch) != ch or g.setdefault(ch, i) != i:
            return False
    return True


def t1():
    hdr("T1. Криптограф Уитстона (внешнее кольцо No=27..31, внутреннее 26, любой внутренний алфавит)")
    orders = {"AZ": AZ, "ZA": AZ[::-1], "KA": KA, "AK": KA[::-1]}
    c1p, c2p = "EASTNORTHEAST", "BERLINCLOCK"
    c1c, c2c = CT[21:34], CT[63:74]
    n_cfg = n_c1 = n_all = 0
    for (oname, order), No in itertools.product(orders.items(), range(27, 32)):
        for b1, b2, b3 in itertools.product([0, 1], repeat=3):
            br1 = [False] * 13
            br1[4] = bool(b1)     # EAST|NORTH
            br1[9] = bool(b2)     # NORTH|EAST
            br2 = [False] * 11
            br2[6] = bool(b3)     # BERLIN|CLOCK
            n_cfg += 1
            r1 = wheat_rel(c1p, order, No, br1)
            if not bij_consistent([(x % 26, c) for x, c in zip(r1, c1c)]):
                continue
            n_c1 += 1
            r2 = wheat_rel(c2p, order, No, br2)
            for delta in range(26):
                pairs = [(x % 26, c) for x, c in zip(r1, c1c)] + \
                        [((x + delta) % 26, c) for x, c in zip(r2, c2c)]
                if bij_consistent(pairs):
                    n_all += 1
                    print("  СОВМЕСТИМО:", oname, No, (b1, b2, b3), "delta", delta)
    print(f"  ход по открытому тексту: конфигураций {n_cfg}, совместимы с EASTNORTHEAST {n_c1}, "
          f"с обеими подсказками {n_all}")
    # cipher-driven: p_i = M[cumulative index over ciphertext]
    n2 = ok2 = 0
    for (oname, order), No in itertools.product(orders.items(), range(27, 32)):
        for src_name, src in (("CT", CT), ("CT_rev", CT[::-1])):
            r = wheat_rel(src, order, No, None)
            if src_name == "CT_rev":
                r = r[::-1]
            n2 += 1
            if bij_consistent([(r[i] % 26, CRIB[i]) for i in POS]):
                ok2 += 1
                print("  СОВМЕСТИМО (ход по шифртексту):", oname, No, src_name)
    print(f"  ход по шифртексту: конфигураций {n2}, совместимых {ok2}")
    # control
    rnd = random.Random(1)
    M = list(AZ)
    rnd.shuffle(M)
    pt = "".join(rnd.choice("ETAOINSHRDLU") for _ in range(97))
    pt = pt[:21] + c1p + pt[34:63] + c2p + pt[74:]
    r = wheat_rel(pt, AZ, 27, None)
    ct = "".join(M[x % 26] for x in r)
    r1 = wheat_rel(c1p, AZ, 27, None)
    r2 = wheat_rel(c2p, AZ, 27, None)
    found = any(bij_consistent([(x % 26, c) for x, c in zip(r1, ct[21:34])] +
                               [((x + d) % 26, c) for x, c in zip(r2, ct[63:74])]) for d in range(26))
    print("  контроль (подложенный шифр Уитстона находится):", found)


# ============================================================================= T10
def t10():
    hdr("T10. Накопительный автоключ: k[i]-k[i-1] = f(соседняя буква), f произвольная")
    runs = [list(range(21, 34)), list(range(63, 74))]
    best = []
    for name, f, PA, CA in TABLES:
        k = {i: f(CA.index(CT[i]), PA.index(CRIB[i])) for i in POS}
        for xname, getx in (
            ("p[i]", lambda i: CRIB.get(i)), ("p[i-1]", lambda i: CRIB.get(i - 1)),
            ("p[i-2]", lambda i: CRIB.get(i - 2)), ("c[i]", lambda i: CT[i]),
            ("c[i-1]", lambda i: CT[i - 1]), ("c[i-2]", lambda i: CT[i - 2]),
            ("c[i+1]", lambda i: CT[i + 1] if i + 1 < 97 else None),
            ("p[i-1],c[i-1]", lambda i: (CRIB.get(i - 1), CT[i - 1]) if CRIB.get(i - 1) else None),
        ):
            for order in (1, 2):   # first / second difference
                groups = {}
                for run in runs:
                    for i in run[order:]:
                        if order == 1:
                            d = (k[i] - k[i - 1]) % 26
                        else:
                            d = (k[i] - 2 * k[i - 1] + k[i - 2]) % 26
                        x = getx(i)
                        if x is None:
                            continue
                        groups.setdefault(x, []).append(d)
                checks = sum(len(v) - 1 for v in groups.values())
                viol = sum(len(v) - 1 - (max(v.count(z) for z in set(v)) - 1) for v in groups.values())
                best.append((viol, -checks, name, xname, order, checks))
    best.sort()
    for viol, _, name, xname, order, checks in best[:8]:
        print(f"  {name:12s} x={xname:14s} разность {order}: проверок {checks}, нарушений {viol}")
    print("  совместимых (0 нарушений при >=3 проверках):",
          sum(1 for b in best if b[0] == 0 and b[5] >= 3))


# ============================================================================= T2
def t2():
    hdr("T2. Сумма/разность двух бегущих ключей (тексты скульптуры + повторяющиеся тематические слова)")
    span0, span1 = POS[0], POS[-1]
    posarr = np.array(POS)
    index = {}
    vecs = []      # (label, vector)
    for tname, text in TEXTS.items():
        for dname, tx in (("fwd", text), ("rev", text[::-1])):
            L = len(tx)
            for num_name, alpha in ALPHAS.items():
                arr = np.array([alpha.index(ch) for ch in tx], dtype=np.int64)
                for a in range(-span0, L - span1):
                    v = arr[a + posarr]
                    vecs.append(((tname, dname, num_name, a), v))
    print(f"  векторов ключа: {len(vecs)}")
    for lab, v in vecs:
        index.setdefault((v % 26).astype(np.uint8).tobytes(), []).append(lab)
    hits = 0
    for tabname, t in TARGETS.items():
        for lab, v in vecs:
            for sgn, sname in ((1, "A+B"), (-1, "B-A")):
                # k = A + B  -> B = t - A ;  k = B - A -> B = t + A
                res = ((t - sgn * v) % 26).astype(np.uint8).tobytes()
                if res in index:
                    for lab2 in index[res]:
                        if lab[0].startswith("K4ct") and lab2[0].startswith("K4ct"):
                            continue
                        hits += 1
                        if hits <= 20:
                            print("  СОВПАДЕНИЕ:", tabname, sname, lab, lab2)
    print(f"  пар (таблица x A x знак): {len(TARGETS) * len(vecs) * 2}, совпадений: {hits}")
    # single running key exact (sanity: nothing expected)
    single = sum(1 for tabname, t in TARGETS.items() if (t % 26).astype(np.uint8).tobytes() in index)
    print("  одиночный ключ (для полноты):", single)
    # control
    rnd = random.Random(7)
    la, va = rnd.choice(vecs)
    lb, vb = rnd.choice(vecs)
    t = (va + vb) % 26
    res = ((t - va) % 26).astype(np.uint8).tobytes()
    print("  контроль (подложенная пара находится):", res in index and lb in index[res])


# ============================================================================= T3
def min_window(vals):
    """minimal circular arc (number of steps) covering all residues in vals (mod 26)."""
    s = sorted(set(v % 26 for v in vals))
    if len(s) == 1:
        return 0
    gaps = [(s[(i + 1) % len(s)] - s[i]) % 26 for i in range(len(s))]
    return 26 - max(gaps)


def t3():
    hdr("T3. «Почти периодический» ключ: окно разброса W(L) = max по классам вычетов мин. дуги")
    rnd = np.random.default_rng(5)
    NSIM = 4000
    sims = rnd.integers(0, 26, size=(NSIM, NC))
    Ls = list(range(2, 41))

    def wl(vec, L):
        cls = {}
        for pos, v in zip(POS, vec):
            cls.setdefault(pos % L, []).append(int(v))
        return max(min_window(v) for v in cls.values())

    simW = {L: np.array([wl(sims[s], L) for s in range(NSIM)]) for L in Ls}
    allmin = []
    rows = []
    for name, t in TARGETS.items():
        for L in Ls:
            w = wl(t, L)
            p = float((simW[L] <= w).mean())
            rows.append((p, name, L, w))
    rows.sort()
    for p, name, L, w in rows[:10]:
        print(f"  {name:12s} L={L:2d}  окно={w:2d}  P(случайно <= окна)={p:.4f}")
    # global look-elsewhere: distribution of min p over L for random vectors (one table)
    pmat = np.zeros((NSIM, len(Ls)))
    for j, L in enumerate(Ls):
        srt = np.sort(simW[L])
        pmat[:, j] = np.searchsorted(srt, simW[L], side="right") / NSIM
    minp = pmat.min(axis=1)
    best_p = rows[0][0]
    print(f"  лучшее p = {best_p:.4f}; доля случайных ключей с таким же или меньшим min-p "
          f"(одна таблица, {len(Ls)} периодов): {float((minp <= best_p).mean()):.3f} "
          f"(таблиц у нас 12 -> поправка ещё ~x12)")


# ============================================================================= T4
def t4():
    hdr("T4. Генераторы ключа: LCG x->(a*x+b) mod m и квадратичный x->(x^2+c) mod m, ключ = x mod 26")
    tg = {n: (t % 26).astype(np.int64) for n, t in TARGETS.items()}
    steps = POS[-1] - POS[0]
    rel = [p - POS[0] for p in POS]
    hits = 0
    tested = 0
    t0 = time.time()
    for m in range(2, 131):
        a, b, x = np.meshgrid(np.arange(m), np.arange(m), np.arange(m), indexing="ij")
        a, b, x = a.ravel(), b.ravel(), x.ravel()
        tested += a.size
        alive = {n: np.ones(a.size, dtype=bool) for n in tg}
        cur = x.copy()
        j = 0
        for s in range(steps + 1):
            if s == rel[j]:
                km = cur % 26
                for n in tg:
                    alive[n] &= (km == tg[n][j])
                j += 1
                if j == NC:
                    break
            cur = (a * cur + b) % m
        for n in tg:
            if alive[n].any():
                for idx in np.nonzero(alive[n])[0][:5]:
                    hits += 1
                    print("  СОВПАДЕНИЕ LCG:", n, "m", m, "a", a[idx], "b", b[idx], "x0", x[idx])
    print(f"  LCG: m=2..130, состояний {tested:,} x 12 таблиц, совпадений {hits}  ({time.time()-t0:.0f} c)")
    hits = 0
    tested = 0
    for m in range(2, 1200):
        c, x = np.meshgrid(np.arange(m), np.arange(m), indexing="ij")
        c, x = c.ravel(), x.ravel()
        tested += c.size
        alive = {n: np.ones(c.size, dtype=bool) for n in tg}
        cur = x.copy()
        j = 0
        for s in range(steps + 1):
            if s == rel[j]:
                km = cur % 26
                for n in tg:
                    alive[n] &= (km == tg[n][j])
                j += 1
                if j == NC:
                    break
            cur = (cur * cur + c) % m
        for n in tg:
            if alive[n].any():
                hits += 1
                print("  СОВПАДЕНИЕ QCG:", n, "m", m)
    print(f"  квадратичный: m=2..1199, состояний {tested:,} x 12 таблиц, совпадений {hits}")
    # affine recurrence on the key itself mod 26: k[i+1] = a*k[i] + b
    ok = 0
    for n, t in tg.items():
        for a in range(26):
            for b in range(26):
                good = all((a * t[j] + b) % 26 == t[j + 1] for j in range(NC - 1)
                           if POS[j + 1] == POS[j] + 1)
                ok += good
    print("  рекуррентный ключ k[i+1]=a*k[i]+b mod 26: совместимых", ok)


# ============================================================================= T5
def base_vectors():
    """dict: label -> integer vector over the 24 crib positions (not reduced)."""
    out = {}
    n0 = np.array(POS, dtype=object)            # python ints (big numbers safe)
    rows, cols = [], []
    for i in POS:
        if i < 4:
            rows.append(24)
            cols.append(27 + i)
        else:
            rows.append(25 + (i - 4) // 31)
            cols.append((i - 4) % 31)
    rows = np.array(rows, dtype=object)
    cols = np.array(cols, dtype=object)

    def add(label, v):
        out[label] = np.array([int(x) % 26 for x in v], dtype=np.int64)

    for base_name, n in (("n0", n0), ("n1", n0 + 1), ("abs", n0 + 768), ("absq", n0 + 772)):
        add(f"{base_name}", n)
        add(f"{base_name}^2", n * n)
        add(f"{base_name}^3", n * n * n)
        add(f"T({base_name})", n * (n + 1) // 2)
        add(f"tet({base_name})", n * (n + 1) * (n + 2) // 6)
        add(f"digsum({base_name})", [sum(map(int, str(int(x)))) for x in n])
        add(f"units({base_name})", [int(x) % 10 for x in n])
        add(f"tens({base_name})", [int(x) // 10 % 10 for x in n])
        add(f"rev({base_name})", [int(str(int(x))[::-1]) for x in n])
        add(f"bits({base_name})", [bin(int(x)).count("1") for x in n])
        for b in range(3, 13):
            def ds(x, b=b):
                s = 0
                x = int(x)
                while x:
                    s += x % b
                    x //= b
                return s
            add(f"digsum_b{b}({base_name})", [ds(x) for x in n])
    for m in range(2, 98):
        for s in range(m):
            add(f"(n+{s})%{m}", (n0 + s) % m)
    for m in range(2, 61):
        for s in range(m):
            add(f"(n+{s})//{m}", (n0 + s) // m)
    for m in range(27, 129):
        for s in range(m):
            add(f"((n+{s})^2)%{m}", ((n0 + s) * (n0 + s)) % m)
            add(f"((n+{s})^3)%{m}", ((n0 + s) * (n0 + s) * (n0 + s)) % m)
            add(f"T(n+{s})%{m}", ((n0 + s) * (n0 + s + 1) // 2) % m)
    for m in range(27, 129):
        for g in range(2, m):
            add(f"{g}^n%{m}", [pow(g, int(x), m) for x in n0])
    for m in range(2, 201):
        for seed in ((0, 1), (1, 1), (2, 1), (1, 3)):
            f = [seed[0] % m, seed[1] % m]
            while len(f) < 100:
                f.append((f[-1] + f[-2]) % m)
            add(f"fib{seed}%{m}", [f[int(x)] for x in n0])
    for b in range(2, 31):
        for a in range(1, 4 * b):
            if a % b:
                add(f"floor(n*{a}/{b})", (n0 * a) // b)
                add(f"floor(n^2*{a}/{b})", (n0 * n0 * a) // b)
    for m1 in range(2, 32):
        for m2 in range(m1, 32):
            add(f"(n%{m1})*(n%{m2})", (n0 % m1) * (n0 % m2))
        add(f"n*(n%{m1})", n0 * (n0 % m1))
        add(f"(n%{m1})^2", (n0 % m1) ** 2)
        add(f"(n//{m1})*(n%{m1})", (n0 // m1) * (n0 % m1))
        add(f"(n//{m1})^2", (n0 // m1) ** 2)
    add("row", rows)
    add("col", cols)
    add("row*col", rows * cols)
    add("col^2", cols * cols)
    add("row^2", rows * rows)
    add("row*31+col", rows * 31 + cols)
    primes = [p for p in range(2, 700) if all(p % q for q in range(2, int(p ** 0.5) + 1))]
    add("prime(n)", [primes[int(x)] for x in n0])
    add("prime(n)^2", [primes[int(x)] ** 2 for x in n0])
    return out


def t5():
    hdr("T5. Синтез формул от позиции: t = a*u + b*v + c  и  t = a*u + периодический ключ (L<=17)")
    t0 = time.time()
    bv = base_vectors()
    labels = list(bv)
    U = np.stack([bv[l] for l in labels])            # (M, 24)
    # dedupe up to affine normalisation is not needed; plain dedupe
    _, uniq = np.unique(U, axis=0, return_index=True)
    uniq.sort()
    U = U[uniq]
    labels = [labels[i] for i in uniq]
    M = U.shape[0]
    print(f"  базовых векторов: {M}")
    mult = np.arange(1, 26, dtype=np.int64)
    AU = (U[:, None, :] * mult[None, :, None]) % 26      # (M, 25, 24)
    AUf = AU.reshape(-1, NC)
    norm = (AUf - AUf[:, :1]) % 26                       # normalise away the constant
    nb = norm.astype(np.uint8)
    table = {}
    raw = nb.tobytes()
    for r in range(nb.shape[0]):
        table.setdefault(raw[r * NC:(r + 1) * NC], r)
    zero = bytes(NC)
    hits1 = hits2 = 0
    for tabname, t in TARGETS.items():
        tn = ((t - t[0]) % 26).astype(np.uint8).tobytes()
        if tn in table:
            hits1 += 1
            r = table[tn]
            print("  СОВПАДЕНИЕ a*u+c:", tabname, labels[r // 25], "a=", r % 25 + 1)
        # two-term: t - a*u - c' == b*v
        res = (t[None, :] - AUf) % 26
        res = ((res - res[:, :1]) % 26).astype(np.uint8)
        rawr = res.tobytes()
        for r in range(res.shape[0]):
            key = rawr[r * NC:(r + 1) * NC]
            if key == zero:
                continue
            r2 = table.get(key)
            if r2 is not None:
                hits2 += 1
                if hits2 <= 20:
                    print("  СОВПАДЕНИЕ a*u+b*v+c:", tabname, labels[r // 25], "a=", r % 25 + 1,
                          "|", labels[r2 // 25], "b=", r2 % 25 + 1)
    print(f"  одночленных совпадений {hits1}, двучленных {hits2}  ({time.time()-t0:.0f} c)")
    # formula + arbitrary periodic key
    posarr = np.array(POS)
    hits3 = 0
    AU0 = np.concatenate([np.zeros((1, NC), dtype=np.int64), AUf])   # row 0 = pure periodic (sanity)
    for tabname, t in TARGETS.items():
        res = (t[None, :] - AU0) % 26
        for L in range(1, 18):
            ok = np.ones(res.shape[0], dtype=bool)
            first = {}
            for j, p in enumerate(posarr):
                r = int(p % L)
                if r in first:
                    ok &= res[:, j] == res[:, first[r]]
                else:
                    first[r] = j
            if ok.any():
                for r in np.nonzero(ok)[0][:5]:
                    hits3 += 1
                    lab = "(чисто периодический)" if r == 0 else f"{labels[(r-1)//25]} a={(r-1)%25+1}"
                    if hits3 <= 30:
                        print("  СОВПАДЕНИЕ формула+период:", tabname, "L=", L, lab)
    print(f"  формула + периодический ключ L=1..17: совпадений {hits3}  ({time.time()-t0:.0f} c)")
    # control: planted key = 3*T(n1) + periodic(7)
    rnd = np.random.default_rng(3)
    per = rnd.integers(0, 26, 7)
    planted = (3 * bv["T(n1)"] + per[posarr % 7]) % 26
    res = (planted[None, :] - AU0) % 26
    L = 7
    ok = np.ones(res.shape[0], dtype=bool)
    first = {}
    for j, p in enumerate(posarr):
        r = int(p % L)
        if r in first:
            ok &= res[:, j] == res[:, first[r]]
        else:
            first[r] = j
    print("  контроль (подложенное 3*T(n)+период 7 находится):", bool(ok.any()))


# ============================================================================= T6
def t6():
    hdr("T6. Периодический аффинный шифр c = a_j*p + b_j (a обратимо), период L=1..40")
    units = [a for a in range(26) if a % 2 and a != 13]
    rnd = random.Random(11)

    def passes(ptl, ctl, PA, CA, L):
        cls = {}
        for pos, p, c in zip(POS, ptl, ctl):
            cls.setdefault(pos % L, []).append((PA.index(p), CA.index(c)))
        for pairs in cls.values():
            if len(pairs) < 2:
                continue
            if not any(all((a * p + b) % 26 == c for p, c in pairs)
                       for a in units for b in [(pairs[0][1] - a * pairs[0][0]) % 26]):
                return False
        return True

    for pa in ALPHAS:
        for ca in ALPHAS:
            good = [L for L in range(1, 41) if passes(PT_L, CT_L, ALPHAS[pa], ALPHAS[ca], L)]
            # null: random cipher letters
            null = []
            for L in range(1, 41):
                cnt = 0
                for _ in range(300):
                    rc = [rnd.choice(AZ) for _ in CT_L]
                    cnt += passes(PT_L, rc, ALPHAS[pa], ALPHAS[ca], L)
                null.append(cnt / 300)
            print(f"  {pa}>{ca}: совместимые периоды {good}")
            print("        доля случайных шифртекстов, проходящих тест, для этих периодов:",
                  [round(null[L - 1], 2) for L in good])


TESTS = {"t1": t1, "t10": t10, "t2": t2, "t3": t3, "t6": t6, "t4": t4, "t5": t5}

if __name__ == "__main__":
    which = sys.argv[1:] or list(TESTS)
    print("K4 шифртекст:", CT)
    for n, t in TARGETS.items():
        print(f"  {n:12s}", "".join(AZ[x] for x in t[:13]), "".join(AZ[x] for x in t[13:]))
    for w in which:
        TESTS[w]()
