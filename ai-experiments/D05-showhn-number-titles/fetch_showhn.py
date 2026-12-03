"""Pull Show HN stories from the public HN Algolia API (no key) in 6-day slices.
Algolia returns at most 1000 hits per query, so we ask slice by slice.
Run: python3 -I fetch_showhn.py RAW_DIR   (writes slice_*.json into RAW_DIR; keep RAW_DIR out of any public repo)"""
import json, os, subprocess, sys, time, urllib.error, urllib.request

def get(url):
    """urllib first; fall back to curl when Python on macOS lacks root certificates."""
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "showhn-count/0.1"}), timeout=30) as r:
            return r.status, json.load(r)
    except urllib.error.URLError as e:
        if "CERTIFICATE_VERIFY_FAILED" not in str(e):
            raise
        out = subprocess.run(["curl", "-sL", "-m", "30", "-w", "\n%{http_code}", url], capture_output=True, text=True).stdout
        body, code = out.rsplit("\n", 1)
        return int(code), json.loads(body)

if __name__ == "__main__":
    raw = sys.argv[1] if len(sys.argv) > 1 else "raw"
    os.makedirs(raw, exist_ok=True)
    now = int(time.time()); lo, hi, step = now - 62 * 86400, now - 14 * 86400, 6 * 86400  # posts at least 14 days old: points have settled
    for i in range(8):
        a, b = lo + i * step, min(lo + (i + 1) * step, hi)
        url = ("https://hn.algolia.com/api/v1/search_by_date?tags=show_hn&hitsPerPage=1000"
               "&numericFilters=created_at_i%%3E%d,created_at_i%%3C%d" % (a, b))
        status, d = get(url)
        print("slice", i, "HTTP", status, "hits", len(d["hits"]), "nbHits", d["nbHits"])
        json.dump({"a": a, "b": b, "status": status, "nbHits": d["nbHits"], "hits": d["hits"]}, open(os.path.join(raw, "slice_%d.json" % i), "w"))
