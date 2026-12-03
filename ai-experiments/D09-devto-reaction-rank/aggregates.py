"""Offline: read the saved pages in ./cache and print the aggregate numbers used in the post.
Run from this folder:  python3 -I aggregates.py cache > results/aggregates.txt   (no network)"""
import calendar, csv, glob, json, os, sys, time
cache = sys.argv[1] if len(sys.argv) > 1 else "cache"
TAGS = ["python", "javascript", "webdev", "ai", "beginners", "rust", "career", "opensource"]
STUDY_TIME = calendar.timegm(time.strptime("2026-12-03", "%Y-%m-%d"))
ts = lambda a: calendar.timegm(time.strptime(a["published_at"][:19], "%Y-%m-%dT%H:%M:%S"))
data = {}
for t in TAGS:
    seen, rows = set(), []
    for f in sorted(glob.glob(os.path.join(cache, t + "_p*.json")), key=lambda x: int(x.rsplit("_p", 1)[1][:-5])):
        for a in json.load(open(f)):
            if a["id"] not in seen: seen.add(a["id"]); rows.append(a)
        # same stopping rule as reaction_rank.py: stop paging once 2,000 posts are 14+ days old
        if sum(ts(a) < STUDY_TIME - 14 * 86400 for a in rows) >= 2000: break
    data[t] = rows
def q(r, p): r = sorted(r); return r[int(p * (len(r) - 1))]
BINS = [("0", 0, 0), ("1", 1, 1), ("2-4", 2, 4), ("5-9", 5, 9), ("10-19", 10, 19), ("20+", 20, 10**9)]
out = {}
print("tag, n_old (>=14 days at fetch time), zero, share_zero, p90, p99, max, reach20, share_reach20")
pool, pool_ids = [], {}
for t in TAGS:
    # posts at least 14 days old on the day of the fetch (3 Dec 2026)
    old_rows = [a for a in data[t] if ts(a) < STUDY_TIME - 14 * 86400]
    r = [a["public_reactions_count"] for a in old_rows]
    for a in old_rows: pool_ids[a["id"]] = a["public_reactions_count"]    # a post with two of our tags counts once here
    z = sum(x == 0 for x in r); k = sum(x >= 20 for x in r)
    print("%s, %d, %d, %.1f%%, %d, %d, %d, %d, %.2f%%" % (t, len(r), z, 100 * z / len(r), q(r, .9), q(r, .99), max(r), k, 100 * k / len(r)))
    out[t] = {"n": len(r), "zero": z, "p90": q(r, .9), "p99": q(r, .99), "max": max(r), "reach20": k,
              "bins": {b: sum(lo <= x <= hi for x in r) for b, lo, hi in BINS}}
pool = list(pool_ids.values()); n = len(pool)
print("\nPOOLED over %d tags, each post counted once: n=%d (sum of the 8 tag counts: %d)" % (len(TAGS), n, sum(out[t]["n"] for t in TAGS)))
print("zero: %d (%.1f%%)" % (sum(x == 0 for x in pool), 100 * sum(x == 0 for x in pool) / n))
for th in (1, 2, 5, 6, 10, 20, 50):
    k = sum(x >= th for x in pool); print("at least %d: %d (%.2f%%), about 1 in %d" % (th, k, 100 * k / n, round(n / k) if k else 0))
print("pooled p90 %d, p99 %d, p99.9 %d" % (q(pool, .9), q(pool, .99), q(pool, .999)))
nz = [x for x in pool if x > 0]
print("posts with 1+ reaction: %d; of those, 20+: %d (%.1f%%)" % (len(nz), sum(x >= 20 for x in nz), 100 * sum(x >= 20 for x in nz) / len(nz)))
# rust check: how much of the 20+ group is one tag with a 4-month window?
rust_ids = {a["id"] for a in data["rust"] if ts(a) < STUDY_TIME - 14 * 86400}
nr = [v for i, v in pool_ids.items() if i not in rust_ids]
print("posts tagged rust (old enough): %d; of the %d posts at 20+, %d are rust-tagged" % (len(rust_ids), sum(x >= 20 for x in pool), sum(pool_ids[i] >= 20 for i in rust_ids)))
print("WITHOUT any rust-tagged post: n=%d, zero %.1f%%, 20+: %d, about 1 in %d, p99 %d" % (len(nr), 100 * sum(x == 0 for x in nr) / len(nr), sum(x >= 20 for x in nr), round(len(nr) / sum(x >= 20 for x in nr)), q(nr, .99)))
print("tags where 20 reactions is above the p99: %d of %d" % (sum(out[t]["p99"] < 20 for t in TAGS), len(TAGS)))
# age check: does waiting longer change the picture? posts 14-20 days old vs 21+ days old (tags with both)
print("\nAGE CHECK (share with zero reactions): 14-20 days old vs 21+ days old")
for t in TAGS:
    a1 = [a["public_reactions_count"] for a in data[t] if 14 * 86400 < STUDY_TIME - ts(a) < 21 * 86400]
    a2 = [a["public_reactions_count"] for a in data[t] if STUDY_TIME - ts(a) >= 21 * 86400]
    f = lambda r: "%.1f%% of %d" % (100 * sum(x == 0 for x in r) / len(r), len(r)) if r else "none"
    print("%s: %s | %s" % (t, f(a1), f(a2)))
out["_pooled_unique"] = {"n": n, "zero": sum(x == 0 for x in pool),
    "at_least": {str(th): sum(x >= th for x in pool) for th in (1, 2, 5, 6, 10, 20, 50)}, "p90": q(pool, .9), "p99": q(pool, .99)}
out["_without_rust"] = {"n": len(nr), "zero": sum(x == 0 for x in nr), "reach20": sum(x >= 20 for x in nr), "p99": q(nr, .99)}
json.dump(out, open("results/aggregates.json", "w"), indent=1)
with open("results/pooled_bins.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["reactions"] + TAGS + ["all"])
    for b, lo, hi in BINS: w.writerow([b] + [out[t]["bins"][b] for t in TAGS] + [sum(out[t]["bins"][b] for t in TAGS)])
