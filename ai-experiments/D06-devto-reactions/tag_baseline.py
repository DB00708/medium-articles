"""What share of posts in ONE Dev.to tag get a reaction? Optional: where does your own post stand?
Usage: python3 -I tag_baseline.py TAG [YOUR_MINUTES YOUR_REACTIONS]     example: python3 -I tag_baseline.py python 6 3
Bulk posters here = authors with 10+ posts inside the slice this script pulls (a few days for a big tag), not the 43-hour rule of the post.
Needs internet, no key, standard library only. Takes about 20 seconds."""
import json, subprocess, sys, time, urllib.request
from collections import Counter
from datetime import datetime
tag = sys.argv[1].lower().lstrip("#")
T = lambda s: datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")
def get(url):                                               # some macOS Pythons fail HTTPS: fall back to curl
    try:
        return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "tag-baseline"}), timeout=60))
    except urllib.error.URLError:
        return json.loads(subprocess.run(["curl", "-sf", url], capture_output=True, check=True).stdout)
posts, newest = [], None
for page in range(1, 13):                                   # 1,000 posts per page, newest first
    url = "https://dev.to/api/articles/latest?tag=%s&per_page=1000&page=%d" % (tag, page)
    try: rows = get(url)
    except Exception as e: sys.exit("Dev.to refused or failed (%s). Wait a minute and run it again." % e)
    if not rows: break
    posts += rows; newest = newest or T(rows[0]["published_at"])
    if (newest - T(rows[-1]["published_at"])).total_seconds() > 4 * 86400 and len(posts) > 1500: break
    time.sleep(2)
old = [p for p in posts if (newest - T(p["published_at"])).total_seconds() >= 72 * 3600]       # 3+ days old
bulk = {u for u, n in Counter(p["user"]["username"] for p in old).items() if n >= 10}         # bulk posters
old = [p for p in old if p["user"]["username"] not in bulk]
if len(old) < 100: sys.exit("Only %d usable posts for #%s. Try a bigger tag." % (len(old), tag))
share = lambda g, k: 100 * sum(p["public_reactions_count"] >= k for p in g) / max(len(g), 1)
print("#%s: %d posts, 3+ days old, bulk posters removed" % (tag, len(old)))
print("  got 1+ reaction: %.1f%%    got 5+: %.1f%%" % (share(old, 1), share(old, 5)))
for name, lo, hi in [("2 min or less", 0, 2), ("3 to 8 min", 3, 8), ("9 min or more", 9, 999)]:
    g = [p for p in old if lo <= p["reading_time_minutes"] <= hi]
    print("  %-14s n=%-5d 1+: %.1f%%" % (name, len(g), share(g, 1)))
if len(sys.argv) == 4:
    m, r = int(sys.argv[2]), int(sys.argv[3])
    print("Your post (%d min, %d reactions): %.1f%% of #%s posts got %d or more." % (m, r, share(old, max(r, 1)), tag, max(r, 1)))
