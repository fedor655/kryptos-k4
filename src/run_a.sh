#!/bin/sh
# lane A: baseline, classical families, transpositions, running keys
R=../results
python3 kdata.py > $R/00_selftest.txt 2>&1
python3 k3_decimation.py > $R/01_k3_decimation.txt 2>&1
python3 baseline.py > $R/02_baseline.txt 2>&1
python3 keystats.py > $R/03_keystats.txt 2>&1
python3 beaufort_structure.py > $R/04_beaufort_structure.txt 2>&1
python3 bean_proximity.py > $R/05_bean_proximity.txt 2>&1
python3 battery.py > $R/06_battery.txt 2>&1
python3 hillcheck.py > $R/07_hill4x4.txt 2>&1
python3 slips.py > $R/08_slips.txt 2>&1
python3 nulls.py > $R/09_nulls.txt 2>&1
python3 triple.py > $R/10_triple.txt 2>&1
python3 autokey_long.py > $R/11_autokey_long.txt 2>&1
python3 maskfeedback.py > $R/12_maskfeedback.txt 2>&1
python3 keyreadings.py > $R/13_keyreadings.txt 2>&1
python3 genperms.py > work/perms.bin 2> $R/14_genperms.txt
./tcheck perms < work/perms.bin > $R/15_tcheck_structured.txt 2>&1
./tcheck columnar 2 10 > $R/16_tcheck_columnar.txt 2>&1
python3 planted.py > $R/17_planted_transposition.txt 2>&1
./tcheck_slip perms < work/perms.bin > $R/18_tcheck_slip_structured.txt 2>&1
./tcheck_slip columnar 2 9 > $R/19_tcheck_slip_columnar.txt 2>&1
python3 make_dec_k3.py > $R/20_tcheck26.txt 2>&1; ./tcheck26 perms < work/perms_dec_k3.bin >> $R/20_tcheck26.txt 2>&1
python3 gensculpt.py > $R/21_drag_sculpture.txt 2>&1; ./drag work/sculpt_keys.txt >> $R/21_drag_sculpture.txt 2>&1
python3 planted2.py > $R/22_planted_drag.txt 2>&1
./drag work/*.letters > $R/23_drag_corpora.txt 2>&1
python3 gensculpt2.py > $R/24_drag_sculpture_decimations.txt 2>&1; ./drag work/sculpt_dec.txt >> $R/24_drag_sculpture_decimations.txt 2>&1
python3 overlay.py > $R/25_overlay.txt 2>&1
python3 rowcol.py > $R/26_rowcol.txt 2>&1
python3 nearperiod.py > $R/27_nearperiod.txt 2>&1
python3 maskslip.py > $R/28_maskslip.txt 2>&1
python3 slidefair.py > $R/29_slidefair.txt 2>&1
python3 recalled.py > $R/30_recalled.txt 2>&1
python3 forced_letters.py > $R/31_forced_letters.txt 2>&1
