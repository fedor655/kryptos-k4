# -*- coding: utf-8 -*-
"""Шифр Хилла с блоком n = 5..7 (и аффинный вариант). Шифртекст известен целиком, поэтому КАЖДАЯ известная буква открытого текста
даёт линейное уравнение на одну строку матрицы расшифрования: сумма d[k][j] * c[блок][j] (+ e[k]) = p. Строки решаются по отдельности
(по модулям 2 и 13), затем строки собираются лучом с оценкой по языковой модели. Один процесс, numpy.
  python k4_hill_rows.py [n ...]"""
import sys, itertools, random, json
import numpy as np
from k4_polyphonic import CT, AZ, KA, POS, PT
from k4_freephase_q import nullspace

Q = np.fromfile("quadgrams_big.f32", dtype=np.float32).reshape(26, 26, 26, 26).astype(np.float64)   # log10
P4 = 10.0 ** Q; P4 /= P4.sum()
P3 = P4.sum(axis=3); P2 = P3.sum(axis=2); P1 = P2.sum(axis=1)
L1, L2, L3, L4 = np.log10(P1), np.log10(P2 + 1e-12), np.log10(P3 + 1e-12), np.log10(P4 + 1e-14)
P4r = P4.transpose(3, 2, 1, 0); P3r = P4r.sum(axis=3); P2r = P3r.sum(axis=2)
R2, R3, R4 = np.log10(P2r + 1e-12), np.log10(P3r + 1e-12), np.log10(P4r + 1e-14)

def solve_row(eqs, nvar):
    """eqs: список (коэффициенты, правая часть) по модулю 26. Возвращает массив всех решений (или None)."""
    if not eqs: return None
    A = [[int(x) for x in c] for c, _ in eqs]; b = [int(r) for _, r in eqs]
    p13, b13 = nullspace([[x % 13 for x in r] for r in A], [x % 13 for x in b], nvar, 13)
    p2, b2 = nullspace([[x % 2 for x in r] for r in A], [x % 2 for x in b], nvar, 2)
    if p13 is None or p2 is None: return None
    if 13 ** len(b13) * 2 ** len(b2) > 3_000_000: return "много"
    s13 = np.array([p13], dtype=np.int64)
    for v in b13:
        s13 = (s13[:, None, :] + np.arange(13)[None, :, None] * np.array(v)[None, None, :]).reshape(-1, nvar) % 13
    s2 = np.array([p2], dtype=np.int64)
    for v in b2:
        s2 = (s2[:, None, :] + np.arange(2)[None, :, None] * np.array(v)[None, None, :]).reshape(-1, nvar) % 2
    full = (s13[:, None, :] * 14 + s2[None, :, :] * 13).reshape(-1, nvar) % 26
    return full

