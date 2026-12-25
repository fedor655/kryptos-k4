# -*- coding: utf-8 -*-
"""Plain English prose from the shortened English Wikipedia dump shipped in gensim's test data (local file,
no download).  Strips wiki markup and keeps article prose; writes wiki_letters.txt (A-Z only)."""
import bz2
import os
import re

import gensim

SRC = os.path.join(os.path.dirname(gensim.__file__), "test", "test_data",
                   "enwiki-latest-pages-articles1.xml-p000000010p000030302-shortened.bz2")


def clean(t):
    t = re.sub(r"(?s)<!--.*?-->", " ", t)
    t = re.sub(r"(?s)<ref[^>]*?/>", " ", t)
    t = re.sub(r"(?s)<ref.*?</ref>", " ", t)
    for _ in range(3):
        t = re.sub(r"(?s)\{\{[^{}]*\}\}", " ", t)
    t = re.sub(r"(?s)\{\|.*?\|\}", " ", t)                       # tables
    t = re.sub(r"\[\[(?:File|Image|Category)[^\]]*\]\]", " ", t)
    t = re.sub(r"\[\[([^\]|]*\|)?([^\]]*)\]\]", r"\2", t)
    t = re.sub(r"\[https?://\S+ ([^\]]*)\]", r"\1", t)
    t = re.sub(r"https?://\S+", " ", t)
    t = re.sub(r"<[^>]+>", " ", t)
    t = re.sub(r"'{2,}", "", t)
    t = re.sub(r"(?m)^[=*#:;|!].*$", " ", t)                      # headings, lists, table rows
    return t


raw = bz2.open(SRC, "rt", encoding="utf-8", errors="ignore").read()
texts = re.findall(r"(?s)<text[^>]*>(.*?)</text>", raw)
prose = []
for t in texts:
    import html
    t = clean(html.unescape(t))
    for para in t.split("\n"):
        words = re.findall(r"[A-Za-z]+", para)
        if len(words) >= 12 and sum(len(w) > 1 for w in words) / len(words) > 0.85:
            prose.append(" ".join(words))
letters = re.sub(r"[^A-Z]", "", " ".join(prose).upper())
open("wiki_letters.txt", "w", encoding="ascii").write(letters)
print(f"articles {len(texts)}, prose paragraphs {len(prose)}, letters {len(letters):,}")
print(letters[:300])
