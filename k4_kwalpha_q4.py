# -*- coding: utf-8 -*-
"""«Маска»: ОДИН алфавит - по ключевому слову из словаря (слово + остаток по порядку / в обратном порядке), ВТОРОЙ - произвольный,
периодический ключ на периодах, не исключённых подсказками (13, 16, 19, 20, 23, 24, 26). Роль А: известен алфавит текста;
роль Б: известен алфавит шифра. Формы Виженера (y = x + k) и Бофора (y = k - x).
Подсказки связывают неизвестные (буквы второго алфавита и буквы ключа) разностями; структура связей не зависит от слова,
поэтому всё считается сразу для всех слов (numpy). Оценка - правдоподобие букв, расшифрованных ВНЕ подсказок.
  python k4_kwalpha_q4.py            - K4
  python k4_kwalpha_q4.py control    - контроль с подложенным текстом"""
import sys, json, random
import numpy as np
from k4_polyphonic import CT, AZ, KA, PT
Q = np.fromfile("quadgrams_big.f32", dtype=np.float32).reshape(26, 26, 26, 26).astype(np.float64)
P4 = 10.0 ** Q; P4 /= P4.sum(); P1 = P4.sum(axis=(1, 2, 3)); LLR1 = np.log2(P1 * 26)
POSN = sorted(PT)

def structure(L, role, ct, pt):
    """взвешенное объединение: узлы - буквы неизвестного алфавита (0..25) и слоты ключа (26..26+L-1); веса - векторы по 26 значениям известного алфавита"""
    parent = list(range(26 + L)); off = [np.zeros(26, dtype=np.int64) for _ in range(26 + L)]   # value(node) = value(root) + off.vals
    def find(a):
        path = []
        while parent[a] != a: path.append(a); a = parent[a]
        for n in reversed(path):
            if parent[n] != a: off[n] = off[n] + off[parent[n]]; parent[n] = a
        return a
    cons = []
    for i in sorted(pt):
        p, c = AZ.index(pt[i]), AZ.index(ct[i]); s = 26 + i % L
        # роль А: y(c) - k[s] = x(p) (известно);  роль Б: u(p) - k'[s] = y(c) (известно), u = sx*x, k' = -k
        a, known = (c, p) if role == "A" else (p, c)
        e = np.zeros(26, dtype=np.int64); e[known] = 1
        ra, rs = find(a), find(s)
        if ra == rs: cons.append(off[a] - off[s] - e)
        else: parent[ra] = rs; off[ra] = off[s] + e - off[a]
    for n in range(26 + L): find(n)
    return parent, off, cons

def evaluate(L, role, sx, V, alph_idx, ct, pt):
    """V: (n, 26) - место каждой буквы AZ в известном алфавите; alph_idx: (n, 26) - буква на каждом месте. Возвращает оценки и расшифровки."""
    n = V.shape[0]; parent, off, cons = structure(L, role, ct, pt)
    Vs = V if role == "B" else (sx * V) % 26         # роль А: известная величина sx*x(p)
    ok = np.ones(n, dtype=bool)
    for d in cons: ok &= ((Vs @ d) % 26 == 0)
    used = sorted({AZ.index(ct[i]) for i in pt} if role == "A" else {AZ.index(pt[i]) for i in pt})
    val = {u: (Vs @ off[u]) % 26 for u in used}
    for a in range(len(used)):
        for b in range(a + 1, len(used)):
            if parent[used[a]] == parent[used[b]]: ok &= (val[used[a]] != val[used[b]])
    score = np.zeros(n); cnt = 0; dec = np.full((n, len(ct)), -1, dtype=np.int16)
    for i in range(len(ct)):
        if i in pt: continue
        c = AZ.index(ct[i]); s = 26 + i % L; ks = (Vs @ off[s]) % 26
        if role == "A":
            if c not in used or parent[c] != parent[s]: continue
            x = (sx * (val[c] - ks)) % 26                      # место буквы текста в известном алфавите
            let = alph_idx[np.arange(n), x]; dec[:, i] = let; score += LLR1[let]; cnt += 1
        else:
            comp = [u for u in used if parent[u] == parent[s]]
            if not comp: continue
            w = (ks + V[:, c]) % 26                            # u(p) относительно корня
            hit = np.full(n, -1, dtype=np.int16)
            for u in comp: hit = np.where(val[u] == w, u, hit)
            mass = P1[comp].sum(); miss_llr = np.log2((1 - mass) / (1 - len(comp) / 26))
            score += np.where(hit >= 0, LLR1[np.maximum(hit, 0)], miss_llr); dec[:, i] = hit; cnt += 1
    score[~ok] = -1e9
    return score, dec, cnt, int(ok.sum())

