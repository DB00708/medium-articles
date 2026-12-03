"""Step 3: check a random sample against each page's own 12 monthly human view counts (agent=user).
30 pages that were in the top 1,000 for 1 month + 30 that were there all 12 months, picked with random.seed(13). 60 calls, ~2 minutes.
Run: python3 -I fetch_sample.py   (saves raw/sample/*.json; skips files that exist)"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json, random, time, urllib.parse, collections
from common import load_months, is_page, get_json, RAW
M = load_months(); months = collections.defaultdict(list)
for m, d in M.items():
    for t in d:
        if is_page(t): months[t].append(m)
once = sorted(t for t, v in months.items() if len(v) == 1)
steady = sorted(t for t, v in months.items() if len(v) == 12)
random.seed(13)
pick = [("once", t) for t in random.sample(once, 30)] + [("steady", t) for t in random.sample(steady, 30)]
URL = "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/%s/monthly/20250101/20251231"
os.makedirs(os.path.join(RAW, "sample"), exist_ok=True)
index = []
for i, (grp, t) in enumerate(pick):
    p = os.path.join(RAW, "sample", "%02d.json" % i)
    index.append({"i": i, "group": grp, "title": t})
    if os.path.exists(p): continue
    d = get_json(URL % urllib.parse.quote(t, safe=""))
    json.dump(d, open(p, "w")); print(i, grp, "ok" if d else "FAILED"); time.sleep(2)
json.dump(index, open(os.path.join(RAW, "sample", "index.json"), "w"))
