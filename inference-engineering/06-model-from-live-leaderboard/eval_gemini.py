"""Run 30 fixed chat-style prompts on 3 Gemini models and record cost, latency and a simple quality score.

    GEMINI_API_KEY=... python eval_gemini.py            # 3 repeats per prompt per model
    python eval_gemini.py --repeats 1                    # quicker

Each call is streamed. Time to first answer token = time until the first chunk that contains answer text
(thinking happens before that, so it is included, like Artificial Analysis's definition).
Cost = usage tokens from the API x Google's list price (thinking tokens are billed as output).
Quality = a rule-based check per prompt (see prompts.json and check() below). No LLM judge.
"""
import argparse
import datetime as dt
import json
import os
import pathlib
import re
import statistics
import string
import time

from google import genai
from google.genai import types

HERE = pathlib.Path(__file__).parent
OUT = HERE / "results"

# Google Gemini API list prices, USD per 1M tokens, standard tier, read on 2026-12-01 from
# https://ai.google.dev/gemini-api/docs/pricing  (output price includes thinking tokens)
PRICES = {
    "gemini-3.5-flash-lite": (0.30, 2.50),
    "gemini-3.8-flash": (0.75, 3.75),   # page says this becomes 1.50 / 7.50 on 2027-01-01
    "gemini-4-hydrogen": (1.50, 7.50),
}
SYSTEM = "You are a helpful assistant in a consumer chat app. Be friendly and brief."


def clean(text):
    return re.sub(r"[*_`]", "", text).strip()


def check(p, reply):
    r = clean(reply)
    c = p["check"]
    if c == "match":
        flags = 0 if p.get("case") else re.I
        return any(re.search(rf"(?<![\w]){a}(?![\w])", r, flags) for a in p["answers"])
    if c == "exact":
        norm = r.lower().strip(" .!\n")
        return norm in p["answers"]
    if c == "word_count":
        return len(re.findall(r"[A-Za-z']+", r)) == p["n"]
    if c == "json_keys":
        try:
            obj = json.loads(reply.strip())
        except ValueError:
            return False
        return isinstance(obj, dict) and all(k in obj for k in p["keys"])
    if c == "lowercase":
        return any(ch.isalpha() for ch in r) and r == r.lower()
    if c == "four_plain_lines":
        lines = [l.strip() for l in reply.strip().splitlines() if l.strip()]
        return len(lines) == 4 and not any(re.match(r"^(\d+[.)]|[-*•])", l) for l in lines)
    if c == "no_letter_e_under_20":
        return "e" not in r.lower() and len(r.split()) < 20
    if c == "no_punctuation":
        return not any(ch in string.punctuation + "’‘“”…" for ch in reply.strip())
    if c == "int_1_10":
        return bool(re.fullmatch(r"\d+", r)) and 1 <= int(r) <= 10
    if c == "two_sentences":
        return len([s for s in re.split(r"(?<=[.!?])\s+", r) if s.strip()]) == 2
    raise ValueError(c)


def call(client, model, prompt):
    t0 = time.perf_counter()
    first, text, last = None, "", None
    for ch in client.models.generate_content_stream(
        model=model, contents=prompt, config=types.GenerateContentConfig(system_instruction=SYSTEM)
    ):
        if ch.text and first is None:
            first = time.perf_counter() - t0
        text += ch.text or ""
        last = ch
    total = time.perf_counter() - t0
    u = last.usage_metadata
    return {
        "ttfat_s": first, "total_s": total, "reply": text,
        "in_tok": u.prompt_token_count or 0,
        "out_tok": u.candidates_token_count or 0,
        "think_tok": u.thoughts_token_count or 0,
        "model_version": getattr(last, "model_version", None),
    }


def pct(xs, q):
    xs = sorted(xs)
    k = (len(xs) - 1) * q
    lo, hi = int(k), min(int(k) + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeats", type=int, default=3)
    args = ap.parse_args()
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    prompts = json.loads((HERE / "prompts.json").read_text(encoding="utf-8"))
    today = dt.date.today().isoformat()
    OUT.mkdir(exist_ok=True)
    raw_path = OUT / f"gemini_runs_{today}.jsonl"

    runs = []
    with open(raw_path, "w", encoding="utf-8") as f:
        for rep in range(args.repeats):          # interleave models so time-of-day affects all equally
            for p in prompts:
                for model in PRICES:
                    for attempt in range(3):
                        try:
                            r = call(client, model, p["prompt"])
                            break
                        except Exception as e:  # rate limits / transient 5xx
                            r = {"error": str(e)[:200]}
                            time.sleep(5 * (attempt + 1))
                    row = {"model": model, "rep": rep, "id": p["id"], "cat": p["cat"], **r}
                    if "error" not in r:
                        p_in, p_out = PRICES[model]
                        row["cost_usd"] = (r["in_tok"] * p_in + (r["out_tok"] + r["think_tok"]) * p_out) / 1e6
                        row["pass"] = check(p, r["reply"])
                    f.write(json.dumps(row, ensure_ascii=False) + "\n")
                    runs.append(row)
                    print(model, rep, p["id"], row.get("pass"), round(row.get("total_s") or 0, 2), flush=True)

    summary = {"date": today, "repeats": args.repeats, "prompts": len(prompts), "system": SYSTEM, "models": {}}
    for model in PRICES:
        ok = [r for r in runs if r["model"] == model and "error" not in r]
        ttf = [r["ttfat_s"] for r in ok if r["ttfat_s"] is not None]
        tot = [r["total_s"] for r in ok]
        summary["models"][model] = {
            "n_calls": len(ok),
            "errors": sum(1 for r in runs if r["model"] == model and "error" in r),
            "pass_rate": round(sum(r["pass"] for r in ok) / len(ok), 3),
            "pass_by_cat": {c: f"{sum(r['pass'] for r in ok if r['cat'] == c)}/{sum(1 for r in ok if r['cat'] == c)}"
                            for c in ("math", "fact", "instruction")},
            "ttfat_median_s": round(statistics.median(ttf), 2), "ttfat_p90_s": round(pct(ttf, 0.9), 2),
            "total_median_s": round(statistics.median(tot), 2), "total_p90_s": round(pct(tot, 0.9), 2),
            "mean_in_tok": round(statistics.mean(r["in_tok"] for r in ok), 1),
            "mean_out_tok": round(statistics.mean(r["out_tok"] for r in ok), 1),
            "mean_think_tok": round(statistics.mean(r["think_tok"] for r in ok), 1),
            "cost_per_1k_turns_usd": round(1000 * statistics.mean(r["cost_usd"] for r in ok), 4),
            "total_cost_usd": round(sum(r["cost_usd"] for r in ok), 4),
            "price_in_out_per_m": PRICES[model],
            "model_versions": sorted({r["model_version"] or "" for r in ok}),
        }
    (OUT / f"gemini_summary_{today}.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
