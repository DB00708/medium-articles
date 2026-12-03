"""Fetch the points of public Show HN posts (HN Algolia API, no key, no login).
Saves ONLY two numbers per post (created_at_i, points). No titles, no names, no links.
Run:  python3 -I fetch_public.py [out_file]     (about 20 seconds, 9 requests)
Algolia returns at most 1,000 hits per query, so we ask in 6-day slices.
If Python HTTPS fails on macOS (CERTIFICATE_VERIFY_FAILED) the script falls back to curl."""
import json, subprocess, sys, time, urllib.error, urllib.request

def get(url):
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "noise-test-demo/0.1"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.load(r)
    except urllib.error.URLError as e:
        if "CERTIFICATE_VERIFY_FAILED" not in str(e):
            raise
        out = subprocess.run(["curl", "-sL", "-m", "30", "-w", "\n%{http_code}", url],
                             capture_output=True, text=True).stdout
        body, code = out.rsplit("\n", 1)
        return int(code), json.loads(body)

out_file = sys.argv[1] if len(sys.argv) > 1 else "points.json"
now = int(time.time())
lo, hi = now - 75 * 86400, now - 14 * 86400          # 14+ days old, so points have settled
step = 6 * 86400
rows, a = [], lo
while a < hi:
    b = min(a + step, hi)
    url = ("https://hn.algolia.com/api/v1/search_by_date?tags=show_hn&hitsPerPage=1000"
           "&numericFilters=created_at_i%%3E%d,created_at_i%%3C%d" % (a, b))
    status, d = get(url)
    hits = d["hits"]
    print("slice", time.strftime("%d %b", time.gmtime(a)), "HTTP", status, "rows", len(hits),
          "(capped at 1000!)" if len(hits) >= 1000 else "")
    rows += [{"t": h["created_at_i"], "p": h["points"] or 0} for h in hits]
    a = b
json.dump({"fetched_at": now, "from": lo, "to": hi, "posts": rows}, open(out_file, "w"))
print("saved %d posts to %s" % (len(rows), out_file))
