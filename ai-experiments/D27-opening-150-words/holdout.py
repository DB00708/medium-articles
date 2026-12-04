"""Step 5. Same five checks on the non-overlapping holdout draw. Usage: python3 -I holdout.py RAW_DIR RESULTS_DIR"""
import json, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure
KEYS = ["question_in_opening", "heading_in_opening", "short_first_sentence", "you_in_opening", "starts_with_I"]
def share(rows, f): return 100 * sum(1 for r in rows if r[f]) / len(rows)
def main(raw, out):
    h = json.load(open(os.path.join(raw, "holdout.json"))); rows = []
    for v in h.values():
        f = measure.features(v["body_markdown"]); f["band"] = v["band"]; rows.append(f)
    rows = [r for r in rows if r["n_words"] >= measure.N]
    typ = [r for r in rows if r["band"] == "typical"]; pop = [r for r in rows if r["band"] == "25-99"]
    S = {"n_typical": len(typ), "n_25_99": len(pop), "features": {}}
    rng = random.Random(28)
    for k in KEYS:
        ds = sorted(share([rng.choice(pop) for _ in pop], k) - share([rng.choice(typ) for _ in typ], k) for _ in range(2000))
        S["features"][k] = {"typical": round(share(typ, k), 1), "25-99": round(share(pop, k), 1),
                            "diff": round(share(pop, k) - share(typ, k), 1), "ci95": [round(ds[50], 1), round(ds[1950], 1)]}
    json.dump(S, open(os.path.join(out, "holdout_summary.json"), "w"), indent=1)
    print("holdout: typical n =", len(typ), "  25-99 n =", len(pop))
    for k, v in S["features"].items(): print(f"{k:24} typical {v['typical']:5.1f}  25-99 {v['25-99']:5.1f}  diff {v['diff']:+6.1f}  95% {v['ci95']}")
if __name__ == "__main__": main(sys.argv[1], sys.argv[2])
