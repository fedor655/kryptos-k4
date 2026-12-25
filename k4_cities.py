# -*- coding: utf-8 -*-
"""World Clock (Weltzeituhr) hypothesis without the exact engraving list: if the key is a string of city names,
the key letters at the crib positions (13 + 11 consecutive) must be segmentable into
   suffix(name) + name + ... + prefix(name).
Names: IANA time-zone cities (English) + German spellings used on the clock.  24 keystream variants
(4 tables x Vig/Beau/VarBeau x indicator AZ/KA), read forwards and backwards.  Null: random fragments."""
import itertools
import random
import re
import string
import zoneinfo

from kryptos_text import K4

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
CRIB = {21 + i: ch for i, ch in enumerate("EASTNORTHEAST")}
CRIB.update({63 + i: ch for i, ch in enumerate("BERLINCLOCK")})

names = set()
for tz in zoneinfo.available_timezones():
    last = tz.split("/")[-1]
    w = re.sub(r"[^A-Z]", "", last.upper())
    if len(w) >= 3:
        names.add(w)
GERMAN = """BERLIN MOSKAU KAIRO PEKING TOKIO WARSCHAU PRAG WIEN ROM PARIS LONDON MADRID LISSABON ATHEN BUKAREST SOFIA
BELGRAD BUDAPEST HELSINKI STOCKHOLM OSLO KOPENHAGEN REYKJAVIK DAKAR ALGIER TRIPOLIS TUNIS BAGDAD TEHERAN KABUL
DELHI NEUDELHI KARATSCHI TASCHKENT ALMAATA RANGUN BANGKOK HANOI DJAKARTA ULANBATOR SCHANGHAI MANILA PJOENGJANG
SYDNEY MELBOURNE WLADIWOSTOK MAGADAN WELLINGTON ANADYR HONOLULU ANCHORAGE LOSANGELES SANFRANCISCO VANCOUVER DENVER
MEXIKO CHICAGO HAVANNA NEWYORK WASHINGTON MONTREAL LIMA BOGOTA CARACAS SANTIAGO LAPAZ BUENOSAIRES RIODEJANEIRO
BRASILIA MONTEVIDEO AZOREN KAPVERDEN NAIROBI ADDISABEBA DARESSALAM KINSHASA LAGOS ACCRA KAPSTADT ISTANBUL ANKARA
DAMASKUS BEIRUT AMMAN JERUSALEM TELAVIV MEKKA RIAD KUWAIT DUBAI BAKU TIFLIS JEREWAN COLOMBO KATHMANDU DHAKA DACCA
SAIGON SINGAPUR HONGKONG SEOUL PHNOMPENH VIENTIANE LENINGRAD KIEW MINSK RIGA TALLINN VILNIUS NOWOSIBIRSK OMSK
IRKUTSK JAKUTSK CHABAROWSK SWERDLOWSK TALLIN KAMTSCHATKA FIDSCHI SAMOA TAHITI GUAM ALASKA HAWAII MIDWAY NOME
OTTAWA TORONTO HALIFAX QUITO PANAMA GUATEMALA MANAGUA ADEN SANAA KHARTUM CHARTUM LUANDA MAPUTO HARARE LUSAKA
TANANARIVE ANTANANARIVO MAURITIUS SEYCHELLEN MADAGASKAR PERTH DARWIN ADELAIDE BRISBANE CANBERRA AUCKLAND NOUMEA
DATUMSGRENZE WELTZEITUHR URANIA ALEXANDERPLATZ""".split()
names |= set(GERMAN)
names = {n for n in names if n.isalpha()}
prefixes = {n[:k] for n in names for k in range(1, len(n) + 1)}
suffixes = {n[k:] for n in names for k in range(0, len(n))}


def segmentable(F):
    n = len(F)
    # reach[i] = True if F[:i] can be produced as (suffix of a name) + full names
    reach = [False] * (n + 1)
    for i in range(1, n + 1):
        if F[:i] in suffixes:
            reach[i] = True
    for i in range(1, n + 1):
        if not reach[i]:
            continue
        for j in range(i + 1, n + 1):
            if F[i:j] in names:
                reach[j] = True
    if reach[n] or F in prefixes or any(F[k:] in prefixes for k in range(1, n) if False):
        return True
    return any(reach[i] and F[i:] in prefixes for i in range(1, n))


TABLES = {"AZ": (AZ, AZ), "KA": (KA, KA), "KA>AZ": (KA, AZ), "AZ>KA": (AZ, KA)}
FORMS = {"Vig": lambda c, p: (c - p) % 26, "Beau": lambda c, p: (c + p) % 26, "VBeau": lambda c, p: (p - c) % 26}
hits, tested = [], 0
for (tn, (PA, CA)), (fn, g), (nn, N) in itertools.product(TABLES.items(), FORMS.items(), (("AZ", AZ), ("KA", KA))):
    ks = "".join(N[g(CA.index(K4[i]), PA.index(CRIB[i]))] for i in sorted(CRIB))
    for rev in (False, True):
        f1, f2 = ks[:13], ks[13:]
        if rev:
            f1, f2 = f1[::-1], f2[::-1]
        tested += 1
        s1, s2 = segmentable(f1), segmentable(f2)
        if s1 or s2:
            hits.append((tn, fn, nn, rev, f1, s1, f2, s2))
print(f"city-name dictionary: {len(names)} names")
print(f"keystream variants tested: {tested}; fragments segmentable into city names:")
for h in hits:
    print("  ", h)
if not hits:
    print("   NONE")
rnd = random.Random(2)
for L in (13, 11):
    rate = sum(segmentable("".join(rnd.choice(AZ) for _ in range(L))) for _ in range(20000)) / 20000
    print(f"null: random {L}-letter strings segmentable: {rate:.4%}")
