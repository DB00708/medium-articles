"""Step 1: fetch Wikipedia's top-1000 most-viewed English pages for each month of 2025. 12 calls, no key.
Run: python3 -I fetch_top.py   (about 1 minute; saves raw/top-2025-MM.json)"""
import os, json, time
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import get_json, RAW
URL = "https://wikimedia.org/api/rest_v1/metrics/pageviews/top/en.wikipedia/all-access/2025/%02d/all-days"
os.makedirs(RAW, exist_ok=True)
for m in range(1, 13):
    p = os.path.join(RAW, "top-2025-%02d.json" % m)
    if os.path.exists(p): continue
    d = get_json(URL % m)
    assert d, "fetch failed for month %d" % m
    json.dump(d, open(p, "w")); print("month", m, len(d["items"][0]["articles"]), "rows"); time.sleep(5)
