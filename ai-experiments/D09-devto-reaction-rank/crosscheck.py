"""Cross-check: pick 15 posts with 1+ reactions from cache/ (fixed seed 9), ask Dev.to's single-post endpoint
for each, and compare the reaction count with the one saved in the list page. Needs network.
Run from this folder:  python3 -I crosscheck.py cache > results/extra_checks.txt"""
import calendar, glob, json, os, random, subprocess, sys, time
cache = sys.argv[1] if len(sys.argv) > 1 else "cache"
STUDY_TIME = calendar.timegm(time.strptime("2026-12-03", "%Y-%m-%d"))
ts = lambda a: calendar.timegm(time.strptime(a["published_at"][:19], "%Y-%m-%dT%H:%M:%S"))
posts = {}
for f in glob.glob(os.path.join(cache, "*_p*.json")):
    for a in json.load(open(f)):
        posts[a["id"]] = a
print("unique posts in cache (all ages): %d" % len(posts))
pool = sorted(i for i, a in posts.items() if a["public_reactions_count"] >= 1 and ts(a) < STUDY_TIME - 14 * 86400)
random.seed(9); pick = random.sample(pool, 15)
pairs = []
for i in pick:
    for wait in (0, 15, 30, 60):
        time.sleep(wait + 1)
        out = subprocess.run(["curl", "-sf", "-A", "reaction-rank/0.1", "-m", "40", "https://dev.to/api/articles/%d" % i], capture_output=True, text=True).stdout
        if out: break
    pairs.append((posts[i]["public_reactions_count"], json.loads(out)["public_reactions_count"]))
print("cross-check (list count, single-article count), 15 posts with 1+ reactions, 14+ days old: %s" % pairs)
print("same count in %d of 15; list count lower than single in %d; higher in %d" % (
    sum(a == b for a, b in pairs), sum(a < b for a, b in pairs), sum(a > b for a, b in pairs)))
