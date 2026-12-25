# -*- coding: utf-8 -*-
"""Two-alphabet Gromark with SMALL bases (3, 4): key digits 0..B-1 would explain the 'closeness'
of plain and cipher letters.  Primers of length 3..8, rules d[n-L] +/- d[n-L+t].  Also the
period-63 m-sequence over {0,1,2,3} from Golomb & Gong cited by Bean (all 63 phases)."""
import itertools

from k4_gromark2 import consistent
from k4_gromark3 import expand

surv = []
for base in (3, 4):
    for L in range(3, 9):
        for t in range(1, L):
            for sign in (1, -1):
                cnt = 0
                for primer in itertools.product(range(base), repeat=L):
                    if any(primer) and consistent(expand(primer, base, t, sign)):
                        cnt += 1
                        surv.append((base, L, t, sign, primer))
                if cnt:
                    print(f"base {base} L {L} rule d[n-{L}] {'+' if sign > 0 else '-'} d[n-{L - t}]: {cnt} survive", flush=True)
print(f"small-base Gromark survivors in total: {len(surv)}")

GG = ("111013001123010313113"
      "222021002231020121221"
      "333032003312030232332")             # one period (63) of the Golomb-Gong m-sequence (Bean, Table 5)
seq = [int(c) for c in GG]
ok = [ph for ph in range(63) if consistent([seq[(ph + i) % 63] for i in range(97)])]
print("Golomb-Gong period-63 m-sequence, phases consistent with the cribs:", ok or "NONE")
with open("gromark_small_surv.txt", "w") as f:
    for b, L, t, s, pr in surv:
        f.write(f"{b};{L};{t};{s};{','.join(map(str, pr))}\n")
    for ph in ok:
        f.write(f"GG;{ph}\n")
