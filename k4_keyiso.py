# -*- coding: utf-8 -*-
"""Ключ = известный текст (со скульптуры), но буквы ключа входят в таблицу через СКРЫТУЮ замену:
значение ключа v_i = M(буква текста), M - любая взаимно однозначная замена. Тогда рисунок повторов
значений ключа на подсказках обязан совпасть с рисунком повторов букв текста.
Варианты: 8 таблиц; текст вперёд и назад; шаг чтения 1..12 (каждая d-я буква); общий сдвиг для обеих подсказок
или свой сдвиг у каждой (тогда требуем согласия замены между подсказками)."""
import itertools, random
from k4_polyphonic import CT, ALPH, POS, PT
import k4_polyphonic3 as S          # при импорте только печатает строку с K1/K2

C1 = list(range(21, 34)); C2 = list(range(63, 74))

def keys(ct, typ, pa, ca):
    P, C = ALPH[pa], ALPH[ca]
    if typ == "vig": return {i: (C.index(ct[i]) - P.index(PT[i])) % 26 for i in POS}
    return {i: (C.index(ct[i]) + P.index(PT[i])) % 26 for i in POS}

def bij(pairs):
    f = {}; g = {}
    for a, b in pairs:
        if f.setdefault(a, b) != b or g.setdefault(b, a) != a: return False
    return True

def run(ct, texts, joint_only=False):
    hits = []
    tabs = list(itertools.product(("vig", "beau"), ("AZ", "KA"), ("AZ", "KA")))
    for tab in tabs:
        kv = keys(ct, *tab)
        for name, T0 in texts.items():
            for rev in (0, 1):
                T1 = T0[::-1] if rev else T0
                for step in range(1, 13):
                    for start in range(step):
                        T = T1[start::step]; n = len(T)
                        if n < 97: continue
                        # общий сдвиг: буква ключа для позиции i = T[o + i]
                        for o in range(0, n - 97 + 1):
                            if bij([(T[o + i], kv[i]) for i in POS]):
                                hits.append((tab, name, rev, step, start, o, "общий"))
                        if joint_only: continue
                        # свой сдвиг у каждой подсказки
                        ok1 = [o for o in range(0, n - 13 + 1) if bij([(T[o + j], kv[C1[j]]) for j in range(13)])]
                        ok2 = [o for o in range(0, n - 11 + 1) if bij([(T[o + j], kv[C2[j]]) for j in range(11)])]
                        for a in ok1:
                            for b in ok2:
                                if b - a == 42: continue
                                if bij([(T[a + j], kv[C1[j]]) for j in range(13)] + [(T[b + j], kv[C2[j]]) for j in range(11)]):
                                    hits.append((tab, name, rev, step, start, (a, b), "раздельный"))
    return hits

if __name__ == "__main__":
    texts = dict(S.TEXTS)
    texts["K3 шифр"] = S.K3C.replace("?", ""); texts["K1 шифр"] = S.K1C; texts["K2 шифр"] = S.K2C.replace("?", "")
    texts["K4 шифр"] = CT
    print({k: len(v) for k, v in texts.items()})
    h = run(CT, texts)
    print("K4: совпадений рисунка:", len(h))
    for x in h[:30]: print("  ", x)
    rnd = random.Random(13); tot = []
    for _ in range(3):
        s = list(CT); rnd.shuffle(s); tot.append(len(run("".join(s), texts)))
    print("3 перемешанных шифртекста:", tot)
