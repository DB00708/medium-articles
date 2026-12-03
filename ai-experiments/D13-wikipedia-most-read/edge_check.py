"""Step 5: the January/December edge. A page listed once in Jan or Dec may also have been listed in Dec 2024 or Jan 2026 (not downloaded).
Counts pages listed once whose single month is Jan or Dec; gives the lower bound for 'listed once' without them. Writes results/edge_check.json.
Run: python3 -I edge_check.py"""
import json, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_months, is_page, RES
M = load_months()
where = collections.defaultdict(list)
for m, d in M.items():
    for t in d:
        if is_page(t): where[t].append(m)
n = len(where)
once = {t: ms[0] for t, ms in where.items() if len(ms) == 1}
edge = sum(1 for m in once.values() if m in (1, 12))
inner = len(once) - edge
sup = sorted(where["Superman_(2025_film)"])
out = {"distinct_pages": n, "pages_in_1_month": len(once), "once_in_jan_or_dec": edge, "once_in_feb_to_nov": inner,
       "pct_once_feb_to_nov_of_all_pages": round(100 * inner / n, 1), "pct_once_all": round(100 * len(once) / n, 1),
       "superman_months_listed": len(sup), "superman_months": sup}
json.dump(out, open(os.path.join(RES, "edge_check.json"), "w"), indent=1); print(json.dumps(out, indent=1))
