"""D25 analyze: turn results/counts.json into results/summary.json (aggregates only).
Run: python3 -I analyze.py"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
C = json.load(open(os.path.join(HERE, "results", "counts.json")))
LAD = C["ladder"]
def summarise(rows):
    tot = sum(r["total"] for r in rows)
    al = {n: sum(r["at_least"][str(n)] for r in rows) for n in LAD}
    pct = {n: round(100 * al[n] / tot, 2) for n in LAD}
    def top_share_threshold(p):            # biggest ladder step reached by at least p% of repos
        ok = [n for n in LAD if 100 * al[n] / tot >= p]
        return max(ok) if ok else 0
    return {"repos": tot, "at_least": al, "pct_at_least": pct,
            "zero_stars_pct": round(100 - pct[1], 1),
            "top10pct_starts_at": top_share_threshold(10), "top1pct_starts_at": top_share_threshold(1),
            "top5pct_starts_at": top_share_threshold(5),
            "median_stars": 0 if pct[1] < 50 else None,
            "incomplete": any(r["incomplete"] for r in rows)}
out = {"fetched": C["fetched"], "ladder": LAD}
for t in sorted({r["topic"] for r in C["cohorts"]}):
    rows = [r for r in C["cohorts"] if r["topic"] == t]
    out[t] = {"all": summarise(rows), "weeks": {r["from"]: summarise([r]) for r in rows}}
json.dump(out, open(os.path.join(HERE, "results", "summary.json"), "w"), indent=1)
for t in ("llm", "ai"):
    s = out[t]["all"]; print(t, s["repos"], "zero", s["zero_stars_pct"], "pct", s["pct_at_least"], "top10", s["top10pct_starts_at"], "top1", s["top1pct_starts_at"], "incomplete", s["incomplete"])
    for w, x in out[t]["weeks"].items(): print("  ", w, x["repos"], x["zero_stars_pct"], x["pct_at_least"][10], x["pct_at_least"][100])
