"""Join quality and latency per call, then price only the answers that pass both.

    python analyze.py results/gemini_runs_2026-12-01.jsonl

A call is "qualified" when its rule-based check passed AND its first answer token arrived
within the budget. Cost per qualified answer = total spend on all calls / qualified calls,
so failed and slow answers still count in the bill.

It also re-prices the shortlist's assumed chat turn (2,000 input, 300 answer tokens, as in
shortlist.py) at Google list prices, with and without each model's measured mean thinking tokens
added to the output, to separate the effect of thinking from the effect of my short test prompts.
"""
import json
import pathlib
import sys

from eval_gemini import PRICES
from shortlist import TURN_INPUT_TOKENS, TURN_OUTPUT_TOKENS

BUDGETS_S = [1.0, 2.0, 5.0]   # time-to-first-answer-token budgets to report


def main(path):
    path = pathlib.Path(path)
    rows = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
    rows = [r for r in rows if "error" not in r]
    out = {"source": path.name, "budgets_s": BUDGETS_S, "models": {}}
    for model in sorted({r["model"] for r in rows}):
        rs = [r for r in rows if r["model"] == model]
        spend = sum(r["cost_usd"] for r in rs)
        correct = sum(r["pass"] for r in rs)
        m = {
            "n_calls": len(rs),
            "correct": correct,
            "spend_usd": round(spend, 5),
            "usd_per_1k_correct": round(1000 * spend / correct, 4) if correct else None,
            "failed_ids": sorted({r["id"] for r in rs if not r["pass"]}),
            "usd_per_1k_turns": round(1000 * spend / len(rs), 4),
            "thinking_share_of_billed_output": round(
                sum(r["think_tok"] for r in rs) / max(1, sum(r["think_tok"] + r["out_tok"] for r in rs)), 3),
        }
        for b in BUDGETS_S:
            q = sum(1 for r in rs if r["pass"] and r["ttfat_s"] is not None and r["ttfat_s"] <= b)
            m[f"qualified_within_{b}s"] = q
            m[f"qualified_rate_within_{b}s"] = round(q / len(rs), 3)
            m[f"usd_per_1k_qualified_within_{b}s"] = round(1000 * spend / q, 4) if q else None
        p_in, p_out = PRICES[model]
        mean_think = sum(r["think_tok"] for r in rs) / len(rs)
        m["assumed_turn_usd_per_1k_no_thinking"] = round(
            (TURN_INPUT_TOKENS * p_in + TURN_OUTPUT_TOKENS * p_out) / 1000, 4)
        m["assumed_turn_usd_per_1k_plus_measured_thinking"] = round(
            (TURN_INPUT_TOKENS * p_in + (TURN_OUTPUT_TOKENS + mean_think) * p_out) / 1000, 4)
        out["models"][model] = m
    ms = out["models"]
    lite, hyd = ms.get("gemini-3.5-flash-lite"), ms.get("gemini-4-hydrogen")
    if lite and hyd:
        out["hydrogen_vs_flash_lite_cost_ratio"] = {
            "assumed_turn_no_thinking": round(hyd["assumed_turn_usd_per_1k_no_thinking"] / lite["assumed_turn_usd_per_1k_no_thinking"], 2),
            "assumed_turn_plus_measured_thinking": round(hyd["assumed_turn_usd_per_1k_plus_measured_thinking"] / lite["assumed_turn_usd_per_1k_plus_measured_thinking"], 2),
            "measured_short_test_prompts": round(hyd["usd_per_1k_turns"] / lite["usd_per_1k_turns"], 1),
        }
    dest = path.with_name(path.stem.replace("gemini_runs", "gemini_qualified") + ".json")
    dest.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
