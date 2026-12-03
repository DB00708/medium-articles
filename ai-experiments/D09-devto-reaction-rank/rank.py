import calendar, json, subprocess, sys, time, urllib.request

tag = (sys.argv[1] if len(sys.argv) > 1 else "python").lower().lstrip("#")
mine = int(sys.argv[2]) if len(sys.argv) > 2 else 20

def get(url):
    err = "no answer"
    for wait in (0, 15, 30, 60):              # Dev.to says "Retry later" (HTTP 429) if you ask too fast
        time.sleep(wait)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "reaction-rank/0.1"})
            return json.load(urllib.request.urlopen(req, timeout=40))
        except Exception as e:                 # 429, or no root certificates (python.org Python on macOS)
            err = str(e)
            out = subprocess.run(["curl", "-sf", "-A", "reaction-rank/0.1", "-m", "40", url],
                                 capture_output=True, text=True).stdout
            if out:
                return json.loads(out)
    sys.exit("Could not read Dev.to (%s). If it says 429, wait a few minutes and run again." % err)

cut, old, seen = time.time() - 14 * 86400, [], set()
for page in range(1, 31):                      # newest first; stop at 2,000 posts that are 14+ days old
    rows = get("https://dev.to/api/articles/latest?tag=%s&per_page=1000&page=%d" % (tag, page))
    for a in rows:
        t = calendar.timegm(time.strptime(a["published_at"][:19], "%Y-%m-%dT%H:%M:%S"))
        if a["id"] not in seen and t < cut:
            seen.add(a["id"]); old.append(a["public_reactions_count"])
    print("page", page, "- posts old enough so far:", len(old), flush=True)
    if len(rows) < 1000 or len(old) >= 2000:
        break
    time.sleep(3)

old.sort(); n = len(old)
if n < 100:
    sys.exit("Only %d old posts with #%s. Too few to say anything." % (n, tag))
q = lambda p: old[int(p * (n - 1))]
zero = sum(x == 0 for x in old)
print("\nChecked %d posts tagged #%s, at least 14 days old." % (n, tag))
print("Median %d | p90 %d | p99 %d | max %d" % (q(.5), q(.9), q(.99), old[-1]))
print("Zero reactions: %d of %d (%.0f%%)" % (zero, n, 100 * zero / n))
print("Posts with at least %d reactions: %d of %d" % (mine, sum(x >= mine for x in old), n))
print("Your %d reactions beat %d of them." % (mine, sum(x < mine for x in old)))
print("Cannot know: your audience size, why a post did well, or other platforms.")