def alphabets(words):
    seen = {}
    for w in words:
        k = "".join(dict.fromkeys(w))
        for rev in (False, True):
            rest = [ch for ch in (AZ[::-1] if rev else AZ) if ch not in k]; a = k + "".join(rest)
            seen.setdefault(a, w + ("/обр" if rev else ""))
    al = list(seen); V = np.array([[a.index(ch) for ch in AZ] for a in al], dtype=np.int64); idx = np.array([[AZ.index(ch) for ch in a] for a in al], dtype=np.int16)
    return al, [seen[a] for a in al], V, idx

def show(dec_row, ct, pt):
    return "".join(pt[i] if i in pt else (AZ[dec_row[i]] if dec_row[i] >= 0 else ".") for i in range(len(ct)))

if __name__ == "__main__":
    W = json.load(open("words_text8.json", encoding="utf-8"))["words"]
    words = ["KRYPTOS", "PALIMPSEST", "ABSCISSA", "BERLIN", "CLOCK", "SHADOW", "LUCID", "MEMORY", "SANBORN", "SCHEIDT", "LANGLEY", "WEBSTER"] + [w.upper() for w in W if w.isalpha() and 3 <= len(w) <= 20]
    al, names, V, idx = alphabets(words); print("алфавитов:", len(al), flush=True)
    if len(sys.argv) > 1 and sys.argv[1] == "control":
        passages = json.load(open("q4p8_passages.json")); rnd = random.Random(5)
        for t in range(6):
            L = [13, 13, 16, 19, 20, 23][t]; role = "AB"[t % 2]; sx = 1
            j = rnd.randrange(len(al)); known = al[j]; other = list(AZ); rnd.shuffle(other); key = [rnd.randrange(26) for _ in range(L)]
            p = list(passages[t]);
            for i in PT: p[i] = PT[i]
            X, Y = (known, other) if role == "A" else (other, known)
            c = "".join(Y[(X.index(ch) + key[i % L]) % 26] for i, ch in enumerate(p))
            sc, dec, cnt, nok = evaluate(L, role, sx, V, idx, c, PT)
            order = np.argsort(-sc); rank = int(np.where(order == j)[0][0]) + 1
            d = dec[j]; good = sum(1 for i in range(97) if i not in PT and d[i] >= 0 and AZ[d[i]] == p[i]); shown = sum(1 for i in range(97) if i not in PT and d[i] >= 0)
            print(f"контроль: период {L}, роль {role}, слово {names[j]}: место истины {rank} из {nok} прошедших; оценка {sc[j]:.1f} (следующая за ней чужая {sc[order[0 if rank > 1 else 1]]:.1f}); расшифровано вне подсказок {shown} букв, верно {good}", flush=True)
        sys.exit()
    rows = []
    for L in (13, 16, 19, 20, 23, 24, 26):
        for role in "AB":
            for sx in (1, -1):
                sc, dec, cnt, nok = evaluate(L, role, sx, V, idx, CT, PT)
                order = np.argsort(-sc)[:3]
                z = (sc[order[0]] - np.median(sc[sc > -1e8])) / (np.std(sc[sc > -1e8]) + 1e-9) if nok > 10 else 0
                print(f"период {L:2d} роль {role} {'Виженер' if sx > 0 else 'Бофор  '}: позиций {cnt:2d}, прошли {nok:6d} | лучшие: " + "; ".join(f"{names[o]} {sc[o]:.1f}" for o in order) + f" | отрыв лучшего {z:.1f} σ", flush=True)
                for o in order[:1]: print("      ", show(dec[o], CT, PT))
