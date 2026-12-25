#!/bin/sh
# lane B: trifid, dictionary alphabets, Quagmire tests that are light enough to re-run
R=../results
python3 trifid.py > $R/40_trifid.txt 2>&1
python3 trifid_plant.py > $R/41_trifid_planted.txt 2>&1
python3 trifid2.py > $R/42_trifid_all.txt 2>&1
./kwsum work/theme.txt > $R/43_kwsum_theme.txt 2>&1
./kwsum_big work/words.txt single > $R/44_kwsum_dictionary.txt 2>&1
python3 kwperiodic.py > $R/45_kwperiodic.txt 2>&1
python3 kwrun.py > $R/46_kwrun.txt 2>&1
python3 kwnarrow.py > $R/47_kwnarrow.txt 2>&1
python3 q4dict.py > $R/48_q4dict.txt 2>&1
python3 q4dict_planted.py > $R/49_q4dict_planted.txt 2>&1
python3 q4dict2.py > $R/50_q4dict2.txt 2>&1
python3 trun.py > $R/51_trun.txt 2>&1
python3 ioc_scan.py > $R/52_ioc_scan.txt 2>&1
python3 ioc_null.py > $R/53_ioc_null.txt 2>&1
python3 q4_dof.py > $R/55_q4_dof.txt 2>&1
PL=$(sed -n 2p work/planted_q4.txt); ./q4sa $PL 8 6 6000000 1 21:EASTNORTHEAST 63:BERLINCLOCK > $R/56_naive_sa_fails.txt 2>&1
python3 -c "
from score import qscore
print('true planted plaintext scores', round(qscore(open('work/planted_q4.txt').read().split()[0]),3), 'per quadgram; the annealer above never reaches it')" >> $R/56_naive_sa_fails.txt 2>&1
timeout 560 python3 p13.py > $R/54_p13.txt 2>&1
# The heavy Quagmire IV runs are not repeated here; see docs/METHODS.md for the exact commands
# (q4prep.py -> q4beam stage1 -> q4beam extend -> q4final.py; q4validate.py; q4lin.py -> q4sa2).
