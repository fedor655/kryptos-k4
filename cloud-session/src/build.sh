#!/bin/sh
# Build everything. Run from src/:  sh build.sh
set -e
mkdir -p work ../results
for p in tcheck tcheck_slip tcheck26 drag kwsum kwsum_big; do gcc -O3 -march=native -w -o $p $p.c; done
for p in q4sa q4beam q4sa2; do gcc -O3 -march=native -w -o $p $p.c -lm; done
cp data/theme.txt work/theme.txt
# English corpora (NLTK data on GitHub) -> quadgram table + letters-only files used as running-key candidates
if [ ! -f work/quad.npy ]; then
  for c in gutenberg brown inaugural state_union webtext genesis; do
    mkdir -p ../corpora/dl_$c
    (cd ../corpora/dl_$c && curl -sSL -o $c.zip "https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/$c.zip" && unzip -q -o $c.zip && rm $c.zip)
  done
  python3 -I build_ngrams.py work ../corpora/dl_gutenberg ../corpora/dl_brown ../corpora/dl_inaugural ../corpora/dl_state_union ../corpora/dl_webtext ../corpora/dl_genesis
  python3 -c "import numpy as np; np.load('work/quad.npy').astype('float32').tofile('work/quad.bin')"
fi
# keyword dictionary (needs: pip install english-words)
[ -f work/words.txt ] || python3 make_words.py ../corpora
echo "build ok: now run  sh run_a.sh  and  sh run_b.sh  (logs go to ../results)"
