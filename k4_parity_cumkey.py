# -*- coding: utf-8 -*-
"""Закон чётности вынуждается, если ключ - НАКОПЛЕННАЯ СУММА нечётных шагов (диск каждый раз поворачивают на нечётное число
делений) или «позиция + чётная добавка». Точная проверка: c = s(p) + k_i в AZ, s любая,
k_i = A*i + B*S_i  или  k_i = A*i + B*(S_1 + ... + S_i), коэффициенты A, B любые; S - числовая последовательность:
а) известные ряды (простые, квадраты, Фибоначчи, цифры пи и e и т.п.); б) буквы самого K4; в) тексты скульптуры со сдвигом;
г) слово-ключ из словаря, повторяемое по кругу (накопленная сумма)."""
import json, math, itertools
from k4_polyphonic import CT, AZ, KA, PT
import k4_polyphonic3 as P3
from k4_parity_mech import solve_mod, pairs, cz
N = 97
def test(funs):
    rows = [[g[b] - g[a] for g in funs] for a, b in pairs]; rhs = [cz[b] - cz[a] for a, b in pairs]
    ok2, _ = solve_mod([[v % 2 for v in r] for r in rows], [v % 2 for v in rhs], 2)
    if not ok2: return False, 0
    ok13, r13 = solve_mod([[v % 13 for v in r] for r in rows], [v % 13 for v in rhs], 13)
    return ok13, len(pairs) - r13
pos = list(range(N))
def variants(S):
    cum = list(itertools.accumulate(S[:N]))
    return {"A*i + B*S": [pos, S[:N]], "A*i + B*сумма": [pos, cum], "B*S": [S[:N]], "B*сумма": [cum]}
hits = []; ntest = 0
def run(name, S):
    global ntest
    if len(S) < N: return
    for vn, fs in variants(S).items():
        ok, chk = test(fs); ntest += 1
        if ok and chk >= 3: hits.append((name, vn, chk))
# а) числовые ряды
def primes(n):
    out = []; x = 2
    while len(out) < n:
        if all(x % p for p in out if p * p <= x): out.append(x)
        x += 1
    return out
PR = primes(700)
fib = [1, 1]
while len(fib) < 700: fib.append(fib[-1] + fib[-2])
PI = "31415926535897932384626433832795028841971693993751058209749445923078164062862089986280348253421170679821480865132823066470938446095505822317253594081284811174502841027019385211055596446229489549303819644288109756659334461284756482337867831652712019091456485669234603486104543266482133936072602491412737245870066063155881748815209209628292540917153643678925903600113305305488204665213841469519415116094"
E = "27182818284590452353602874713526624977572470936999595749669676277240766303535475945713821785251664274274663919320030599218174135966290435729003342952605956307381323286279434907632338298807531952510190115738341879307021540891499348841675092447614606680822648001684774118537423454424371075390777449920695517027618386062613313845830007520449338265602976067371132007093287091274437470472306969772093101416928368190255151086574637721112523897844250569536967707854499699679468644549059879316368892300987931"
def tau(n): return sum(1 for d in range(1, n + 1) if n % d == 0)
def phi(n): return sum(1 for d in range(1, n + 1) if math.gcd(d, n) == 1)
series = {"простые": PR, "промежутки между простыми": [b - a for a, b in zip(PR, PR[1:])], "квадраты": [i * i for i in range(700)],
          "кубы": [i ** 3 for i in range(700)], "треугольные": [i * (i + 1) // 2 for i in range(700)], "Фибоначчи": fib,
          "степени 2": [pow(2, i, 26 * 13) for i in range(700)], "степени 3": [pow(3, i, 26 * 13) for i in range(700)],
          "цифры пи": [int(ch) for ch in PI], "цифры e": [int(ch) for ch in E], "число делителей": [tau(n) for n in range(1, 600)],
          "функция Эйлера": [phi(n) for n in range(1, 600)], "нечётные": [2 * i + 1 for i in range(700)],
          "составные": [n for n in range(4, 900) if any(n % d == 0 for d in range(2, n))]}
for sn, S in series.items():
    for off in range(0, min(300, len(S) - N)): run(f"{sn}, начало {off}", S[off:])
na = ntest
# б) сам K4 и в) тексты скульптуры
nums = {"AZ": {ch: i for i, ch in enumerate(AZ)}, "KA": {ch: i for i, ch in enumerate(KA)}}
texts = {"K4 шифр": CT}; texts.update(P3.TEXTS)
for tn, t in list(texts.items()): texts[tn + " (обратно)"] = t[::-1]
for tn, t in texts.items():
    t = "".join(ch for ch in t if ch in AZ)
    for nm, mp in nums.items():
        v = [mp[ch] for ch in t]
        for off in range(-N + 1, len(v)):
            S = [v[off + i] if 0 <= off + i < len(v) else None for i in range(N)]
            if any(S[i] is None for a, b in pairs for i in range(a, b + 1)): 
                if any(S[i] is None for i in range(21, 74)): continue
            S = [x or 0 for x in S]
            for vn, fs in variants(S).items():
                if "сумма" in vn and off > 21: pass
                ok, chk = test(fs); ntest += 1
                trivial = tn.startswith(("K4", "панель", "K3 откр.+K4")) and "сумма" not in vn
                if ok and chk >= 3 and not trivial: hits.append((f"{tn}, {nm}, сдвиг {off}", vn, chk))
nb = ntest - na
# г) слово-ключ по кругу, накопленная сумма шагов
words = json.load(open("words_text8.json", encoding="utf-8"))["words"]
nw = 0
for w in words:
    W = w.upper()
    if not W.isalpha() or len(W) < 3: continue
    for nm, mp in nums.items():
        base = [mp[ch] for ch in W]; L = len(base)
        for ph in range(L):
            S = [base[(i + ph) % L] for i in range(N)]; cum = list(itertools.accumulate(S)); nw += 1
            ok, chk = test([pos, cum])
            if ok and chk >= 3: hits.append((f"слово {W}, {nm}, фаза {ph}", "A*i + B*сумма", chk))
print(f"рядов со сдвигами: {na}; текстов со сдвигами: {nb}; слов с фазами: {nw}")
print("совместных случаев (не менее 3 проверок):", len(hits))
for h in hits[:30]: print("   ", h)
