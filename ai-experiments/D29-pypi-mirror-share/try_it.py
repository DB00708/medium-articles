"""D29 try_it: check any public PyPI package(s) for mirror share and spike days. Python 3.9+, standard library plus curl, no key.
Run: python3 -I try_it.py requests rich tqdm      (one API call per package; the API allows 60 a minute)"""
import json, statistics, subprocess, sys, time
for pkg in sys.argv[1:] or ["requests", "rich", "tqdm"]:
    url = f"https://pypistats.org/api/packages/{pkg}/overall"
    rows = json.loads(subprocess.run(["curl", "-s", url], capture_output=True, text=True).stdout)["data"]
    w = {r["date"]: r["downloads"] for r in rows if r["category"] == "with_mirrors"}
    wo = {r["date"]: r["downloads"] for r in rows if r["category"] == "without_mirrors"}
    days = sorted(set(w) & set(wo))
    tw, two = sum(w[d] for d in days), sum(wo[d] for d in days)
    series = [wo[d] for d in days]; med = statistics.median(series); top = max(series)
    print(f"{pkg:10} days={len(days)}  mirror share={100 * (tw - two) / tw:.1f}%  "
          f"biggest day={top / med:.1f}x the median day  ({100 * top / two:.1f}% of all downloads)")
    time.sleep(1.1)
