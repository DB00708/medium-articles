"""D31 claim check. Every number the wrap-up post quotes is re-derived here from the results files of the
twelve posts it summarises (D05, D06, D09, D10, D11, D12, D16, D18, D19, D20, D22, D23). No network, no new data.
Run from this folder:  python3 -I check_claims.py [path/to/articles-v3]
Needs the sibling experiment folders (same layout as the GitHub ai-experiments folder). Aggregates only."""
import csv, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))                       # repo-v3 / ai-experiments
ARTICLES = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "..", "articles-v3")
J = lambda d, f: json.load(open(os.path.join(ROOT, d, "results", f)))
T = lambda d, f: open(os.path.join(ROOT, d, "results", f)).read()
def C(d, f):
    with open(os.path.join(ROOT, d, "results", f)) as fh: return list(csv.DictReader(fh))

rows = []     # (id, source post, what the post says, value computed from the results file, how)
def claim(i, post, says, value, how):
    rows.append((i, post, says, value, how))

# ---- D09: Dev.to reaction ladder
a = J("D09-devto-reaction-rank", "aggregates.json"); p = a["_pooled_unique"]; n = p["n"]
claim("D09-n", "D09", "16,749 posts", n, "pooled unique posts")
claim("D09-zero", "D09", "85% got zero", round(100 * p["zero"] / n), "zero / n")
claim("D09-ge1", "D09", "15.3% got 1 or more", round(100 * p["at_least"]["1"] / n, 1), "at_least[1] / n")
claim("D09-ge2", "D09", "4.6% got 2 or more", round(100 * p["at_least"]["2"] / n, 1), "at_least[2] / n")
claim("D09-ge20", "D09", "31 posts got 20 or more", p["at_least"]["20"], "at_least[20]")
claim("D09-1in", "D09", "1 in 540", round(n / p["at_least"]["20"]), "n / at_least[20]")
w = a["_without_rust"]
claim("D09-norust", "D09", "11 of 14,361, about 1 in 1,306", (w["reach20"], w["n"], round(w["n"] / w["reach20"])), "without rust")

# ---- D11 + D05: Show HN
s11 = T("D11-hn-posting-hour", "summary.txt")
claim("D11-n", "D11", "44,607 posts", int(re.search(r"Show HN posts: (\d+)", s11).group(1)), "summary.txt")
oos = {(r["group"], r["half"].split()[0]): r for r in C("D11-hn-posting-hour", "out_of_sample.csv")}
g, b = oos[("top6_from_first_half", "second")], oos[("bottom6_from_first_half", "second")]
claim("D11-good6", "D11", "good six 9.6% (n=5,303) on posts never used to pick", (round(float(g["pct10"]), 1), int(g["n"])), "out_of_sample.csv")
claim("D11-bad6", "D11", "bad six 6.4% (n=5,252)", (round(float(b["pct10"]), 1), int(b["n"])), "out_of_sample.csv")
pd_ = {r["points"]: r for r in C("D05-showhn-number-titles", "points_distribution.csv")}
claim("D05-n", "D05", "6,842 posts", sum(int(r["n"]) for r in pd_.values()), "points_distribution.csv")
def at_least(k):                                   # posts with k or more points, from the D05 bins
    bins = [("2-4", 2), ("5-9", 5), ("10-49", 10), ("50-199", 50), ("200+", 200)]
    return sum(int(pd_[b]["n"]) for b, lo in bins if lo >= k)
claim("D05-ge10", "D05", "6.8% reached 10 points", round(100 * at_least(10) / 6842, 1), "bins 10-49, 50-199, 200+")
claim("script-bars", "D31", "where_am_i.py counts: devto {1:2563,2:770,5:384,10:89,20:31}; showhn {2:3931,5:994,10:467,50:186}",
      (tuple(p["at_least"][k] for k in ("1", "2", "5", "10", "20")), (at_least(2), at_least(5), at_least(10), at_least(50))), "aggregates.json, points_distribution.csv")
