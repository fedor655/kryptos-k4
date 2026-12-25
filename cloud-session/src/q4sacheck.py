import sys
truth = open(sys.argv[1]).read().split("\n")[0]
rows = sorted((l.split() for l in open(sys.argv[2])), key=lambda r: -float(r[0]))
for r in rows[:int(sys.argv[3]) if len(sys.argv) > 3 else 3]:
    red = r[3]; up = [(a, b) for a, b in zip(red, truth) if a.isupper()]
    agree = sum(a == b for a, b in up)
    print(f"score {float(r[0]):7.2f}  crib-letter positions agreeing with truth {agree}/{len(up)}  {red}")
