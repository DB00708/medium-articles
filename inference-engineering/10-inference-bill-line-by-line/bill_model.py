"""Turn the measured token usage in results/calls.jsonl into a modeled monthly
bill for a hypothetical app (assumptions.json) at list prices (prices.json).

Prints the line-by-line bill, then the effect of each cut applied in order.
Writes results/bill.json and results/bill.md.
Usage: python bill_model.py
"""

import json
import statistics as st
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent
RES = HERE / "results"
A = json.loads((HERE / "assumptions.json").read_text())
PRICES = json.loads((HERE / "prices.json").read_text())
CHAT, LITE, EMBED = "gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-embedding-001"

calls = [json.loads(l) for l in (RES / "calls.jsonl").read_text().splitlines() if l.strip()]
ok = [c for c in calls if not c.get("failed")]
N_CONV = len({c["conv_id"] for c in ok})


def per_conv(condition, kind, model, field):
    """Mean tokens per conversation for one (condition, kind, model, field)."""
    return sum(c[field] for c in ok if c["condition"] == condition and c["kind"] == kind
               and c["model"] == model) / N_CONV


def mean_per_call(condition, kind, model, field):
    xs = [c[field] for c in ok if c["condition"] == condition and c["kind"] == kind
          and c["model"] == model]
    return sum(xs) / len(xs)


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(q * (len(xs) - 1))))]


def bill(prices, chat_cond="baseline", summary_model=CHAT, batch_background=False,
         caching=True):
    """Monthly USD by line item for one scenario."""
    p = prices
    convs = A["daily_active_users"] * A["conversations_per_user_per_day"] * A["days_per_month"]
    c = chat_cond
    prompt = per_conv(c, "chat", CHAT, "prompt_tokens")
    cached = per_conv(c, "chat", CHAT, "cached_tokens") if caching else 0.0
    uncached = prompt - cached
    out = per_conv(c, "chat", CHAT, "output_tokens")
    think = per_conv(c, "chat", CHAT, "thinking_tokens")
    turns = sum(1 for x in ok if x["condition"] == c and x["kind"] == "chat") / N_CONV
    pc = p[CHAT]
    lines = {
        "Chat input, uncached": convs * uncached * pc["input"] / 1e6,
        "Chat input, cache reads": convs * cached * pc["cached"] / 1e6,
        "Chat output, visible answer": convs * out * pc["output"] / 1e6,
        "Chat output, thinking tokens": convs * think * pc["output"] / 1e6,
    }
    chat_total = sum(lines.values())
    lines["Regenerations (user hits retry)"] = chat_total * A["regenerate_rate_per_chat_turn"]
    lines["Cache writes / storage"] = 0.0  # Gemini implicit caching: no write or storage fee

    # Background: memory summaries (measured per conversation, 0 for 1-turn chats).
    sp = p[summary_model]
    s_in = per_conv(c, "summary", summary_model, "prompt_tokens")
    s_out = (per_conv(c, "summary", summary_model, "output_tokens")
             + per_conv(c, "summary", summary_model, "thinking_tokens"))
    if batch_background:
        lines["Background summaries"] = convs * (s_in * sp["batch_input"] + s_out * sp["batch_output"]) / 1e6
    else:
        lines["Background summaries"] = convs * (s_in * sp["input"] + s_out * sp["output"]) / 1e6

    # Evals: LLM-as-judge calls (measured tokens per call on the lite model).
    n_eval = A["eval_releases_per_month"] * A["eval_conversations_per_release"]
    j_in = mean_per_call(c, "judge", LITE, "prompt_tokens")
    j_out = mean_per_call(c, "judge", LITE, "output_tokens") + mean_per_call(c, "judge", LITE, "thinking_tokens")
    jp = p[LITE]
    ki, ko = ("batch_input", "batch_output") if batch_background else ("input", "output")
    lines["Evals (LLM-as-judge)"] = n_eval * (j_in * jp[ki] + j_out * jp[ko]) / 1e6

    e_in = per_conv(c, "embed", EMBED, "prompt_tokens")
    ek = "batch_input" if batch_background else "input"
    lines["Embeddings"] = convs * e_in * p[EMBED][ek] / 1e6
    lines["Moderation"] = A["moderation_cost_usd"]

    total = sum(lines.values())
    return {"conversations": convs, "turns_per_conv": turns, "lines": lines,
            "total": total, "per_conversation": total / convs}


