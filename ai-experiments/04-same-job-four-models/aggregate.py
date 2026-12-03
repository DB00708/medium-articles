"""Reads results/rows.jsonl + pricing.json, writes results/summary.json. python3 -I aggregate.py"""
import json, os, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in open(os.path.join(HERE, "results", "rows.jsonl"))]
rows = [r for r in rows if not r["error"]]
P = json.load(open(os.path.join(HERE, "pricing.json")))["models"]
HR = {(x["model"], x["job_id"]): x["hand_pass"] for x in json.load(open(os.path.join(HERE, "hand_review.json")))["reviews"]}
def hp(r): return HR.get((r["model"], r["job_id"]), r["passed"])
def cost(r, m, key=None):
    p = P[m] if key is None else P[m].get(key, P[m])
    return (r["prompt_tokens"] * p["input"] + (r["output_tokens"] + r["thought_tokens"]) * p["output"]) / 1e6
main = [r for r in rows if r["run"] == 0]
out = {"models": {}, "noise": {}, "by_kind": {}, "pricing_file": "pricing.json"}
for m in P:
    rs = [r for r in main if r["model"] == m]
    if not rs: continue
    n = len(rs); passed = sum(r["passed"] for r in rs)
    c = sum(cost(r, m) for r in rs)
    d = dict(jobs=n, passed=passed, pass_rate=round(passed / n, 3),
             median_output_tokens=st.median(r["output_tokens"] for r in rs),
             median_thought_tokens=st.median(r["thought_tokens"] for r in rs),
             median_billed_output_tokens=st.median(r["output_tokens"] + r["thought_tokens"] for r in rs),
             total_billed_output_tokens=sum(r["output_tokens"] + r["thought_tokens"] for r in rs),
             total_input_tokens=sum(r["prompt_tokens"] for r in rs),
             median_seconds=round(st.median(r["seconds"] for r in rs), 2),
             list_cost_total_usd=round(c, 6), list_cost_per_job_usd=round(c / n, 6),
             list_cost_per_1000_jobs_usd=round(c / n * 1000, 3),
             list_cost_per_passed_job_usd=round(c / passed, 6) if passed else None,
             list_cost_per_1000_jobs_usd_from_2027=round(sum(cost(r, m, "from_2027") for r in rs) / n * 1000, 3))
    d["hand_adjusted_passed"] = sum(hp(r) for r in rs)
    d["hand_adjusted_cost_per_passed_job_usd"] = round(c / d["hand_adjusted_passed"], 6)
    out["models"][m] = d
    kinds = {}
    for r in rs: kinds.setdefault(r["kind"], []).append(r["passed"])
    out["by_kind"][m] = {k: f"{sum(v)}/{len(v)}" for k, v in kinds.items()}
    out["by_kind"][m + "_failed_jobs"] = [r["job_id"] for r in rs if not r["passed"]]
    # noise: repeated jobs (3 runs)
    g = {}
    for r in rows:
        if r["model"] == m: g.setdefault(r["job_id"], []).append(r)
    rep = {j: v for j, v in g.items() if len(v) >= 3}
    out["noise"][m] = {j: dict(passed=[x["passed"] for x in v], billed_output_tokens=[x["output_tokens"] + x["thought_tokens"] for x in v],
                               seconds=[x["seconds"] for x in v]) for j, v in rep.items()}
json.dump(out, open(os.path.join(HERE, "results", "summary.json"), "w"), indent=1)
for m, d in out["models"].items(): print(m, d["passed"], "hand", d["hand_adjusted_passed"], "/", d["jobs"], d["median_billed_output_tokens"], d["median_seconds"], d["list_cost_per_1000_jobs_usd"], d["list_cost_per_passed_job_usd"])
for m, d in out["by_kind"].items(): print(m, d)
