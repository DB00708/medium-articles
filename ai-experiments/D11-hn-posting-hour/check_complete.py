"""Completeness check: for each 2-day slice, compare the API's own hit count (nbHits) with the rows we kept.
Run:  python3 -I check_complete.py 2026-01-01 2026-11-19 raw_local/showhn_raw.csv
(the API's nbHits is only trusted for small slices, so each slice is 2 days, about 250 posts)"""
import csv, sys, urllib.parse, json, subprocess, calendar, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
def get(url):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "show-hn-hour-check/0.1"}), timeout=30) as r: return json.load(r)
        except Exception as e:
            if "CERTIFICATE_VERIFY_FAILED" in str(e):
                try: return json.loads(subprocess.run(["curl", "-sL", "-m", "30", url], capture_output=True, text=True).stdout)
                except ValueError: pass
            time.sleep(1.5 * (attempt + 1))
    raise SystemExit("fetch failed")
utc = lambda d: calendar.timegm(time.strptime(d, "%Y-%m-%d"))
a0, b0 = utc(sys.argv[1]), utc(sys.argv[2])
ts = [int(r["created_at_i"]) for r in csv.DictReader(open(sys.argv[3]))]
spans = [(a, min(a + 2 * 86400, b0)) for a in range(a0, b0, 2 * 86400)]
def nb(s):
    nf = urllib.parse.quote("created_at_i>=%d,created_at_i<%d" % s)
    return get("https://hn.algolia.com/api/v1/search_by_date?tags=show_hn&hitsPerPage=0&numericFilters=" + nf)["nbHits"]
with ThreadPoolExecutor(4) as ex: api = list(ex.map(nb, spans))
mine = [sum(a <= t < b for t in ts) for a, b in spans]
bad = [(i, x, y) for i, (x, y) in enumerate(zip(api, mine)) if x != y]
print("slices %d, API total %d, kept %d, slices that differ %d, over 1000 hits %d" % (len(spans), sum(api), sum(mine), len(bad), sum(x >= 1000 for x in api)))
