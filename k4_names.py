# -*- coding: utf-8 -*-
"""Key = a string of thematic proper names (Egypt 1986 trip, Berlin Wall / World Clock, CIA, Kryptos people):
key letters at the cribs (13 + 11) must segment into suffix(name) + names + prefix(name).  48 standard readings
(12 tables x indicator AZ/KA x forward/backward) and 79k keyword-mixed tableaux x 45 variants."""
import io
import itertools
import string
from contextlib import redirect_stdout

from kryptos_text import K4

AZ = string.ascii_uppercase
KA = "KRYPTOSABCDEFGHIJLMNQUVWXZ"
NAMES = """TUTANKHAMUN TUTANKHAMEN TUTANKHATEN RAMSES RAMESSES AMENHOTEP AKHENATEN AKHENATON NEFERTITI CLEOPATRA OSIRIS
ISIS HORUS ANUBIS AMUN AMON AMUNRA THOTH SETH PTAH HATHOR SOBEK BASTET MAAT SEKHMET GIZA SAQQARA LUXOR KARNAK THEBES
MEMPHIS ALEXANDRIA CAIRO ASWAN ABUSIMBEL ABYDOS DENDERA EDFU NILE SINAI SPHINX PYRAMID PYRAMIDS CHEOPS KHUFU KHAFRE
CHEPHREN MENKAURE MYCERINUS DJOSER IMHOTEP HATSHEPSUT THUTMOSE TUTMOSIS SETI CARNARVON CARTER HOWARDCARTER
VALLEYOFTHEKINGS KINGSVALLEY ROSETTA CHAMPOLLION EGYPT EGYPTIAN PHARAOH HIEROGLYPH HIEROGLYPHS OBELISK SCARAB
BERLIN ALEXANDERPLATZ ALEX BRANDENBURG BRANDENBURGERTOR TIERGARTEN CHARLOTTENBURG KREUZBERG PANKOW SPANDAU POTSDAM
UNTERDENLINDEN LINDEN KURFUERSTENDAMM KUDAMM REICHSTAG FERNSEHTURM WELTZEITUHR URANIA CHECKPOINTCHARLIE CHARLIE
BERNAUERSTRASSE FRIEDRICHSTRASSE MITTE TREPTOW LICHTENBERG MAUER BERLINWALL WALL HONECKER KRENZ SCHABOWSKI
GORBACHEV KOHL BRANDT REAGAN BUSH KENNEDY ICHBINEINBERLINER STASI DDR GDR BRD EAST WEST NORTH SOUTH
LANGLEY WEBSTER WILLIAMWEBSTER CASEY GATES CIA KGB SANBORN JIMSANBORN JAMESSANBORN SCHEIDT EDSCHEIDT EDWARDSCHEIDT
KRYPTOS PALIMPSEST ABSCISSA SHADOW LUCID MEMORY ILLUSION IQLUSION MEDUSA HYDRA DYAHR YAR LAYERTWO XLAYERTWO
CLOCK WORLDCLOCK MESSAGE DELIVER DELIVERED""".split()
names = set(NAMES)
prefixes = {n[:k] for n in names for k in range(1, len(n) + 1)}
suffixes = {n[k:] for n in names for k in range(0, len(n))}


def segmentable(F):
    n = len(F)
    reach = [False] * (n + 1)
    for i in range(1, n + 1):
        if F[:i] in suffixes:
            reach[i] = True
    for i in range(1, n + 1):
        if reach[i]:
            for j in range(i + 1, n + 1):
                if F[i:j] in names:
                    reach[j] = True
    return reach[n] or F in prefixes or any(reach[i] and F[i:] in prefixes for i in range(1, n))


CRIB = {21 + i: ch for i, ch in enumerate("EASTNORTHEAST")}
CRIB.update({63 + i: ch for i, ch in enumerate("BERLINCLOCK")})
POS = sorted(CRIB)
hits = []
with redirect_stdout(io.StringIO()):
    import k4_phrase_alph as F
alphs = [(AZ, "AZ"), (KA, "KA")] + [(A, n) for A, n in F.alphs.items()]
for A, an in alphs:
    for (pn, PA), (cn, CA) in ((("A", A), ("A", A)), (("A", A), ("AZ", AZ)), (("A", A), ("KA", KA)),
                               (("AZ", AZ), ("A", A)), (("KA", KA), ("A", A)), (("KA", KA), ("AZ", AZ)), (("AZ", AZ), ("KA", KA))):
        Pi = [PA.index(CRIB[i]) for i in POS]; Ci = [CA.index(K4[i]) for i in POS]
        for fn in ("Vig", "Beau", "VBeau"):
            ks = [((c - p) if fn == "Vig" else (c + p) if fn == "Beau" else (p - c)) % 26 for p, c in zip(Pi, Ci)]
            for nn, N in (("AZ", AZ), ("KA", KA), ("A", A)):
                s = "".join(N[k] for k in ks)
                for f in (s[:13], s[13:], s[:13][::-1], s[13:][::-1]):
                    if len(f) >= 11 and segmentable(f):
                        hits.append((an, pn, cn, fn, nn, f))
print(f"alphabets {len(alphs):,}; segmentable crib-key fragments: {len(hits)}")
for h in hits[:15]:
    print("  ", h)
import random
rnd = random.Random(3)
rate = sum(segmentable("".join(rnd.choice(AZ) for _ in range(11))) for _ in range(50000)) / 50000
print(f"null: random 11-letter strings segmentable: {rate:.5%}")