def attack(ct, n, ph, alph_p, alph_c, off, affine, K=4000, beam=30000, truth=None, backward=False):
    """возвращает (статус, лучший текст, оценка). Блоки: позиции i с одинаковым (i + ph) // n; неполные блоки не расшифровываются."""
    N = len(ct); blocks = {}
    for i in range(N): blocks.setdefault((i + ph) // n, []).append(i)
    full = [b for b in blocks.values() if len(b) == n]
    C = np.array([[alph_c.index(ct[i]) + off for i in b] for b in full], dtype=np.int64)        # блоки шифртекста
    nvar = n + (1 if affine else 0)
    rows = []
    for k in range(n):
        eqs = []
        for bi, b in enumerate(full):
            i = b[k]
            if i in PT: eqs.append((list(C[bi]) + ([1] if affine else []), alph_p.index(PT[i]) + off))
        sol = solve_row(eqs, nvar)
        if sol is None: return "противоречие", None, None
        if isinstance(sol, str): return "слишком много решений", None, None
        dec = (sol[:, :n] @ C.T + (sol[:, n:n + 1] if affine else 0) - off) % 26               # кандидаты x блоки -> индекс буквы
        dec = np.vectorize(lambda v: AZ.index(alph_p[v]))(dec) if alph_p is not AZ else dec
        uni = L1[dec].sum(axis=1); order = np.argsort(-uni)[:K]
        rows.append(dec[order])
    # луч по строкам: состояние - выбранные кандидаты для строк 0..r; оценка - n-граммы внутри блоков
    if backward: rows = rows[::-1]
    L2, L3, L4 = (R2, R3, R4) if backward else (globals()['L2'], globals()['L3'], globals()['L4'])
    cur = rows[0][:, None, :]                                    # (состояния, выбранных строк, блоки)
    score = L1[rows[0]].sum(axis=1)
    for r in range(1, n):
        cand = rows[r]; S, Kc = cur.shape[0], cand.shape[0]
        chunk = max(1, int(3e6 // (Kc * cand.shape[1])))           # не больше ~25 МБ на кусок
        bs, bi_s, bi_c = [], [], []
        for s0 in range(0, S, chunk):
            cu = cur[s0:s0 + chunk]
            if r == 1:   add = L2[cu[:, 0, :][:, None, :], cand[None, :, :]] - L1[cu[:, 0, :]][:, None, :]
            elif r == 2: add = L3[cu[:, 0, :][:, None, :], cu[:, 1, :][:, None, :], cand[None, :, :]] - L2[cu[:, 0, :], cu[:, 1, :]][:, None, :]
            else:        add = L4[cu[:, r - 3, :][:, None, :], cu[:, r - 2, :][:, None, :], cu[:, r - 1, :][:, None, :], cand[None, :, :]] - L3[cu[:, r - 3, :], cu[:, r - 2, :], cu[:, r - 1, :]][:, None, :]
            tot = (score[s0:s0 + chunk, None] + add.sum(axis=2)).ravel()
            kk = min(beam, tot.size); idx = np.argpartition(-tot, kk - 1)[:kk]
            bs.append(tot[idx]); bi_s.append(s0 + idx // Kc); bi_c.append(idx % Kc)
        bs = np.concatenate(bs); bi_s = np.concatenate(bi_s); bi_c = np.concatenate(bi_c)
        keep = np.argsort(-bs)[:beam]
        cur = np.concatenate([cur[bi_s[keep]], cand[bi_c[keep]][:, None, :]], axis=1); score = bs[keep]
        if truth is not None:
            trm = np.array([[AZ.index(truth[b[(n - 1 - k) if backward else k]]) for b in full] for k in range(r + 1)])
            hit = np.where((cur == trm[None, :, :]).all(axis=(1, 2)))[0]
            print(f"      строк {r + 1}: кандидатов в строке {Kc}, истина в луче: {'место ' + str(int(hit[0]) + 1) if len(hit) else 'НЕТ'}", flush=True)
    # полный текст: добавить связи между блоками и выбрать лучший по четырёхбуквенной модели
    import q4p8_driver as D
    best = (-1e9, None, None)
    for s_ in range(min(cur.shape[0], 400)):
        txt = ["?"] * N
        for bi, b in enumerate(full):
            for k in range(n): txt[b[k]] = AZ[cur[s_, (n - 1 - k) if backward else k, bi]]
        t = "".join(txt); core = t.strip("?")
        w = D.wordscore(core) / max(len(core), 1)
        if w > best[0]: best = (w, t, float(score[s_]))
    return "решения есть", best[1], best[0]

def hill_encrypt(p, n, ph, M, bvec, rnd):
    N = len(p); out = list(p)
    blocks = {}
    for i in range(N): blocks.setdefault((i + ph) // n, []).append(i)
    for b in blocks.values():
        if len(b) < n:
            for i in b: out[i] = AZ[rnd.randrange(26)]
            continue
        v = (M @ np.array([AZ.index(p[i]) for i in b]) + bvec) % 26
        for k, i in enumerate(b): out[i] = AZ[int(v[k])]
    return "".join(out)

def rand_invertible(n, rnd):
    from math import gcd
    while True:
        M = np.array([[rnd.randrange(26) for _ in range(n)] for _ in range(n)], dtype=np.int64)
        d = int(round(np.linalg.det(M.astype(float)))) if n <= 4 else None
        # определитель по модулю 26 считаем точно (Баре́йс слишком длинно) - через проверку обратимости по модулям 2 и 13
        ok = True
        for q in (2, 13):
            A = [[int(x) % q for x in r] for r in M]; rank = 0
            for c in range(n):
                pv = next((r for r in range(rank, n) if A[r][c]), None)
                if pv is None: continue
                A[rank], A[pv] = A[pv], A[rank]; inv = pow(A[rank][c], -1, q)
                A[rank] = [(x * inv) % q for x in A[rank]]
                for r in range(n):
                    if r != rank and A[r][c]: f = A[r][c]; A[r] = [(x - f * y) % q for x, y in zip(A[r], A[rank])]
                rank += 1
            if rank < n: ok = False
        if ok: return M

if __name__ == "__main__":
    BACK = 'back' in sys.argv; ns = [int(x) for x in sys.argv[1:] if x.isdigit()] or [5, 6]
    passages = json.load(open("q4p8_passages.json")); rnd = random.Random(21)
    for n in ns:
        print(f"=== блок {n} ===", flush=True)
        # контроль: настоящие шифровки Хилла с теми же подсказками
        okc = 0; totc = 0
        for trial in range(6):
            p = list(passages[trial]);
            for i, ch in PT.items(): p[i] = ch
            p = "".join(p); ph = rnd.randrange(n); M = rand_invertible(n, rnd)
            aff = trial % 2 == 1 and n <= 5
            bv = np.array([rnd.randrange(26) for _ in range(n)], dtype=np.int64) if aff else np.zeros(n, dtype=np.int64)
            c = hill_encrypt(p, n, ph, M, bv, rnd)
            st, txt, sc = attack(c, n, ph, AZ, AZ, 0, aff, backward=BACK)
            good = sum(1 for a, b in zip(txt or "", p) if a == b) if txt else 0
            totc += 1; okc += good >= 80
            print(f"  контроль {trial} ({'аффинный' if aff else 'линейный'}, фаза {ph}): {st}, совпало {good}/97, оценка {sc if sc is None else round(sc, 2)}", flush=True)
        res = []
        for ph in range(n):
            for (na, pa, ca) in (("AZ", AZ, AZ), ("KA", KA, KA)):
                for off in (0, 1):
                    for affine in ((False, True) if n <= 5 else (False,)):
                        if affine and off: continue
                        st, txt, sc = attack(CT, n, ph, pa, ca, off, affine, backward=BACK)
                        res.append((ph, na, off, affine, st, sc, txt))
        stat = {}
        for r in res: stat[r[4]] = stat.get(r[4], 0) + 1
        print("  K4:", stat)
        for r in sorted([r for r in res if r[5] is not None], key=lambda r: -r[5])[:4]:
            print(f"    фаза {r[0]}, {r[1]}, A={r[2]}, {'аффинный' if r[3] else 'линейный'}: оценка по словам {r[5]:.2f} на букву | {r[6]}")
