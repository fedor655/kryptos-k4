"""Degrees of freedom left by the cribs for Quagmire IV (two arbitrary mixed alphabets + periodic key), per period."""
from q4plan import plan
from kdata import K4, CRIBS
for p in (8, 13, 16, 18, 19, 20):
    P = plan(K4, CRIBS, p)
    print(f"period {p}: components {len(P['roots'])}, shift constraints {len(P['cons'])} {P['cons'] if p == 8 else ''}, free parameters {(p - 1 - len(P['cons'])) + (len(P['roots']) - 1)}")
print("general rule: free parameters = (#distinct crib cipher letters) + 13 + p - 24 - 2 when the 24 equations are independent")
