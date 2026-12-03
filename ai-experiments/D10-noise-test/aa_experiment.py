"""A/A experiment: how often does pure luck crown a winner, and how many posts does it take to see a real one?
Takes the points of thousands of public Show HN posts (made by fetch_public.py), draws two groups at random
from the SAME pool (nothing differs between them), and asks:
  1. EYE TEST: how often does one group's typical post (median) or average look 50% higher or more?
  2. FALSE ALARM: how often does the noise test call that same gap 'unlikely noise' (p < 0.05)?
  3. REAL LIFT: add +50% (x1.5) or +200% (x3) to every post of group B. How often does the noise test catch it?
Run:  python3 -I aa_experiment.py points.json results/aa_results.json     (about 5 minutes)
Saves aggregates only."""
import json, os, random, statistics as st, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import noise_test as nt

src = sys.argv[1] if len(sys.argv) > 1 else "points.json"
dst = sys.argv[2] if len(sys.argv) > 2 else "aa_results.json"
TRIALS, SHUF, EYE = 400, 300, 1.5
SIZES = (8, 16, 32, 64, 128)
STATS = {"median": st.median, "mean": st.mean}
pool = [p["p"] for p in json.load(open(src))["posts"]]
rng = random.Random(2026)
t0 = time.time()
out = {"pool_posts": len(pool), "pool_mean": st.mean(pool), "pool_median": st.median(pool),
       "share_10_plus": sum(x >= 10 for x in pool) / len(pool), "pool_max": max(pool),
       "trials": TRIALS, "shuffles_per_trial": SHUF, "eye_rule": EYE, "results": {}}
for n in SIZES:
    cell = {s: {"eye": 0, "false_alarm": 0, "caught_x1.5": 0, "caught_x3": 0} for s in STATS}
    for _ in range(TRIALS):
        smp = rng.sample(pool, 2 * n)
        a, b = smp[:n], smp[n:]
        for name, f in STATS.items():
            lo, hi = sorted((f(a), f(b)))
            cell[name]["eye"] += hi / lo >= EYE
            cell[name]["false_alarm"] += nt.shuffle_p(a, b, f, SHUF, rng) < 0.05
            cell[name]["caught_x1.5"] += nt.shuffle_p(a, [x * 1.5 for x in b], f, SHUF, rng) < 0.05
            cell[name]["caught_x3"] += nt.shuffle_p(a, [x * 3 for x in b], f, SHUF, rng) < 0.05
    out["results"][n] = {s: {k: v / TRIALS for k, v in d.items()} for s, d in cell.items()}
    print("n=%3d  %.0fs" % (n, time.time() - t0))
    for s, d in out["results"][n].items():
        print("   %-6s eye-test winner %4.1f%% | false alarm %4.1f%% | real +50%% caught %4.1f%% | real x3 caught %4.1f%%"
              % (s, 100 * d["eye"], 100 * d["false_alarm"], 100 * d["caught_x1.5"], 100 * d["caught_x3"]), flush=True)
json.dump(out, open(dst, "w"), indent=1)
print("saved", dst)
