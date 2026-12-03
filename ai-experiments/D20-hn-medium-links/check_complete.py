"""Completeness check: the API's own hit count for the same window vs the stories the fetch saw.
Run: python3 -I check_complete.py 2026-01-01 2026-11-19"""
import json, subprocess, sys, time, calendar
from concurrent.futures import ThreadPoolExecutor
def utc(d): return calendar.timegm(time.strptime(d, "%Y-%m-%d"))
def nb(a, b):
    u = "https://hn.algolia.com/api/v1/search_by_date?tags=story&hitsPerPage=0&numericFilters=created_at_i%%3E%%3D%d,created_at_i%%3C%d" % (a, b)
    for _ in range(5):
        try: return json.loads(subprocess.run(["curl", "-sL", "-m", "40", u], capture_output=True, text=True).stdout)["nbHits"]
        except ValueError: time.sleep(2)
    raise SystemExit("count failed")
a, b = utc(sys.argv[1]), utc(sys.argv[2])
spans = [(x, min(x + 86400, b)) for x in range(a, b, 86400)]
with ThreadPoolExecutor(4) as ex: tot = sum(ex.map(lambda s: nb(*s), spans))
print("API hit count, summed over %d one-day slices: %d" % (len(spans), tot))
