"""Fetch every Hacker News story that has a link from the public HN Algolia API (no key, no login).
Kept fields per story: created_at_i, points, num_comments, is_show (title starts with 'Show HN'), host (the site part of the link only).
No titles, no authors, no full URLs, no story ids.
Run:  python3 -I fetch_stories.py 2026-01-01 2026-11-19 raw_local/stories_raw.csv
Algolia returns at most 1000 hits per query, so a slice that reports 1000+ hits is split in half."""
import csv, json, subprocess, sys, time, calendar, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse

def get(url):
    for attempt in range(5):
        out = subprocess.run(["curl", "-sL", "-m", "40", url], capture_output=True, text=True).stdout
        try: return json.loads(out)
        except ValueError: time.sleep(1.5 * (attempt + 1))
    raise SystemExit("fetch failed: " + url)

def slice_url(a, b):
    nf = urllib.parse.quote("created_at_i>=%d,created_at_i<%d" % (a, b))
    return ("https://hn.algolia.com/api/v1/search_by_date?tags=story&hitsPerPage=1000&page=0"
            "&attributesToRetrieve=created_at_i,points,num_comments,url,title&attributesToHighlight=none&numericFilters=" + nf)

def host(u):
    try: h = (urlparse(u).hostname or "").lower()
    except ValueError: return ""
    return h[4:] if h.startswith("www.") else h

NOURL, SEEN = [0], [0]                                        # counters for the completeness line

def fetch_slice(a, b):
    d = get(slice_url(a, b))
    if d["nbHits"] >= 1000 and b - a > 600:
        m = (a + b) // 2
        return fetch_slice(a, m) + fetch_slice(m, b)
    rows = []
    NOURL[0] += sum(1 for h in d["hits"] if not h.get("url")); SEEN[0] += len(d["hits"])
    for h in d["hits"]:
        if not h.get("url"): continue                       # Ask HN and text posts have no link: not part of this study
        rows.append((h["created_at_i"], h.get("points") or 0, h.get("num_comments") or 0,
                     int((h.get("title") or "").lower().startswith("show hn")), host(h["url"])))
    return rows

def utc(day): return calendar.timegm(time.strptime(day, "%Y-%m-%d"))

if __name__ == "__main__":
    start, end, out = utc(sys.argv[1]), utc(sys.argv[2]), sys.argv[3]
    step = 86400
    spans = [(a, min(a + step, end)) for a in range(start, end, step)]
    t0 = time.time()
    with ThreadPoolExecutor(4) as ex: parts = list(ex.map(lambda s: fetch_slice(*s), spans))
    rows = sorted(r for p in parts for r in p)
    with open(out, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["created_at_i", "points", "num_comments", "is_show", "host"]); w.writerows(rows)
    print("slices %d, stories seen %d, without link (dropped) %d, linked stories kept %d, %.0f s -> %s" % (len(spans), SEEN[0], NOURL[0], len(rows), time.time() - t0, out))
