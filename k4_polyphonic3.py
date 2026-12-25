# -*- coding: utf-8 -*-
"""Полифоническая маска d(p) (несколько букв текста -> одно число) с непериодическими ключами:
 1) бегущий ключ из текстов скульптуры; 2) периодический + прогрессивный; 3) автоключ c_i = f(x_{i-lag}) + d(p_i), f любая."""
import ast, random, re
from k4_polyphonic import CT, AZ, KA, ALPH, POS, PT

src = open("k4_sculpture.py", encoding="utf-8").read()
tree = ast.parse(src)
consts = {}
for node in tree.body:
    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name) \
       and node.targets[0].id in ("LEFT", "TABLEAU", "MORSE"):
        try: consts[node.targets[0].id] = ast.literal_eval(node.value)
        except Exception:
            consts[node.targets[0].id] = eval(compile(ast.Expression(node.value), "x", "eval"), {})
def flat(x):
    if isinstance(x, (list, tuple)): x = "".join(x)
    return re.sub(r"[^A-Z?]", "", x.upper())
LEFT = consts["LEFT"]; LEFT = LEFT.split() if isinstance(LEFT, str) else list(LEFT)
full = "".join(LEFT); k4s = full.index("?OBKR") + 1
K1C = "".join(LEFT[:2]); K2C = "".join(LEFT[2:14]); K3C = full[len(K1C) + len(K2C):k4s]
def quag(ct, key):
    out = []; j = 0
    for ch in ct:
        if ch == "?": continue
        out.append(KA[(KA.index(ch) - KA.index(key[j % len(key)])) % 26]); j += 1
    return "".join(out)
K1P = quag(K1C, "PALIMPSEST"); K2P = quag(K2C, "ABSCISSA")
K3P = ("SLOWLYDESPARATLYSLOWLYTHEREMAINSOFPASSAGEDEBRISTHATENCUMBEREDTHELOWERPARTOFTHEDOORWAYWASREMOVED"
       "WITHTREMBLINGHANDSIMADEATINYBREACHINTHEUPPERLEFTHANDCORNERANDTHENWIDENINGTHEHOLEALITTLEIINSERTEDTHECANDLE"
       "ANDPEEREDINTHEHOTAIRESCAPINGFROMTHECHAMBERCAUSEDTHEFLAMETOFLICKERBUTPRESENTLYDETAILSOFTHEROOMWITHINEMERGED"
       "FROMTHEMISTXCANYOUSEEANYTHINGQ")
print("K1:", K1P[:40], "| K2:", K2P[:30], "...", K2P[-12:], "| K3 букв:", len(K3P))
TEXTS = {"K1 откр.": K1P, "K2 откр.": K2P, "K3 откр.": K3P, "K1-K3 откр.": K1P + K2P + K3P,
         "K3 откр.+K4": K3P, "панель шифра": full.replace("?", ""), "панель шифра с ?": full.replace("?", "Q"),
         "K1-K3 шифр": (K1C + K2C + K3C).replace("?", ""), "таблица": flat(consts["TABLEAU"]), "Морзе": flat(consts["MORSE"])}

def functional(pairs):
    """pairs: (метка, значение) - одинаковая метка => одинаковое значение? возвращает (да/нет, число проверок)"""
    seen = {}; checks = 0
    for lab, v in pairs:
        if lab in seen:
            checks += 1
            if seen[lab] != v: return False, checks
        else: seen[lab] = v
    return True, checks

def bip(edges):
    adj = {}
    for a, b, r in edges:
        adj.setdefault(a, []).append((b, r)); adj.setdefault(b, []).append((a, r))
    val = {}; comps = 0
    for s in adj:
        if s in val: continue
        comps += 1; val[s] = 0; st = [s]
        while st:
            x = st.pop()
            for y, r in adj[x]:
                w = (r - val[x]) % 26
                if y in val:
                    if val[y] != w: return False, 0
                else: val[y] = w; st.append(y)
    return True, len(edges) - (len(adj) - comps)

def run(ct, verbose=False):
    res = {"бегущий": 0, "прогрессивный": 0, "автоключ по шифру": 0, "автоключ по тексту": 0}
    cnt = dict.fromkeys(res, 0)
    # 1) бегущий ключ
    for name, T in TEXTS.items():
        for rev in (0, 1):
            t = T[::-1] if rev else T
            for o in range(-21, len(t) - 73):
                for ca in ("AZ", "KA"):
                    for ka_ in ("AZ", "KA"):
                        for s in (1, -1):
                            cnt["бегущий"] += 1
                            ok, ch = functional([(PT[i], (ALPH[ca].index(ct[i]) - s * ALPH[ka_].index(t[o + i])) % 26) for i in POS])
                            if ok:
                                res["бегущий"] += 1
                                if verbose: print("   бегущий:", name, "обратно" if rev else "прямо", o, ca, ka_, s)
    # 2) периодический + прогрессивный (a*i + b*(i div L))
    for ca in ("AZ", "KA"):
        for L in range(1, 10):
            for a in range(26):
                for b in range(26):
                    if L == 1 and b: continue
                    cnt["прогрессивный"] += 1
                    ok, extra = bip([(("k", i % L), ("d", PT[i]), (ALPH[ca].index(ct[i]) - a * i - b * (i // L)) % 26) for i in POS])
                    if ok and extra >= 4:
                        res["прогрессивный"] += 1
                        if verbose: print("   прогрессивный:", ca, L, a, b, extra)
    # 3) автоключ: c_i = f(x_{i-lag}) + d(p_i)
    for ca in ("AZ", "KA"):
        for lag in list(range(1, 61)) + list(range(-60, 0)):
            e = [(("f", ct[i - lag]), ("d", PT[i]), ALPH[ca].index(ct[i])) for i in POS if 0 <= i - lag < len(ct)]
            cnt["автоключ по шифру"] += 1
            ok, extra = bip(e)
            if ok and extra >= 4:
                res["автоключ по шифру"] += 1
                if verbose: print("   автоключ по шифру:", ca, lag, extra)
            e = [(("f", PT[i - lag]), ("d", PT[i]), ALPH[ca].index(ct[i])) for i in POS if (i - lag) in PT]
            cnt["автоключ по тексту"] += 1
            ok, extra = bip(e)
            if ok and extra >= 3:
                res["автоключ по тексту"] += 1
                if verbose: print("   автоключ по тексту:", ca, lag, extra)
    return res, cnt

if __name__ == "__main__":
    res, cnt = run(CT, verbose=True)
    print("проверено:", cnt)
    print("совместимых у K4:", res)
    rnd = random.Random(4); agg = dict.fromkeys(res, 0)
    for _ in range(4):
        s = list(CT); rnd.shuffle(s); r, _ = run("".join(s))
        for k in r: agg[k] += r[k]
    print("у перемешанных в среднем:", {k: v / 4 for k, v in agg.items()})
