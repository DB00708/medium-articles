"""Fetch Show HN posts from the public HN Algolia API (no key, no login) and keep only 3 numbers per post.
Kept fields: created_at_i (unix seconds), points, num_comments. No titles, no authors, no URLs.
Run:  python3 -I fetch_showhn.py 2026-01-01 2026-11-19 raw_local/showhn_raw.csv
Algolia returns at most 1000 hits per query, so a time slice that reports 1000+ hits is split in half."""
import csv, json, subprocess, sys, time, calendar, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

def get(url):
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "show-hn-hour-check/0.1"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:                      # python.org Python on macOS can fail on certificates: use curl
            if "CERTIFICATE_VERIFY_FAILED" in str(e):
                out = subprocess.run(["curl", "-sL", "-m", "30", url], capture_output=True, text=True).stdout
                try: return json.loads(out)
                except ValueError: pass
            time.sleep(1.5 * (attempt + 1))
    raise SystemExit("fetch failed: " + url)

def slice_url(a, b, page=0):
    nf = urllib.parse.quote("created_at_i>=%d,created_at_i<%d" % (a, b))
    return ("https://hn.algolia.com/api/v1/search_by_date?tags=show_hn&hitsPerPage=1000&page=%d"
            "&attributesToRetrieve=created_at_i,points,num_comments&attributesToHighlight=none&numericFilters=%s" % (page, nf))

def fetch_slice(a, b):
    d = get(slice_url(a, b))
    if d["nbHits"] >= 1000 and b - a > 3600:        # might be truncated: halve it
        m = (a + b) // 2
        return fetch_slice(a, m) + fetch_slice(m, b)
    return [(h["created_at_i"], h["points"] or 0, h["num_comments"] or 0) for h in d["hits"]]

def utc(day): return calendar.timegm(time.strptime(day, "%Y-%m-%d"))

if __name__ == "__main__":
    start, end, out = utc(sys.argv[1]), utc(sys.argv[2]), sys.argv[3]
    step = 2 * 86400
    spans = [(a, min(a + step, end)) for a in range(start, end, step)]
    t0 = time.time()
    with ThreadPoolExecutor(4) as ex: parts = list(ex.map(lambda s: fetch_slice(*s), spans))
    rows = sorted(r for p in parts for r in p)      # slices do not overlap, so no post is counted twice
    with open(out, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["created_at_i", "points", "num_comments"]); w.writerows(rows)
    print("slices %d, posts %d, %.0f s -> %s" % (len(spans), len(rows), time.time() - t0, out))
