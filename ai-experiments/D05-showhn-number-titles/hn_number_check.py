import json, re, subprocess, time, urllib.request
cut = int(time.time()) - 14 * 86400   # only posts at least 14 days old, so their points have settled
url = "https://hn.algolia.com/api/v1/search_by_date?tags=show_hn&hitsPerPage=1000&numericFilters=created_at_i%3C" + str(cut)
try:
    hits = json.load(urllib.request.urlopen(url, timeout=30))["hits"]
except Exception:   # python.org Python on macOS often lacks root certificates: fall back to curl
    hits = json.loads(subprocess.run(["curl", "-sL", url], capture_output=True, text=True).stdout)["hits"]
for name, want in (("with a number", True), ("no number", False)):
    pts = [h["points"] or 0 for h in hits if bool(re.search(r"\d", re.sub(r"^\s*show hn\s*[:\-]?\s*", "", h["title"], flags=re.I))) == want]
    print("%-14s n=%4d  hit 10+ points: %4.1f%%" % (name, len(pts), 100 * sum(p >= 10 for p in pts) / len(pts)))
