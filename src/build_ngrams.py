import sys, re, glob, os
import numpy as np
out = sys.argv[1]
files = []
for d in sys.argv[2:]:
    for root, _, fs in os.walk(d):
        for f in fs:
            if f.lower() in ("readme", "cats.txt", "contents"): continue
            files.append(os.path.join(root, f))
cnt = np.ones(26**4, dtype=np.float64) * 0.1
alltxt = []
for f in sorted(files):
    try:
        raw = open(f, "rb").read().decode("latin-1")
    except Exception:
        continue
    if "/brown/" in f:
        raw = re.sub(r"/[^\s]+", "", raw)   # strip POS tags
    t = re.sub(r"[^A-Z]", "", raw.upper())
    alltxt.append((f, t))
    a = np.frombuffer(t.encode(), dtype=np.uint8).astype(np.int64) - 65
    if len(a) < 4: continue
    idx = a[:-3]*17576 + a[1:-2]*676 + a[2:-1]*26 + a[3:]
    cnt += np.bincount(idx, minlength=26**4)
logp = np.log10(cnt / cnt.sum()).astype(np.float32)
np.save(out + "/quad.npy", logp)
with open(out + "/corpus_index.txt", "w") as fh:
    for f, t in alltxt:
        name = f.replace("/", "_")
        open(out + "/txt_" + os.path.basename(os.path.dirname(f)) + "_" + os.path.basename(f) + ".letters", "w").write(t)
        fh.write(f"{f}\t{len(t)}\n")
print("files", len(alltxt), "letters", sum(len(t) for _, t in alltxt))
