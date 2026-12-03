"""Seeded simulation (synthetic): a writer posts on each of 31 days with probability p, independently.
How long is the longest unbroken run? Also the fixed 'every weekday' schedule for Dec 2026.
Run: python3 -I simulate.py   (writes results/simulation.json and prints the table)"""
import json, os, random, statistics
from datetime import date, timedelta
HERE = os.path.dirname(os.path.abspath(__file__))
TRIALS, N, SEED = 20000, 31, 18
def longest(flags):
    best = cur = 0
    for f in flags:
        cur = cur + 1 if f else 0
        best = max(best, cur)
    return best
rng = random.Random(SEED)
rows = []
for label, p in [("7 days a week", 1.0), ("6 days in 7", 6 / 7), ("5 days in 7", 5 / 7), ("4 days in 7", 4 / 7)]:
    L = [longest([rng.random() < p for _ in range(N)]) for _ in range(TRIALS)]
    rows.append({"label": label, "p": round(p, 4), "median_longest": statistics.median(L),
                 "share_no_miss": round(sum(1 for x in L if x == N) / TRIALS, 4),
                 "share_streak_7_plus": round(sum(1 for x in L if x >= 7) / TRIALS, 4)})
wk = [(date(2026, 12, 1) + timedelta(days=i)).weekday() < 5 for i in range(N)]
out = {"trials": TRIALS, "days": N, "seed": SEED, "rows": rows,
       "weekday_schedule": {"days_posted": sum(wk), "longest": longest(wk)}}
os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
json.dump(out, open(os.path.join(HERE, "results", "simulation.json"), "w"), indent=1)
print(f"{'schedule':14} {'median longest run':>19} {'months with no miss':>20} {'months with a 7+ run':>21}")
for r in rows:
    print(f"{r['label']:14} {r['median_longest']:>19g} {r['share_no_miss']*100:>19.1f}% {r['share_streak_7_plus']*100:>20.1f}%")
print("every weekday (Mon to Fri) in Dec 2026:", out["weekday_schedule"]["days_posted"], "days posted of 31, longest run", out["weekday_schedule"]["longest"])
