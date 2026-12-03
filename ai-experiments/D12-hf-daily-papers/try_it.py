"""Try it: median upvotes by team size for any weekdays you pick. Public API, no login, about 2 seconds.
Run: python3 -I try_it.py   (needs curl)"""
import json, statistics, subprocess
days = ["2026-11-23", "2026-11-24", "2026-11-25", "2026-11-26"]   # any weekdays
rows = []
for d in days:
    url = f"https://huggingface.co/api/daily_papers?date={d}&limit=100"
    rows += json.loads(subprocess.run(["curl", "-s", url], capture_output=True, text=True).stdout)
for name, lo, hi in [("1-3 authors", 1, 3), ("4-9", 4, 9), ("10+", 10, 999)]:
    ups = [r["paper"]["upvotes"] for r in rows if lo <= len(r["paper"]["authors"]) <= hi]
    print(f"{name:12} papers={len(ups):3}  median upvotes={statistics.median(ups)}")
