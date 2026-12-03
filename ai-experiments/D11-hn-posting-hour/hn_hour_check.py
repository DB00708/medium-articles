# hn_hour_check.py: which hours of YOUR day did Show HN posts reach 10+ points? Public API, no key, stdlib only.
# Run:  python3 -I hn_hour_check.py 5.5      (5.5 = your offset from UTC in hours; use -5 for New York in winter)
import json, subprocess, sys, time, random, urllib.parse, urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
tz, days = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0, int(sys.argv[2]) if len(sys.argv) > 2 else 180
end = int(time.time()) - 14 * 86400                      # skip the last 14 days: points are still moving
spans = [(a, min(a + 2 * 86400, end)) for a in range(end - days * 86400, end, 2 * 86400)]

def get(url):                                           # urllib first; curl if macOS Python lacks root certificates
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "hn-hour-check"}), timeout=30) as r:
            return json.load(r)
    except Exception:
        return json.loads(subprocess.run(["curl", "-sL", "-m", "30", url], capture_output=True, text=True, check=True).stdout)

def posts(span):                                        # about 250 posts per 2 days, under the API's 1000-hit cap
    nf = urllib.parse.quote("created_at_i>=%d,created_at_i<%d" % span)
    url = ("https://hn.algolia.com/api/v1/search_by_date?tags=show_hn&hitsPerPage=1000&attributesToHighlight=none"
           "&attributesToRetrieve=created_at_i,points&numericFilters=" + nf)
    return [(h["created_at_i"], h["points"] or 0) for h in get(url)["hits"]]

with ThreadPoolExecutor(4) as ex: rows = [r for part in ex.map(posts, spans) for r in part]
by = defaultdict(list)
for t, p in rows: by[int(((t / 3600) + tz) % 24)].append(p >= 10)
rate = lambda v: 100 * sum(v) / len(v)
print("Show HN posts checked: %d, last %d days (skipping the newest 14). Hours are UTC%+g." % (len(rows), days, tz))
print("hour  posts  share with 10+ points")
for h in range(24): print("%02d    %4d   %4.1f%%  %s" % (h, len(by[h]), rate(by[h]), "#" * round(rate(by[h]) * 2)))
rank = sorted(by, key=lambda h: rate(by[h]))
print("Bad six (lowest rates): %s   Good six (highest rates): %s" % (sorted(rank[:6]), sorted(rank[-6:])))
print("All hours: %.1f%% of posts reach 10+ points." % rate([x for v in by.values() for x in v]))
obs, lab, val, beat = rate(by[rank[-1]]) - rate(by[rank[0]]), [h for h in by for _ in by[h]], [x for h in by for x in by[h]], 0
random.seed(1)
for _ in range(300):                                    # shuffle the hour labels: how big a gap does luck make?
    random.shuffle(lab); g = defaultdict(list)
    for l, v in zip(lab, val): g[l].append(v)
    beat += max(map(rate, g.values())) - min(map(rate, g.values())) >= obs
print("Best-minus-worst hour: %.1f percentage points. Luck alone matched that in %d of 300 shuffles." % (obs, beat))
