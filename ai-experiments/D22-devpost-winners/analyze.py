"""Step 3. Winner vs matched non-winner (same hackathon), first-screen features. Aggregates only -> results/summary.json.
Run: python3 analyze.py   (reads data/projects.json)"""
import json, random, statistics as st
random.seed(22)
P = json.load(open("data/projects.json"))
W = [p for p in P if p["winner"]]; N = [p for p in P if not p["winner"]]
def share(rows, f): return 100 * sum(1 for r in rows if f(r)) / len(rows)
FEATS = {
  "video_first":    lambda r: r["media_first"] == "video",
  "any_video":      lambda r: r["n_videos"] > 0,
  "image_first":    lambda r: r["media_first"] == "image",
  "no_media":       lambda r: r["media_first"] == "none",
  "tagline_digit":  lambda r: r["tagline_digit"],
  "five_plus_images": lambda r: r["n_images"] >= 5,
}
NUM = {"n_images": "n_images", "tagline_words": "tagline_words", "story_words": "story_words", "built_with": "built_with", "authors": "authors"}
by = {}
for p in P: by.setdefault(p["hackathon"], []).append(p)
hs = list(by)
def boot(fn, reps=2000):
    out = []
    for _ in range(reps):
        rows = [p for h in random.choices(hs, k=len(hs)) for p in by[h]]
        w = [p for p in rows if p["winner"]]; n = [p for p in rows if not p["winner"]]
        out.append(fn(w, n))
    out.sort(); return round(out[int(.025 * reps)], 1), round(out[int(.975 * reps)], 1)
G = json.load(open("data/gallery.json"))
S = {"pool": {"projects": len(G), "winners": sum(r["winner"] for r in G), "hackathons": len({r["hackathon"] for r in G})}, "n_winners": len(W), "n_non_winners": len(N), "n_hackathons": len(hs), "shares": {}, "medians": {}, "ci95": {}}
for k, f in FEATS.items():
    a, b = share(W, f), share(N, f)
    S["shares"][k] = {"winners": round(a, 1), "others": round(b, 1), "gap_pp": round(a - b, 1)}
    S["ci95"][k] = boot(lambda w, n, f=f: share(w, f) - share(n, f))
for k, key in NUM.items():
    a, b = st.median(r[key] for r in W), st.median(r[key] for r in N)
    S["medians"][k] = {"winners": a, "others": b}
    S["ci95"][k + "_median_gap"] = boot(lambda w, n, key=key: st.median(r[key] for r in w) - st.median(r[key] for r in n))
# does team size explain the video gap? split by team size
S["video_by_team"] = {}
for name, lo, hi in (("1-2", 1, 2), ("3", 3, 3), ("4+", 4, 99)):
    w = [r for r in W if lo <= r["authors"] <= hi]; n = [r for r in N if lo <= r["authors"] <= hi]
    S["video_by_team"][name] = {"n_winners": len(w), "n_others": len(n),
        "any_video_winners": round(share(w, FEATS["any_video"]), 1) if w else None, "any_video_others": round(share(n, FEATS["any_video"]), 1) if n else None}
S["team_unknown"] = sum(1 for r in P if r["authors"] == 0)   # pages that list no team size: left out of the team-size splits
# pairs inside a hackathon: share of hackathons where winners' video share beats others'
beat = tie = lose = 0
for h, rs in by.items():
    w = [r for r in rs if r["winner"]]; n = [r for r in rs if not r["winner"]]
    if not w or not n: continue
    a, b = share(w, FEATS["any_video"]), share(n, FEATS["any_video"])
    beat += a > b; lose += a < b; tie += a == b
S["hackathons_video_winners_ahead"] = {"ahead": beat, "tied": tie, "behind": lose}

# screenshots: does the gap survive each team size, and does it depend on the cut?
S["five_plus_by_team"] = {}
for name, lo, hi in (("1-2", 1, 2), ("3", 3, 3), ("4+", 4, 99)):
    w = [r for r in W if lo <= r["authors"] <= hi]; n = [r for r in N if lo <= r["authors"] <= hi]
    S["five_plus_by_team"][name] = {"winners": round(share(w, lambda r: r["n_images"] >= 5), 1), "others": round(share(n, lambda r: r["n_images"] >= 5), 1)}
S["images_cut_check"] = {str(c): {"winners": round(share(W, lambda r, c=c: r["n_images"] >= c), 1), "others": round(share(N, lambda r, c=c: r["n_images"] >= c), 1)} for c in (1, 3, 5, 8)}
a = b = c = 0
for h, rs in by.items():
    w = [r for r in rs if r["winner"]]; n = [r for r in rs if not r["winner"]]
    if not w or not n: continue
    x, y = st.median(r["n_images"] for r in w), st.median(r["n_images"] for r in n)
    a += x > y; b += x == y; c += x < y
S["hackathons_images_median"] = {"winners_higher": a, "tied": b, "winners_lower": c}
S["video_and_5plus"] = {"winners": round(share(W, lambda r: r["n_videos"] > 0 and r["n_images"] >= 5), 1), "others": round(share(N, lambda r: r["n_videos"] > 0 and r["n_images"] >= 5), 1)}
S["nothing_at_all"] = {"winners": sum(1 for r in W if r["media_first"] == "none"), "others": sum(1 for r in N if r["media_first"] == "none")}
S["five_plus_given_video"] = {"winners": round(share([r for r in W if r["n_videos"] > 0], lambda r: r["n_images"] >= 5), 1), "others": round(share([r for r in N if r["n_videos"] > 0], lambda r: r["n_images"] >= 5), 1)}

def bins(rows):
    n = len(rows); f = lambda lo, hi: round(100 * sum(1 for r in rows if lo <= r["n_images"] <= hi) / n, 1)
    return {"0": f(0, 0), "1-4": f(1, 4), "5-7": f(5, 7), "8+": f(8, 999)}
S["screenshot_bins"] = {"winners": bins(W), "others": bins(N)}
json.dump(S, open("results/summary.json", "w"), indent=1)
print(json.dumps(S, indent=1))
