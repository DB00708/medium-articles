"""Aggregate the Kaggle dataset lists. Reads data/votes.jsonl and data/published.jsonl, writes results/summary.json
(aggregates only: no titles, ids, owners or URLs)."""
import json, random, statistics as st, pathlib, collections
HERE = pathlib.Path(__file__).parent
def load(name):
    seen, out = set(), []
    for line in open(HERE / "data" / f"{name}.jsonl"):
        r = json.loads(line)
        if r["id"] in seen: continue          # the list repeats a few rows while it is being paged
        seen.add(r["id"]); out.append(r)
    return out
V, P = load("votes"), load("published")
TOP, LOW = V[:1000], V[-1000:]                # most-voted 1,000 vs the last 1,000 of the 10,000 the list can reach
share = lambda g, f: round(100 * sum(1 for r in g if f(r)) / len(g), 1)
med = lambda g, k: st.median(r[k] or 0 for r in g)
FEATS = {
    "subtitle":         lambda r: bool(r["subtitle"]),
    "tags":             lambda r: bool(r["tags"]),
    "cc0_license":      lambda r: r["licenseName"] == "CC0: Public Domain",
    "usability_9_plus": lambda r: (r["usabilityRating"] or 0) >= 0.9,
    "under_1mb":        lambda r: (r["totalBytes"] or 0) < 1e6,
    "notebooks_20_plus": lambda r: r["kernelCount"] >= 20,
}
S = {"fetched": "2026-12-03", "n_listed_unique": len(V), "n_newest_unique": len(P),
     "votes_rank_1000": TOP[-1]["voteCount"], "votes_last_rank": LOW[-1]["voteCount"], "votes_first_of_low": LOW[0]["voteCount"],
     "top_median_votes": st.median(r["voteCount"] for r in TOP), "low_median_votes": st.median(r["voteCount"] for r in LOW),
     "top_share_of_listed_votes": round(100 * sum(r["voteCount"] for r in TOP) / sum(r["voteCount"] for r in V), 1)}
S["median"] = {k: {"top": med(TOP, kk), "low": med(LOW, kk)} for k, kk in
               [("notebooks", "kernelCount"), ("downloads", "downloadCount"), ("bytes", "totalBytes")]}
S["share"] = {n: {"top": share(TOP, f), "low": share(LOW, f)} for n, f in FEATS.items()}
# same-age check: dataset id grows with time, so compare inside id bands
bands = [("id_under_1m", 0, 1e6), ("id_1m_to_3m", 1e6, 3e6), ("id_3m_plus", 3e6, 1e12)]
S["bands"] = {}
for name, lo, hi in bands:
    a = [r for r in TOP if lo <= r["id"] < hi]; b = [r for r in LOW if lo <= r["id"] < hi]
    S["bands"][name] = {"n_top": len(a), "n_low": len(b), "notebooks_top": med(a, "kernelCount"), "notebooks_low": med(b, "kernelCount"),
                        "share_20_plus_top": share(a, FEATS["notebooks_20_plus"]), "share_20_plus_low": share(b, FEATS["notebooks_20_plus"])}
year = lambda r: int(r["lastUpdated"][:4])
S["last_updated_2021_or_earlier"] = {"top": share(TOP, lambda r: year(r) <= 2021), "low": share(LOW, lambda r: year(r) <= 2021)}
S["last_updated_by_year_top"] = dict(sorted(collections.Counter(str(year(r)) for r in TOP).items()))
S["last_updated_2026_top_n"] = sum(1 for r in TOP if year(r) == 2026)
# bootstrap 95% range for the gap in median notebooks (2,000 resamples, seed 7)
rnd = random.Random(7); kt = [r["kernelCount"] for r in TOP]; kl = [r["kernelCount"] for r in LOW]
gaps = sorted(st.median(rnd.choices(kt, k=len(kt))) - st.median(rnd.choices(kl, k=len(kl))) for _ in range(2000))
S["ci95_median_notebooks_gap"] = [gaps[50], gaps[1949]]
# the newest 10,000 datasets: how many get any vote, and does a notebook go with it?
nb1 = [r for r in P if r["kernelCount"] >= 1]; nb0 = [r for r in P if r["kernelCount"] == 0]
S["newest"] = {"last_updated_min": min(r["lastUpdated"] for r in P)[:10], "last_updated_max": max(r["lastUpdated"] for r in P)[:10],
               "median_votes": st.median(r["voteCount"] for r in P), "median_notebooks": st.median(r["kernelCount"] for r in P),
               "share_zero_votes": share(P, lambda r: r["voteCount"] == 0),
               "share_10_plus_votes": share(P, lambda r: r["voteCount"] >= 10), "n_43_plus_votes": sum(1 for r in P if r["voteCount"] >= 43),
               "share_20_plus_notebooks": share(P, FEATS["notebooks_20_plus"]), "share_with_notebook": share(P, lambda r: r["kernelCount"] >= 1), "n_with_notebook": len(nb1), "n_without_notebook": len(nb0),
               "share_1_plus_vote_with_notebook": share(nb1, lambda r: r["voteCount"] >= 1), "share_1_plus_vote_without": share(nb0, lambda r: r["voteCount"] >= 1),
               "share_3_plus_votes_with_notebook": share(nb1, lambda r: r["voteCount"] >= 3), "share_3_plus_votes_without": share(nb0, lambda r: r["voteCount"] >= 3),
               "share_subtitle": share(P, FEATS["subtitle"]), "share_tags": share(P, FEATS["tags"])}
json.dump(S, open(HERE / "results" / "summary.json", "w"), indent=1)
print(json.dumps(S, indent=1))
