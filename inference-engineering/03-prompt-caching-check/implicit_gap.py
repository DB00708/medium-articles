"""Does an implicit cache entry survive a slow user?

For each gap G and repetition: use a fresh prefix and warm it up, wait G
seconds, then send probes with the same prefix and record whether they hit.
Warm-up modes:
  first-hit  send requests every 3 s until one reports cached tokens (max 12)
  fixed      send exactly --warm requests every 3 s
Repetitions run in parallel threads, so the test takes about as long as the
longest gap.

Usage (the two runs in results/):
  python implicit_gap.py --model gemini-2.5-flash --gaps 30,300,900 --reps 5
  python implicit_gap.py --model gemini-2.5-flash-lite --gaps 30,120,600 --reps 5 --warm-mode fixed --warm 20 --probes 3
Writes results/implicit_gap_<model>.jsonl
"""
import argparse
import json
import os
import threading
import time
from datetime import datetime, timezone

import implicit_cache as ic
import prompts

lock = threading.Lock()


def one(model, gap, rep, run_id, out, mode, warm, probes):
    system = prompts.build(f"You are the support assistant for shop gap{gap}-r{rep}-{run_id}.",
                           prompts.sections(12))
    warm_hits, warm_hit_at = 0, None
    tries = 12 if mode == "first-hit" else warm
    for k in range(1, tries + 1):
        r, _ = ic.ask(model, system, prompts.QUESTIONS[k % 10])
        if (r.usage_metadata.cached_content_token_count or 0) > 0:
            warm_hits += 1
            warm_hit_at = warm_hit_at or k
            if mode == "first-hit":
                break
        time.sleep(3)
    rec = {"model": model, "gap_s": gap, "rep": rep, "warm_mode": mode,
           "warm_requests": k, "warm_hits": warm_hits, "warm_hit_at": warm_hit_at}
    if warm_hit_at is not None:
        time.sleep(gap)
        rec["probes"] = []
        for j in range(probes):
            r, _ = ic.ask(model, system, prompts.QUESTIONS[j % 10])
            u = r.usage_metadata
            rec["probes"].append({"prompt_tokens": u.prompt_token_count,
                                  "cached_tokens": u.cached_content_token_count or 0})
            time.sleep(3)
        # kept for the first run's format
        rec["probe_prompt_tokens"] = rec["probes"][0]["prompt_tokens"]
        rec["probe_cached_tokens"] = rec["probes"][0]["cached_tokens"]
    rec["done_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with lock:
        out.write(json.dumps(rec) + "\n")
        out.flush()
    print(rec)


def safe_one(model, gap, rep, run_id, out, *rest):
    """Record a network error as a row instead of losing the repetition."""
    try:
        one(model, gap, rep, run_id, out, *rest)
    except Exception as e:
        with lock:
            out.write(json.dumps({"model": model, "gap_s": gap, "rep": rep,
                                  "error": str(e)[:200]}) + "\n")
            out.flush()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="gemini-2.5-flash")
    ap.add_argument("--gaps", default="30,300,900")
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--thinking-budget", type=int, default=0)
    ap.add_argument("--warm-mode", choices=["first-hit", "fixed"], default="first-hit")
    ap.add_argument("--warm", type=int, default=20)
    ap.add_argument("--probes", type=int, default=1)
    a = ap.parse_args()
    ic.THINKING_BUDGET = a.thinking_budget
    run_id = datetime.now(timezone.utc).strftime("%H%M%S")
    with open(f"results/implicit_gap_{a.model}.jsonl", "a") as out:
        ts = [threading.Thread(target=safe_one, args=(a.model, int(g), rep, run_id, out,
                                                a.warm_mode, a.warm, a.probes))
              for g in a.gaps.split(",") for rep in range(1, a.reps + 1)]
        for t in ts:
            t.start()
            time.sleep(1)
        for t in ts:
            t.join()