claim("D05-le4", "D05", "85 of every 100 got 4 or fewer", round(float(pd_["0-1"]["pct"]) + float(pd_["2-4"]["pct"])), "0-1 + 2-4 shares")
ex = T("D05-showhn-number-titles", "extra_checks.txt"); sm = T("D05-showhn-number-titles", "summary.txt")
m = re.search(r"^number\s+\d+\s+\d+\s+[\d.]+ vs [\d.]+\s+([\d.]+)% v ([\d.]+)\s*%", sm, re.M)
claim("D05-number", "D05", "9.5 vs 6.2 hits per 100 (title with a number vs without)", (m.group(1), m.group(2)), "summary.txt flag table")
m = re.search(r"title mentions AI\s+with number\s+([\d.]+)% \(n=(\d+)\), without\s+([\d.]+)% \(n=(\d+)\), gap ([-+\d.]+) \(([-+\d.]+)\.\.([-+\d.]+)\)", ex)
claim("D05-ai", "D05", "AI titles: 4.4% vs 6.1%, gap -1.7 (-4.3 to +1.1), range holds zero", m.groups(), "extra_checks.txt")

# ---- D20: Medium links on Hacker News
g20 = {r["group"]: r for r in C("D20-hn-medium-links", "groups.csv")}
s20 = T("D20-hn-medium-links", "summary.txt")
oth = re.search(r"Other blogging platforms\s+n=\s*(\d+)\s+10\+ pts ([\d.]+)%", s20)
claim("D20-medium", "D20", "Medium 6.2% (n=2,729), about 1 in 16", (round(float(g20["Medium"]["pct_10plus"]), 1), int(g20["Medium"]["n"]), round(100 / float(g20["Medium"]["pct_10plus"]))), "groups.csv")
claim("D20-blogs", "D20", "other blog sites 12.3% (n=16,401), about 1 in 8", (float(oth.group(2)), int(oth.group(1)), round(100 / float(oth.group(2)))), "summary.txt")

# ---- D06: Dev.to tags and bulk posters
tg = {r["tag"]: r for r in C("D06-devto-reactions", "by_tag_clean.csv")}
claim("D06-agents", "D06", "#agents 23.8% (n=315)", (float(tg["agents"]["any_pct"]), int(tg["agents"]["n"])), "by_tag_clean.csv")
claim("D06-seo", "D06", "#seo 6.5% (n=217)", (float(tg["seo"]["any_pct"]), int(tg["seo"]["n"])), "by_tag_clean.csv")

# ---- D12: Hugging Face daily papers
h = J("D12-hf-daily-papers", "summary.json")
claim("D12-n", "D12", "2,743 papers", h["n_papers"], "summary.json")
claim("D12-code", "D12", "code link median 11 vs 10", (h["code_link"]["median"], int(h["no_code_link"]["median"])), "summary.json")
claim("D12-team", "D12", "15+ authors 31 vs 1-3 authors 5", (h["authors"]["15+"]["median"], h["authors"]["1-3"]["median"]), "summary.json")

# ---- D22: Devpost winners
d = J("D22-devpost-winners", "summary.json")
claim("D22-n", "D22", "182 winners, 182 others, 26 events", (d["n_winners"], d["n_non_winners"], d["n_hackathons"]), "summary.json")
claim("D22-video", "D22", "video 85% vs 73% (72.5 rounds up, as in the D22 post)", (int(d["shares"]["any_video"]["winners"] + 0.5), int(d["shares"]["any_video"]["others"] + 0.5)), "summary.json")
claim("D22-shots", "D22", "5+ screenshots 56% vs 35%", (round(d["shares"]["five_plus_images"]["winners"]), round(d["shares"]["five_plus_images"]["others"])), "summary.json")

# ---- D19: post length
l = J("D19-post-length", "summary.json")["bands"]
claim("D19-words", "D19", "top posts 1,110 words, new posts 713, 3-9 reactions 933.5",
      (int(l["100+"]["median_words"]), int(l["new"]["median_words"]), l["3-9"]["median_words"]), "summary.json")
claim("D19-par", "D19", "paragraphs 24 to 26.5 words with reactions, 34.5 for new posts",
      (min(l[k]["median_par_words"] for k in ("3-9", "10-24", "25-99", "100+")), max(l[k]["median_par_words"] for k in ("3-9", "10-24", "25-99", "100+")), l["new"]["median_par_words"]), "summary.json")

# ---- D16: the feed card
c16 = J("D16-thumb-test", "summary.json")
claim("D16-cut", "D16", "1,800 x 945 cover loses 21% of its width", [round(x["width_cut_pct"]) for x in c16["geometry"] if x["size"] == "1800x945"][0], "summary.json geometry")
claim("D16-60px", "D16", "60 px text arrives 5.2 px tall", [x["px_at_card"] for x in c16["fonts_on_1800x945"] if x["band_px_on_canvas"] == 60][0], "summary.json fonts")