def stats():
    out = {}
    for cond in ("baseline", "lean"):
        ch = [c for c in ok if c["condition"] == cond and c["kind"] == "chat"]
        judge = [c for c in calls if c["condition"] == cond and c["kind"] == "judge"]
        convs = json.loads((RES / "conversations.json").read_text())
        scores = [int(x["judge_score"]) for x in convs
                  if x["condition"] == cond and x["judge_score"].isdigit()]
        out[cond] = {
            "chat_calls": len(ch),
            "cache_hit_share_of_prompt_tokens": sum(c["cached_tokens"] for c in ch) / sum(c["prompt_tokens"] for c in ch),
            "calls_with_any_cache_hit": sum(1 for c in ch if c["cached_tokens"] > 0) / len(ch),
            "output_tokens_median": st.median(c["output_tokens"] for c in ch),
            "output_tokens_p90": pct([c["output_tokens"] for c in ch], 0.9),
            "thinking_tokens_median": st.median(c["thinking_tokens"] for c in ch),
            "thinking_tokens_p90": pct([c["thinking_tokens"] for c in ch], 0.9),
            "thinking_share_of_output": sum(c["thinking_tokens"] for c in ch) / max(1, sum(c["thinking_tokens"] + c["output_tokens"] for c in ch)),
            "prompt_tokens_median": st.median(c["prompt_tokens"] for c in ch),
            "latency_s_median": st.median(c["latency_s"] for c in ch),
            "latency_s_p90": pct([c["latency_s"] for c in ch], 0.9),
            "judge_score_mean": st.mean(scores) if scores else None,
            "judge_score_n": len(scores),
            "calls_needing_retry": sum(1 for c in calls if c["condition"] == cond and c.get("attempts", 1) > 1),
            "failed_calls": sum(1 for c in calls if c["condition"] == cond and c.get("failed")),
            "total_api_calls": sum(1 for c in calls if c["condition"] == cond),
            "cached_share_when_hit_median": st.median(c["cached_tokens"] / c["prompt_tokens"] for c in ch if c["cached_tokens"]),
            "chat_calls_with_thinking": sum(1 for c in ch if c["thinking_tokens"] > 0),
            "turn1_cache_hit_rate": sum(1 for c in ch if c["turn"] == 1 and c["cached_tokens"]) / sum(1 for c in ch if c["turn"] == 1),
            "uncached_input_tokens_turn1": sum(c["prompt_tokens"] - c["cached_tokens"] for c in ch if c["turn"] == 1),
            "uncached_input_tokens_later_turns": sum(c["prompt_tokens"] - c["cached_tokens"] for c in ch if c["turn"] > 1),
            "later_turn_cached_tokens_min_max": [min(c["cached_tokens"] for c in ch if c["turn"] > 1), max(c["cached_tokens"] for c in ch if c["turn"] > 1)],
            "later_turn_cache_hit_rate": sum(1 for c in ch if c["turn"] > 1 and c["cached_tokens"]) / sum(1 for c in ch if c["turn"] > 1),
        }
        p = PRICES["dec2026"]
        for m in (CHAT, LITE):
            ss = [c for c in ok if c["condition"] == cond and c["kind"] == "summary" and c["model"] == m]
            out[cond][f"summary_{m}"] = {
                "n": len(ss),
                "output_tokens_median": st.median(c["output_tokens"] for c in ss),
                "thinking_tokens_median": st.median(c["thinking_tokens"] for c in ss),
                "usd_per_summary_mean": st.mean(((c["prompt_tokens"] - c["cached_tokens"]) * p[m]["input"] + c["cached_tokens"] * p[m]["cached"] + (c["output_tokens"] + c["thinking_tokens"]) * p[m]["output"]) / 1e6 for c in ss),
            }
        # Per-conversation cost of the chat turns only, Dec 2026 prices.
        pc = p[CHAT]
        per = defaultdict(float)
        for c in ch:
            per[c["conv_id"]] += ((c["prompt_tokens"] - c["cached_tokens"]) * pc["input"] + c["cached_tokens"] * pc["cached"] + (c["output_tokens"] + c["thinking_tokens"]) * pc["output"]) / 1e6
        v = list(per.values())
        out[cond]["chat_usd_per_conversation"] = {"n": len(v), "median": st.median(v), "p90": pct(v, 0.9), "mean": st.mean(v)}
    return out


def spend_of_run():
    """What this experiment itself cost at Dec 2026 list prices."""
    p = PRICES["dec2026"]
    usd = 0.0
    for c in ok:
        m = p[c["model"]]
        if c["kind"] == "embed":
            usd += c["prompt_tokens"] * m["input"] / 1e6
            continue
        usd += ((c["prompt_tokens"] - c["cached_tokens"]) * m["input"] + c["cached_tokens"] * m["cached"]
                + (c["output_tokens"] + c["thinking_tokens"]) * m["output"]) / 1e6
    return usd


def main():
    results = {"stats": stats(), "experiment_spend_usd": spend_of_run(), "scenarios": {}}
    md = []
    for period in ("dec2026", "jan2027"):
        p = PRICES[period]
        steps = [
            ("No caching (counterfactual)", dict(caching=False)),
            ("Baseline (implicit caching on)", dict()),
            ("+ thinking off, 80-word length rule", dict(chat_cond="lean")),
            ("+ summaries on Flash-Lite", dict(chat_cond="lean", summary_model=LITE)),
            ("+ background work on Batch", dict(chat_cond="lean", summary_model=LITE, batch_background=True)),
        ]
        sc = {name: bill(p, **kw) for name, kw in steps}
        results["scenarios"][period] = sc
        base = sc["Baseline (implicit caching on)"]
        md.append(f"## Line-by-line baseline bill, {period} prices\n")
        md.append(f"{base['conversations']:,.0f} conversations/month, {base['turns_per_conv']:.2f} user turns each.\n")
        md.append("| Line | USD/month | Share |\n|---|---:|---:|")
        for k, v in base["lines"].items():
            md.append(f"| {k} | {v:,.0f} | {100 * v / base['total']:.1f}% |")
        md.append(f"| **Total** | **{base['total']:,.0f}** | |")
        md.append(f"\nCost per conversation: ${base['per_conversation']:.5f}\n")
        md.append(f"## Cuts applied in order, {period} prices\n")
        md.append("| Scenario | USD/month | Per conversation | vs baseline |\n|---|---:|---:|---:|")
        for name, s in sc.items():
            md.append(f"| {name} | {s['total']:,.0f} | ${s['per_conversation']:.5f} | "
                      f"{100 * (s['total'] / base['total'] - 1):+.1f}% |")
        md.append("")
    md.append("## Measured per-call stats (chat model)\n")
    md.append("```\n" + json.dumps(results["stats"], indent=2) + "\n```")
    md.append(f"\nThis experiment's own API spend at list price: ${results['experiment_spend_usd']:.2f}")
    (RES / "bill.json").write_text(json.dumps(results, indent=2))
    (RES / "bill.md").write_text("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    main()
