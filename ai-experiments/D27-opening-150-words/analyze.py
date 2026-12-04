"""Step 3. Read raw/bodies.json, measure the first 150 words of each post, save aggregates only.
Usage: python3 -I analyze.py RAW_DIR RESULTS_DIR     No title, username, URL or text is read out or written."""
import json, os, random, re, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure
GROUPS = ["typical", "25-99", "100+"]
def share(rows, f): return 100 * sum(1 for r in rows if r[f]) / len(rows)
def boot_diff(a, b, f, n=2000, seed=27):
    rng = random.Random(seed); ds = []
    for _ in range(n):
        ra = [rng.choice(a) for _ in a]; rb = [rng.choice(b) for _ in b]
        ds.append(share(ra, f) - share(rb, f))
    ds.sort(); return [round(ds[int(0.025 * n)], 1), round(ds[int(0.975 * n)], 1)]
def main(raw, out):
    bodies = json.load(open(os.path.join(raw, "bodies.json"))); pools = json.load(open(os.path.join(raw, "pools.json")))
    rows = []
    for v in bodies.values():
        f = measure.features(v["body_markdown"]); f["challenge"] = bool(re.search(r"submission for", v["body_markdown"][:600], re.I)); f["band"] = v["band"]; f["reactions"] = v["reactions"]
        f["first_sentence_words"] = len(measure.words(measure.first_sentence(measure.opening(v["body_markdown"])[0])))
        rows.append(f)
    S = {"n_fetched": len(rows), "pools": pools, "min_opening_words": measure.N}
    full = [r for r in rows if r["n_words"] >= measure.N]
    S["n_dropped_short"] = {g: sum(1 for r in rows if r["band"] == g and r["n_words"] < measure.N) for g in GROUPS}
    S["n_kept"] = {g: sum(1 for r in full if r["band"] == g) for g in GROUPS}
    pop = [r for r in full if r["band"] != "typical"]; typ = [r for r in full if r["band"] == "typical"]
    S["n_popular"] = len(pop); S["n_typical"] = len(typ)
    S["median_reactions"] = {g: statistics.median([r["reactions"] for r in rows if r["band"] == g]) for g in GROUPS}
    S["features"] = {}
    for name, label in measure.FEATURES:
        S["features"][name] = {"label": label,
            "share": {g: round(share([r for r in full if r["band"] == g], name), 1) for g in GROUPS},
            "share_popular": round(share(pop, name), 1), "share_typical": round(share(typ, name), 1),
            "diff_popular_minus_typical": round(share(pop, name) - share(typ, name), 1),
            "ci95": boot_diff(pop, typ, name)}
    nc = [r for r in pop if not r["challenge"]]
    S["challenge_posts"] = {g: sum(1 for r in full if r["band"] == g and r["challenge"]) for g in GROUPS}
    for name, _ in measure.FEATURES:
        S["features"][name]["diff_without_challenge_posts"] = round(share(nc, name) - share(typ, name), 1)
        S["features"][name]["ci95_without_challenge_posts"] = boot_diff(nc, typ, name)
    S["n_popular_without_challenge"] = len(nc)
    S["first_sentence_words_median"] = {g: statistics.median([r["first_sentence_words"] for r in full if r["band"] == g]) for g in GROUPS}
    S["first_sentence_words_median"]["popular"] = statistics.median([r["first_sentence_words"] for r in pop])
    for r in full:
        r["no_heading"] = not r["heading_in_opening"]; r["heading_later"] = r["heading_in_opening"] and not r["heading_first_block"]
    S["heading_position"] = {}
    for name in ("heading_first_block", "heading_later", "no_heading"):
        S["heading_position"][name] = {"share": {g: round(share([r for r in full if r["band"] == g], name), 1) for g in GROUPS},
            "share_popular": round(share(pop, name), 1), "share_typical": round(share(typ, name), 1),
            "diff_popular_minus_typical": round(share(pop, name) - share(typ, name), 1), "ci95": boot_diff(pop, typ, name)}
    S["share_short_body"] = {g: round(100 * S["n_dropped_short"][g] / sum(1 for r in rows if r["band"] == g), 1) for g in GROUPS}
    os.makedirs(out, exist_ok=True); json.dump(S, open(os.path.join(out, "summary.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in S.items() if k != "features"}, indent=1))
    for n, v in S["features"].items():
        print(f"{n:26} typical {v['share_typical']:5.1f}  popular {v['share_popular']:5.1f}  diff {v['diff_popular_minus_typical']:+6.1f}  95% {v['ci95']}   by group {v['share']}  | no challenge posts: {v['diff_without_challenge_posts']:+.1f} {v['ci95_without_challenge_posts']}")
if __name__ == "__main__": main(sys.argv[1], sys.argv[2])