# ---- D10, D23, D18: luck, sample size, streak
a10 = J("D10-noise-test", "aa_results.json")
claim("D10-fake", "D10", "68% of tries: two identical groups of 8 looked 50% apart (averages)", round(100 * a10["results"]["8"]["mean"]["eye"]), "aa_results.json")
claim("D10-pool", "D10", "8,507 Show HN posts", a10["pool_posts"], "aa_results.json")
sim = J("D23-comment-log", "simulation.json")
gap = {c["per_style_comments"]: c for c in sim["cells"] if c["truth"] == "gap"}
pct = lambda x: int(100 * x + 0.5)                                   # the post rounds .5 up
claim("D23-20", "D23", "20 per style: 42%", pct(gap[20]["share_calling_a_clear_gap"]), "simulation.json")
claim("D23-80", "D23", "80 per style: 86%", pct(gap[80]["share_calling_a_clear_gap"]), "simulation.json")
claim("D23-imp", "D23", "80 per style is about 33,000 impressions each", round(gap[80]["impressions_per_style_expected"], -3), "simulation.json")
s18 = J("D18-streak-log", "demo_summary.json")
claim("D18", "D18", "31 posts, 26 days with a post, longest streak 9", (s18["posts"], s18["days_with_post"], s18["longest_streak_ist"]), "demo_summary.json")

# ---- expected values, written down before the run
EXPECT = {"D09-n": 16749, "D09-zero": 85, "D09-ge1": 15.3, "D09-ge2": 4.6, "D09-ge20": 31, "D09-1in": 540,
          "D09-norust": (11, 14361, 1306), "D11-n": 44607, "D11-good6": (9.6, 5303), "D11-bad6": (6.4, 5252),
          "D05-n": 6842, "D05-ge10": 6.8, "script-bars": ((2563, 770, 384, 89, 31), (3931, 994, 467, 186)), "D05-le4": 85, "D05-number": ("9.5", "6.2"), "D05-ai": ("4.4", "273", "6.1", "1815", "-1.7", "-4.3", "+1.1"),
          "D20-medium": (6.2, 2729, 16), "D20-blogs": (12.3, 16401, 8), "D06-agents": (23.8, 315), "D06-seo": (6.5, 217),
          "D12-n": 2743, "D12-code": (11, 10), "D12-team": (31, 5), "D22-n": (182, 182, 26), "D22-video": (85, 73), "D22-shots": (56, 35),
          "D19-words": (1110, 713, 933.5), "D19-par": (24.0, 26.5, 34.5), "D16-cut": 21, "D16-60px": 5.2,
          "D10-fake": 68, "D10-pool": 8507, "D23-20": 42, "D23-80": 86, "D23-imp": 33000, "D18": (31, 26, 9)}
bad = 0
lines = []
for i, post, says, val, how in rows:
    ok = (tuple(val) if isinstance(val, (list, tuple)) else val) == (tuple(EXPECT[i]) if isinstance(EXPECT[i], (list, tuple)) else EXPECT[i])
    bad += not ok
    lines.append(f"{'OK ' if ok else 'BAD'} {i:12} {post}  {says}  ->  {val}   [{how}]")
assert len(rows) == len(EXPECT), (len(rows), len(EXPECT))

# ---- do the numbers sit in the post text? (only if the articles folder is there)
post_md = os.path.join(ARTICLES, "D31-month-wrapup.md")
if os.path.exists(post_md):
    txt = open(post_md).read()
    must = ["16,749", "85", "15.3%", "4.6%", "1 in 540", "1,306", "44,607", "9.6%", "6.4%", "6.2%", "12.3%", "23.8%", "6.5%",
            "2,743", "31", "182", "56%", "35%", "1,110", "713", "933.5", "21%", "68 of 100", "42%", "86%", "9.5", "6.8%"]
    miss = [x for x in must if x not in txt]
    lines.append(f"post text: {len(must) - len(miss)} of {len(must)} checked numbers found" + (f"; missing: {miss}" if miss else ""))
    bad += bool(miss)
out = "\n".join(lines) + f"\n{len(rows)} claims, {bad} problems\n"
print(out)
open(os.path.join(HERE, "results", "check_output.txt"), "w").write(out)
json.dump({"claims": len(rows), "problems": bad, "sources": sorted({r[1] for r in rows})}, open(os.path.join(HERE, "results", "summary.json"), "w"), indent=1)
sys.exit(1 if bad else 0)
