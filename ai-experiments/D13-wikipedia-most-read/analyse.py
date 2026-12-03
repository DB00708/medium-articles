"""Step 2: count how many months each page stays in the monthly top 1,000. Writes results/summary.json and results/months_present.csv.
Run: python3 -I analyse.py"""
import json, os, csv, collections
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_months, is_page, RES
M = load_months()
views = collections.Counter(); months = collections.Counter(); raw_rows = 0; dropped = collections.Counter()
for m, d in M.items():
    for t, v in d.items():
        raw_rows += 1
        if not is_page(t): dropped[m] += 1; continue
        views[t] += v; months[t] += 1
n = len(views); total = sum(views.values())
by_k = collections.Counter(months.values())
share = {k: sum(views[t] for t in views if months[t] == k) / total for k in range(1, 13)}
once = by_k[1]; steady = by_k[12]
ge6 = sum(c for k, c in by_k.items() if k >= 6)
summary = {
  "list_rows": raw_rows, "non_article_rows_dropped": sum(dropped.values()),
  "distinct_pages": n, "pages_in_1_month": once, "pct_pages_in_1_month": round(100 * once / n, 1),
  "pages_in_2_months": by_k[2], "pages_in_12_months": steady, "pct_pages_in_12_months": round(100 * steady / n, 1),
  "pages_in_6_or_more_months": ge6, "pct_pages_in_6_or_more": round(100 * ge6 / n, 1),
  "pct_views_to_1_month_pages": round(100 * share[1], 1), "pct_views_to_12_month_pages": round(100 * share[12], 1),
  "pct_views_to_2_or_fewer_months": round(100 * (share[1] + share[2]), 1),
  "slots": 12 * 1000, "article_slots": raw_rows - sum(dropped.values()),
  "pages_per_months_present": {str(k): by_k[k] for k in range(1, 13)},
  "views_share_per_months_present_pct": {str(k): round(100 * share[k], 1) for k in range(1, 13)},
  "method": "page = ordinary article in the top-1000 list of at least 1 month of 2025; Main_Page and project/special/file pages dropped; views = sum of the months it is listed in",
}
json.dump(summary, open(os.path.join(RES, "summary.json"), "w"), indent=1)
with open(os.path.join(RES, "months_present.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["months_in_top1000", "pages", "pct_of_pages", "pct_of_views"])
    for k in range(1, 13): w.writerow([k, by_k[k], round(100 * by_k[k] / n, 1), round(100 * share[k], 1)])
print(json.dumps(summary, indent=1))

# Example page used in the post's hook: monthly views in the months it was in the top 1,000 (other months: below the list, unknown)
ex = {"page": "Superman_(2025_film)", "views_by_month": {str(m): M[m]["Superman_(2025_film)"] for m in M if "Superman_(2025_film)" in M[m]}}
json.dump(ex, open(os.path.join(RES, "example_superman.json"), "w"), indent=1); print(ex)
