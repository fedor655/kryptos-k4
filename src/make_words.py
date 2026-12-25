"""Keyword dictionary: word lists from the 'english-words' package (web2, gcide) plus the vocabulary of the corpora."""
import re, os, sys
words = set()
try:
    from english_words import get_english_words_set
    for src in (["web2"], ["gcide"]): words |= {x.upper() for x in get_english_words_set(src, alpha=True, lower=True)}
except Exception as e: print("english_words not available:", e)
cv = set()
for d in sys.argv[1:]:
    for root, _, fs in os.walk(d):
        for f in fs:
            try: raw = open(os.path.join(root, f), "rb").read().decode("latin-1")
            except Exception: continue
            if "/brown/" in root: raw = re.sub(r"/[^\s]+", "", raw)
            cv |= {w.upper() for w in re.findall(r"[A-Za-z]{3,}", raw)}
allw = {w for w in (words | cv) if 3 <= len(w) <= 20 and w.isalpha()}
open("work/words.txt", "w").write("\n".join(sorted(allw))); print("words:", len(allw))
