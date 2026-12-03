"""Count which Dev.to posts get a reaction. Reads the pages saved by fetch.py, writes aggregates only.
Usage: python3 -I analyze.py RAW_DIR OUT_DIR
Nothing here prints or saves a username, a title or a post URL."""
import csv, glob, json, math, os, sys, collections, datetime, statistics
MIN_AGE_H = 72      # keep posts at least 3 days old when the feed was read
HEAVY_AT = 10       # an author with this many posts in the window is a "bulk poster"
MIN_TAG_N = 150     # smallest tag group we report
BANDS = [("1 min or less", 0, 1), ("2", 2, 2), ("3", 3, 3), ("4-5", 4, 5), ("6-8", 6, 8), ("9-12", 9, 12), ("13+", 13, 999)]
BANDS_L = [("2 or less", 0, 2)] + BANDS[2:]
T = lambda s: datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")

def wilson(k, n, z=1.96):
    if n == 0: return (0, 0)
    p = k / n; d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d; h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (c - h, c + h)

def stats(rows):
    x = [r["public_reactions_count"] for r in rows]; n = len(x)
    k1 = sum(v >= 1 for v in x); k5 = sum(v >= 5 for v in x); k10 = sum(v >= 10 for v in x)
    lo, hi = wilson(k1, n)
    return dict(n=n, any=k1, any_pct=round(100 * k1 / n, 1) if n else 0, ci_lo=round(100 * lo, 1), ci_hi=round(100 * hi, 1),
                five_pct=round(100 * k5 / n, 1) if n else 0, ten_pct=round(100 * k10 / n, 1) if n else 0,
                median=statistics.median(x) if n else 0, zero_pct=round(100 * (n - k1) / n, 1) if n else 0)

def write(path, header, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)

def main(raw, out):
    os.makedirs(out, exist_ok=True)
    rows = {}
    for fn in glob.glob(os.path.join(raw, "latest_p*.json")):
        for r in json.load(open(fn)): rows[r["id"]] = r
    rows = list(rows.values())
    asof = max(T(r["published_at"]) for r in rows)
    first = min(T(r["published_at"]) for r in rows)
    age = lambda r: (asof - T(r["published_at"])).total_seconds() / 3600
    S = [r for r in rows if age(r) >= MIN_AGE_H]
    s_first, s_last = min(T(r["published_at"]) for r in S), max(T(r["published_at"]) for r in S)
    out_lines = []
    P = lambda *a: out_lines.append(" ".join(str(x) for x in a))
    P("feed read at (newest post):", asof, "| oldest post fetched:", first, "| posts fetched:", len(rows))
    P("kept (age >= %d h): n=%d, published %s to %s" % (MIN_AGE_H, len(S), s_first, s_last))
    allst = stats(S); P("ALL", allst)
    # 1. does age still matter? (all fetched posts, 12 h bins)
    bins = collections.defaultdict(list)
    for r in rows: bins[int(age(r) // 12)].append(r)
    write(os.path.join(out, "age_check.csv"), ["age_days_from", "n", "any_pct", "five_pct"],
          [[k / 2, stats(v)["n"], stats(v)["any_pct"], stats(v)["five_pct"]] for k, v in sorted(bins.items())])
    # 2. author volume (posts by the same author inside the kept window), usernames never leave this function
    vol = collections.Counter(r["user"]["username"] for r in S)
    heavy = {u for u, v in vol.items() if v >= HEAVY_AT}
    VB = [("1 post", 1, 1), ("2-4", 2, 4), ("5-9", 5, 9), ("10-19", 10, 19), ("20+", 20, 10 ** 6)]
    vrows = []
    for name, lo, hi in VB:
        g = [r for r in S if lo <= vol[r["user"]["username"]] <= hi]; s = stats(g); vrows.append([name, s["n"], s["any_pct"], s["ci_lo"], s["ci_hi"]])
        P("author volume", name, s)
    write(os.path.join(out, "by_author_volume.csv"), ["posts_in_window", "n", "any_pct", "ci_lo", "ci_hi"], vrows)
    H = [r for r in S if r["user"]["username"] in heavy]
    P("bulk posters (>=%d posts): authors=%d posts=%d share_of_posts=%.1f%%" % (HEAVY_AT, len(heavy), len(H), 100 * len(H) / len(S)), stats(H))
    P("authors in window:", len(vol), "| zero-reaction posts from bulk posters: %.1f%%" % (100 * sum(r["public_reactions_count"] == 0 for r in H) / sum(r["public_reactions_count"] == 0 for r in S)))
    P("non-bulk authors (1-9 posts)", stats([r for r in S if r["user"]["username"] not in heavy]))
    P("window hours: %.1f" % ((s_last - s_first).total_seconds() / 3600))
    NT = [r for r in S if not r["tag_list"]]; P("no tags", stats(NT)); P("no tags, bulk excluded", stats([r for r in NT if r["user"]["username"] not in heavy]))
    # 3. the clean set: not a bulk poster, at least one tag
    L = [r for r in S if r["user"]["username"] not in heavy and r["tag_list"]]
    P("CLEAN SET (not bulk, has a tag)", stats(L))
    # 4. reading time
    for tag, G, bands in [("all", S, BANDS), ("clean", L, BANDS_L)]:
        rr = []
        for name, lo, hi in bands:
            g = [r for r in G if lo <= r["reading_time_minutes"] <= hi]; s = stats(g); rr.append([name, s["n"], s["any_pct"], s["ci_lo"], s["ci_hi"], s["five_pct"]]); P("reading time", tag, name, s)
        write(os.path.join(out, "by_reading_time_%s.csv" % tag), ["minutes", "n", "any_pct", "ci_lo", "ci_hi", "five_pct"], rr)
    # 5. tags (clean set), tag appears in tag_list
    cnt = collections.Counter(t for r in L for t in r["tag_list"])
    trows = []
    for t, n in cnt.most_common():
        if n < MIN_TAG_N: break
        s = stats([r for r in L if t in r["tag_list"]]); trows.append([t, s["n"], s["any_pct"], s["ci_lo"], s["ci_hi"], s["five_pct"]]); P("tag", t, s)
    trows.sort(key=lambda x: -x[2])
    write(os.path.join(out, "by_tag_clean.csv"), ["tag", "n", "any_pct", "ci_lo", "ci_hi", "five_pct"], trows)
    # 6. do the two effects overlap? reading time inside AI-cluster tags and outside
    AI = {"ai", "llm", "agents", "mcp", "machinelearning"}
    jr = []
    for name, f in [("AI-cluster tag", lambda r: bool(AI & set(r["tag_list"]))), ("other tags", lambda r: not (AI & set(r["tag_list"])))]:
        for bn, lo, hi in [("2 or less", 0, 2), ("3-8", 3, 8), ("9+", 9, 999)]:
            g = [r for r in L if f(r) and lo <= r["reading_time_minutes"] <= hi]; s = stats(g); jr.append([name, bn, s["n"], s["any_pct"], s["ci_lo"], s["ci_hi"]]); P("joint", name, bn, s)
    write(os.path.join(out, "joint_tag_length.csv"), ["tag_group", "minutes", "n", "any_pct", "ci_lo", "ci_hi"], jr)
    P("share of clean set posts in an AI-cluster tag: %.1f%%" % (100 * sum(bool(AI & set(r["tag_list"])) for r in L) / len(L)))
    P("languages (kept set): en %.1f%%" % (100 * sum(r["language"] == "en" for r in S) / len(S)))
    open(os.path.join(out, "summary.txt"), "w").write("\n".join(out_lines) + "\n")
    print("\n".join(out_lines))
if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
