"""Reader tool: how often do links to YOUR site reach 10+ points on Hacker News, against all stories in the same window?
Public HN Algolia API, no key, no login, standard library plus curl for HTTPS (Python 3.9+).
Run:  python3 -I hn_domain_check.py medium.com 180        (domain, days back; default 180)
Matches the domain and its subdomains (name.medium.com counts for medium.com). Prints counts only, no titles, no names.
Baseline = every story in the window (links and text posts), counted with the API's own totals, one day at a time."""
import json, subprocess, sys, time, urllib.parse
from urllib.parse import urlparse
domain = (sys.argv[1] if len(sys.argv) > 1 else "medium.com").lower().removeprefix("www.")
days = int(sys.argv[2]) if len(sys.argv) > 2 else 180
now = int(time.time()); end = now - 14 * 86400; start = end - days * 86400       # stories older than 14 days: points have settled
def get(u):
    for i in range(5):
        try: return json.loads(subprocess.run(["curl", "-sL", "-m", "40", u], capture_output=True, text=True).stdout)
        except ValueError: time.sleep(2 * (i + 1))
    raise SystemExit("fetch failed")
API = "https://hn.algolia.com/api/v1/search_by_date?tags=story&attributesToHighlight=none&"
def nf(a, b, extra=""): return urllib.parse.quote("created_at_i>=%d,created_at_i<%d%s" % (a, b, extra))
def mine(a, b):
    d = get(API + "hitsPerPage=1000&restrictSearchableAttributes=url&query=" + urllib.parse.quote(domain) + "&attributesToRetrieve=points,url&numericFilters=" + nf(a, b))
    if d["nbHits"] >= 1000 and b - a > 3600: m = (a + b) // 2; return mine(a, m) + mine(m, b)
    out = []
    for h in d["hits"]:
        host = (urlparse(h.get("url") or "").hostname or "").lower().removeprefix("www.")
        if host == domain or host.endswith("." + domain): out.append(h.get("points") or 0)
    return out
pts = []
for a in range(start, end, 14 * 86400): pts += mine(a, min(a + 14 * 86400, end))
from concurrent.futures import ThreadPoolExecutor      # the API's count is only exact for small slices, so count one day at a time
def count(a, extra=""): return get(API + "hitsPerPage=0&numericFilters=" + nf(a, a + 86400, extra))["nbHits"]
with ThreadPoolExecutor(4) as ex:
    all_n = sum(ex.map(count, range(start, end, 86400)))
    all_hit = sum(ex.map(lambda a: count(a, ",points>=10"), range(start, end, 86400)))
n = len(pts); k = sum(p >= 10 for p in pts)
print("window: %d days ending 14 days ago" % days)
print("%-22s stories %7d   reached 10+ points: %6d  (%.1f%%)   with 1 point: %.1f%%" % (domain, n, k, 100.0 * k / max(n, 1), 100.0 * sum(p <= 1 for p in pts) / max(n, 1)))
print("%-22s stories %7d   reached 10+ points: %6d  (%.1f%%)" % ("all stories", all_n, all_hit, 100.0 * all_hit / all_n))
if n < 30: print("Fewer than 30 stories: too few to compare, read the number as a count, not a rate.")
