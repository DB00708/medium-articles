"""Step 2. Read raw/bodies.json, write aggregates only (no title, username or URL is read, printed or saved).
Usage: python3 -I analyze.py RAW_DIR RESULTS_DIR"""
import json, os, random, statistics as st, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from measure import measure
def q(v, p):
    v = sorted(v); k = (len(v) - 1) * p; f = int(k); c = min(f + 1, len(v) - 1)
    return v[f] + (v[c] - v[f]) * (k - f)
def med_ci(v, B=2000, seed=19):
    r = random.Random(seed); ms = sorted(st.median(r.choices(v, k=len(v))) for _ in range(B))
    return ms[int(B * .025)], ms[int(B * .975)]
def ranks(v):
    o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]: j += 1
        for k in range(i, j + 1): r[o[k]] = (i + j) / 2 + 1
        i = j + 1
    return r
def spearman(a, b):
    ra, rb = ranks(a), ranks(b); ma, mb = st.mean(ra), st.mean(rb)
    return sum((x - ma) * (y - mb) for x, y in zip(ra, rb)) / (sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb)) ** .5
def main(raw, out):
    os.makedirs(out, exist_ok=True)
    B = json.load(open(os.path.join(raw, "bodies.json")))
    rows = []
    for i, d in B.items():
        m = measure(d["body_markdown"])
        if m["words"] < 20: continue                          # empty or image-only posts
        pm = st.median(m["paragraphs"]) if m["paragraphs"] else 0
        rows.append(dict(band=d["band"], reactions=d["reactions"], words=m["words"], par_med=pm, n_par=len(m["paragraphs"]),
                         heads=m["headings"], images=m["images"], code=m["has_code"], rt=d["reading_time_minutes"], pool=d["pool"]))
    order = ["new", "3-9", "10-24", "25-99", "100+"]
    S = {"n_total": len(rows), "bands": {}}
    for b in order:
        R = [r for r in rows if r["band"] == b]; w = [r["words"] for r in R]; p = [r["par_med"] for r in R]
        lo, hi = med_ci(w)
        S["bands"][b] = dict(n=len(R), pool=R[0]["pool"], median_words=st.median(w), ci95=[lo, hi], p25=q(w, .25), p75=q(w, .75),
                             median_par_words=st.median(p), par_p25=q(p, .25), par_p75=q(p, .75),
                             share_over_1000=round(100 * sum(x > 1000 for x in w) / len(w), 1), share_under_300=round(100 * sum(x < 300 for x in w) / len(w), 1),
                             share_code=round(100 * sum(r["code"] for r in R) / len(R), 1), median_images=st.median(r["images"] for r in R),
                             median_headings=st.median(r["heads"] for r in R), median_reactions=st.median(r["reactions"] for r in R))
    S["spearman_words_vs_reactions_top_feed_only"] = round(spearman([r["words"] for r in rows if r["band"] != "new"], [r["reactions"] for r in rows if r["band"] != "new"]), 3)
    S["spearman_par_vs_reactions_top_feed_only"] = round(spearman([r["par_med"] for r in rows if r["band"] != "new"], [r["reactions"] for r in rows if r["band"] != "new"]), 3)
    def diff_ci(key, a, b, B=2000, seed=19):
        r = random.Random(seed); A = [x[key] for x in rows if x["band"] == a]; Bv = [x[key] for x in rows if x["band"] == b]
        ds = sorted(st.median(r.choices(A, k=len(A))) - st.median(r.choices(Bv, k=len(Bv))) for _ in range(B))
        return [ds[int(B * .025)], ds[int(B * .975)]]
    S["ci95_diff_words_100plus_minus_new"] = diff_ci("words", "100+", "new")
    S["ci95_diff_words_100plus_minus_3to9"] = diff_ci("words", "100+", "3-9")
    S["ci95_diff_par_100plus_minus_new"] = diff_ci("par_med", "100+", "new")
    S["ci95_diff_par_3to9_minus_new"] = diff_ci("par_med", "3-9", "new")
    # within code/no-code, so a long code post does not drive the story
    for c in (True, False):
        for b in ("new", "100+"):
            R = [r["words"] for r in rows if r["band"] == b and r["code"] == c]
            S.setdefault("by_code", {})[f"{b}|code={c}"] = dict(n=len(R), median_words=st.median(R) if R else None)
    # reading time check: API minutes vs our word count
    S["median_words_per_api_minute"] = round(st.median(r["words"] / r["rt"] for r in rows if r["rt"]), 0)
    # reader rule: share of the 599 posts with reactions (3+) by length band, and of the 100+ group alone
    def shares(R):
        w = [r["words"] for r in R]; n = len(w)
        return dict(n=n, pct_under_650=round(100 * sum(x < 650 for x in w) / n, 1),
                    pct_650_to_1400=round(100 * sum(650 <= x <= 1400 for x in w) / n, 1), pct_over_1400=round(100 * sum(x > 1400 for x in w) / n, 1))
    S["reader_rule_shares_with_reactions"] = shares([r for r in rows if r["band"] != "new"])
    S["reader_rule_shares_100plus"] = shares([r for r in rows if r["band"] == "100+"])
    json.dump(S, open(os.path.join(out, "summary.json"), "w"), indent=1)
    print(json.dumps(S, indent=1))
if __name__ == "__main__": main(sys.argv[1], sys.argv[2])
