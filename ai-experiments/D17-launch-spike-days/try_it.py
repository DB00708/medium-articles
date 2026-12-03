"""Check any launch yourself. Usage: python3 -I try_it.py "Article_Title" YYYY-MM-DD  [more pairs ...]
Prints peak day, days the spike stayed at half the peak or more, and days from peak until views fell to half / a quarter.
Needs python3 and curl only. Public Wikimedia API, no key. Day 0 = the date you give."""
import json, subprocess, sys, datetime as dt, urllib.parse
def run(title, day0):
    d0 = dt.date.fromisoformat(day0)
    url = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/en.wikipedia/all-access/user/"
           f"{urllib.parse.quote(title, safe='()_')}/daily/{d0:%Y%m%d}/{d0 + dt.timedelta(days=60):%Y%m%d}")
    rows = json.loads(subprocess.run(["curl", "-s", "-m", "30", "-A", "try-it-script", url], capture_output=True, text=True).stdout).get("items")
    if not rows: return print(f"{title:28} no data (check the exact article title)")
    v = {(dt.datetime.strptime(r["timestamp"][:8], "%Y%m%d").date() - d0).days: r["views"] for r in rows}
    pk = max(v, key=v.get); P = v[pk]
    lo = hi = pk
    while lo - 1 in v and v[lo - 1] >= P / 2: lo -= 1
    while hi + 1 in v and v[hi + 1] >= P / 2: hi += 1
    fb = lambda f: next((k - pk for k in range(pk + 1, 61) if k in v and v[k] <= P * f), None)
    print(f"{title:28} peak day {pk:>2} ({P:,} views)  at >= half of peak for {hi - lo + 1} days  halved +{fb(.5)} days  quarter +{fb(.25)} days")
a = sys.argv[1:]
for t, d in zip(a[::2], a[1::2]): run(t, d)
