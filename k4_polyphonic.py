# -*- coding: utf-8 -*-
"""Полифоническая маска + периодический ключ: c_i = K[i mod L] + d(p_i), где d - ЛЮБАЯ функция буквы
(не обязательно взаимно-однозначная: несколько букв текста могут давать одно число).
Точная проверка совместимости с подсказками (граф: остатки по модулю L <-> буквы текста)."""
import random
CT = ("OBKRUOXOGHULBSOLIFBBWFLRVQQPRNGKSSOTWTQSJQSSEKZZWATJKLUDIAWINFBNYPVTT"
      "MZFPKWGDKZXTJCDIGKUHUAUEKCAR")
AZ = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"; KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
ALPH = {"AZ": AZ, "KA": KA}
CRIBS = [(21, "EASTNORTHEAST"), (63, "BERLINCLOCK")]
POS = [s + j for s, w in CRIBS for j in range(len(w))]
PT = {s + j: ch for s, w in CRIBS for j, ch in enumerate(w)}

def solve(ct, L, ca, off=0, keyfun=None):
    """возвращает (совместимо?, избыточных проверок, значения d по компонентам)"""
    C = ALPH[ca]
    adj = {}
    for i in POS:
        a = ("k", (i + off) % L if keyfun is None else keyfun(i)); b = ("d", PT[i]); r = C.index(ct[i])
        adj.setdefault(a, []).append((b, r)); adj.setdefault(b, []).append((a, r))
    val = {}; comp = {}; comps = 0
    for start in adj:
        if start in val: continue
        comps += 1; val[start] = 0; comp[start] = comps; stack = [start]
        while stack:
            x = stack.pop()
            for y, r in adj[x]:
                want = (r - val[x]) % 26
                if y in val:
                    if val[y] != want: return False, 0, None
                else:
                    val[y] = want; comp[y] = comps; stack.append(y)
    extra = len(POS) - (len(adj) - comps)
    return True, extra, (val, comp, comps)

if __name__ == "__main__":
    rnd = random.Random(1)
    shuf = []
    for _ in range(300):
        s = list(CT); rnd.shuffle(s); shuf.append("".join(s))
    print("период | алфавит шифра | K4 совместим? | избыточных проверок | доля перемешанных, проходящих тест")
    found = []
    for L in range(1, 41):
        for ca in ("AZ", "KA"):
            ok, extra, sol = solve(CT, L, ca)
            ex0 = None
            passed = 0
            for s in shuf:
                o, e, _ = solve(s, L, ca)
                passed += o
            # избыточность не зависит от шифртекста: считаем её на искусственном совместимом примере
            art = "".join(AZ[0] for _ in CT)
            _, exa, _ = solve(art, L, ca)
            if ok or L <= 14:
                print(f"{L:3d} {ca}: {'ДА' if ok else 'нет'} | избыточных {exa} | перемешанные: {passed}/300")
            if ok and exa >= 3: found.append((L, ca, exa, sol))
    for L, ca, exa, (val, comp, comps) in found:
        print(f"\nпериод {L}, {ca}, избыточных проверок {exa}, компонент графа {comps}:")
        for cc in range(1, comps + 1):
            ds = {n[1]: v for n, v in val.items() if n[0] == "d" and comp[n] == cc}
            ks = {n[1]: v for n, v in val.items() if n[0] == "k" and comp[n] == cc}
            print("   d(буква):", dict(sorted(ds.items())), "| ключ по остаткам:", dict(sorted(ks.items())))
