# -*- coding: utf-8 -*-
"""Известные цитаты (ЦРУ, Берлин, Египет) как бегущий ключ. (1) Стандартные таблицы: 24 варианта, совпадение с требуемыми
буквами ключа на 24 позициях подсказок. (2) Две произвольные скрытые замены: точный отсев, уцелевшие - полный перебор."""
import itertools, json, re, subprocess
from k4_polyphonic import CT, AZ, KA, PT
import q4p8_driver as D
from k4_q4prog_feas import feasible
Q = {
 "Иоанн 8:32 (девиз ЦРУ)": "And ye shall know the truth, and the truth shall make you free",
 "Натан Хейл": "I only regret that I have but one life to lose for my country",
 "Стена памяти ЦРУ": "In honor of those members of the Central Intelligence Agency who gave their lives in the service of their country",
 "Рейган 1987": "General Secretary Gorbachev, if you seek peace, if you seek prosperity for the Soviet Union and Eastern Europe, if you seek liberalization: Come here to this gate! Mr. Gorbachev, open this gate! Mr. Gorbachev, tear down this wall!",
 "Кеннеди 1963": "Two thousand years ago the proudest boast was civis Romanus sum. Today, in the world of freedom, the proudest boast is Ich bin ein Berliner. All free men, wherever they may live, are citizens of Berlin, and, therefore, as a free man, I take pride in the words Ich bin ein Berliner",
 "Озимандия": "I met a traveller from an antique land, Who said: Two vast and trunkless legs of stone Stand in the desert. Near them, on the sand, Half sunk a shattered visage lies, whose frown, And wrinkled lip, and sneer of cold command, Tell that its sculptor well those passions read Which yet survive, stamped on these lifeless things, The hand that mocked them, and the heart that fed; And on the pedestal, these words appear: My name is Ozymandias, King of Kings; Look on my Works, ye Mighty, and despair! Nothing beside remains. Round the decay Of that colossal Wreck, boundless and bare The lone and level sands stretch far away",
 "Бытие 1": "In the beginning God created the heaven and the earth. And the earth was without form, and void; and darkness was upon the face of the deep. And the Spirit of God moved upon the face of the waters. And God said, Let there be light: and there was light. And God saw the light, that it was good: and God divided the light from the darkness",
 "Преамбула": "We the People of the United States, in Order to form a more perfect Union, establish Justice, insure domestic Tranquility, provide for the common defence, promote the general Welfare, and secure the Blessings of Liberty to ourselves and our Posterity, do ordain and establish this Constitution for the United States of America",
 "Геттисберг": "Four score and seven years ago our fathers brought forth on this continent, a new nation, conceived in Liberty, and dedicated to the proposition that all men are created equal. Now we are engaged in a great civil war, testing whether that nation, or any nation so conceived and so dedicated, can long endure",
 "Экклезиаст 3": "To every thing there is a season, and a time to every purpose under the heaven: A time to be born, and a time to die; a time to plant, and a time to pluck up that which is planted; A time to kill, and a time to heal; a time to break down, and a time to build up",
 "Гамлет": "To be, or not to be, that is the question: Whether tis nobler in the mind to suffer The slings and arrows of outrageous fortune, Or to take arms against a sea of troubles And by opposing end them. To die, to sleep, No more; and by a sleep to say we end The heart-ache and the thousand natural shocks That flesh is heir to",
 "Работа нации": "The work of a nation. The center of intelligence",
 "Картер": "At first I could see nothing, the hot air escaping from the chamber causing the candle flame to flicker, but presently, as my eyes grew accustomed to the light, details of the room within emerged slowly from the mist, strange animals, statues, and gold, everywhere the glint of gold. Can you see anything? Yes, wonderful things",
}
POSN = sorted(PT); KAA = KA
def clean(s): return re.sub("[^A-Z]", "", s.upper())
def req_keys():
    for Ap, Ac, Ak in itertools.product((("AZ", AZ), ("KA", KA)), repeat=3):
        for mode in "VBX":
            k = {}
            for i in POSN:
                p, c = Ap[1].index(PT[i]), Ac[1].index(CT[i]); v = (c - p) if mode == "V" else (c + p) if mode == "B" else (p - c)
                k[i] = Ak[1][v % 26]
            yield (Ap[0], Ac[0], Ak[0], mode), k
def quick(nums): return nums[27] == nums[65] and (nums[28] - nums[23] - nums[33] + nums[32]) % 26 == 0
tables = list(req_keys()); best = (0, None); hits = []; total = 0
for name, text in Q.items():
    t0 = clean(text)
    for rev in (False, True):
        t = t0[::-1] if rev else t0
        cyc = t * (2 + 200 // len(t))                     # короткая цитата повторяется по кругу
        for o in range(len(t)):
            key = cyc[o:o + 97]; total += 1
            for tag, k in tables:
                m = sum(1 for i in POSN if key[i] == k[i])
                if m > best[0]: best = (m, (name, rev, o, tag))
            for an, A in (("AZ", AZ), ("KA", KA)):
                nums = [A.index(ch) for ch in key]
                if quick(nums) and feasible(1, nums) == "да": hits.append((name, rev, o, an, nums))
print(f"цитат {len(Q)}, выравниваний {total}")
print("стандартные таблицы: лучшее совпадение ключа", best[0], "из 24 |", best[1], "(случайно ожидается 4-6)")
print("две произвольные замены: точный отсев проходят", len(hits))
rows = []
for n, (name, rev, o, an, nums) in enumerate(hits):
    json.dump({"L": 1, "d": 0, "K1": 100000, "K2": 200, "offs": nums, "noUnitGauge": True, "cribs": D.CRIBS, "name": f"q{n}", "ct": CT}, open("rkq4_job_q.json", "w"))
    subprocess.run(["node", "--max-old-space-size=2000", "q4p8_enum.js", "rkq4_job_q.json", "rkq4_res_q.json"], check=True, stderr=subprocess.DEVNULL, creationflags=0x40)
    top = json.load(open("rkq4_res_q.json"))["top"]
    if top:
        b2 = max(top, key=lambda t: t["s2"]); b3 = max(top, key=lambda t: t["s3"]); rows.append((b2["s2"], b3["s3"], name, rev, o, an, b2["text"]))
rows.sort(reverse=True)
for r in rows[:5]: print(f"  {r[0]:.1f} / {r[1]:.1f} {r[2]} назад={r[3]} смещение {r[4]} {r[5]} | {r[6]}")
