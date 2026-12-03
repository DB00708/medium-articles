"""Reads results/rows.jsonl, writes results/summary.json and prints a table. python3 -I aggregate.py"""
import json, os, statistics as st
HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in open(os.path.join(HERE, "results", "rows.jsonl"))]
rows = [r for r in rows if not r["error"]]
main = [r for r in rows if r["run"] == 0]
HR = {(x["model"], x["variant"], x["prompt_id"]): x["hand_pass"] for x in json.load(open(os.path.join(HERE, "hand_review.json")))["reviews"]}
def hp(r): return HR.get((r["model"], r["variant"], r["prompt_id"]), r["passed"])
med = lambda xs: round(st.median(xs), 2) if xs else None
out = {"n_rows": len(rows), "per_model_variant": {}, "noise": {}, "paired_vs_A": {}}
models = sorted({r["model"] for r in rows})
for m in models:
    base = None
    for v in "ABCD":
        rs = [r for r in main if r["model"] == m and r["variant"] == v]
        ch = [r for r in rs if r["prompt_id"].startswith("c")]
        d = dict(n=len(rs),
                 median_output_tokens=med([r["output_tokens"] for r in rs]),
                 median_seconds=med([r["seconds"] for r in rs]),
                 median_words=med([r["words"] for r in rs]),
                 median_avg_sentence_len=med([r["avg_sentence_len"] for r in rs]),
                 median_flesch=med([r["flesch"] for r in rs if r["flesch"] is not None]),
                 passed=sum(1 for r in ch if r["passed"]), hand_adjusted_passed=sum(1 for r in ch if hp(r)), checked_n=len(ch),
                 open_median_output_tokens=med([r["output_tokens"] for r in rs if r["prompt_id"].startswith("o")]),
                 open_median_flesch=med([r["flesch"] for r in rs if r["prompt_id"].startswith("o") and r["flesch"] is not None]),
                 checked_median_output_tokens=med([r["output_tokens"] for r in ch]))
        if v == "A": base = d
        d["change_vs_A"] = {k: (round(d[k] - base[k], 2) if d[k] is not None and base[k] is not None else None)
                            for k in ("median_output_tokens", "median_seconds", "median_words", "median_flesch", "median_avg_sentence_len", "passed", "hand_adjusted_passed")}
        out["per_model_variant"][f"{m}|{v}"] = d
    # paired per-prompt comparison
    A = {r["prompt_id"]: r for r in main if r["model"] == m and r["variant"] == "A"}
    for v in "BCD":
        ratios, shorter = [], 0
        for r in main:
            if r["model"] == m and r["variant"] == v and r["prompt_id"] in A and A[r["prompt_id"]]["output_tokens"]:
                ratios.append(r["output_tokens"] / A[r["prompt_id"]]["output_tokens"])
                shorter += r["output_tokens"] < A[r["prompt_id"]]["output_tokens"]
        out["paired_vs_A"][f"{m}|{v}"] = dict(median_token_ratio_vs_A=round(st.median(ratios), 3), prompts_shorter_than_A=shorter, of=len(ratios))
    # run-to-run noise on variant A (3 runs each of 5 prompts)
    groups = {}
    for r in rows:
        if r["model"] == m and r["variant"] == "A": groups.setdefault(r["prompt_id"], []).append(r)
    noisy = {p: g for p, g in groups.items() if len(g) >= 3}
    per = {}
    for p, g in noisy.items():
        toks = [x["output_tokens"] for x in g]
        per[p] = dict(tokens=toks, range=max(toks) - min(toks), rel_range=round((max(toks) - min(toks)) / max(1, st.median(toks)), 3),
                      flesch=[x["flesch"] for x in g], passed=[x["passed"] for x in g])
    out["noise"][m] = dict(per_prompt=per,
                           median_relative_token_range=med([v["rel_range"] for v in per.values()]),
                           max_relative_token_range=max([v["rel_range"] for v in per.values()], default=None))
json.dump(out, open(os.path.join(HERE, "results", "summary.json"), "w"), indent=1)
for k, d in out["per_model_variant"].items():
    print(k, d["median_output_tokens"], d["median_seconds"], d["median_avg_sentence_len"], d["median_flesch"], f'{d["passed"]}/{d["checked_n"]}', f'hand {d["hand_adjusted_passed"]}', d["change_vs_A"]["median_output_tokens"])
for k, d in out["paired_vs_A"].items(): print(k, d)
for m, d in out["noise"].items(): print(m, d["median_relative_token_range"], d["max_relative_token_range"])
