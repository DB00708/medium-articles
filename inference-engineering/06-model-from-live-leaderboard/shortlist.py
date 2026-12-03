"""Shortlist chat models by price from OpenRouter's public models API.

No API key needed. Saves the raw snapshot and the shortlist under results/,
with today's date in the file names.

    python shortlist.py
"""
import csv
import datetime as dt
import json
import pathlib

import requests

URL = "https://openrouter.ai/api/v1/models"
OUT = pathlib.Path(__file__).parent / "results"

# One assumed chat turn: system prompt + a few turns of history in, a short reply out.
# Change these to your own app's numbers.
TURN_INPUT_TOKENS = 2_000
TURN_OUTPUT_TOKENS = 300

MIN_CONTEXT = 128_000          # enough for long chats
MAX_COST_PER_1K_TURNS = 5.00   # USD; my ceiling for a consumer chat app
WATCH = ["google/gemini-3.5-flash-lite", "google/gemini-3.8-flash", "google/gemini-4-hydrogen"]


def cost_per_1k_turns(m):
    p_in = float(m["pricing"]["prompt"])        # USD per token
    p_out = float(m["pricing"]["completion"])
    return 1000 * (TURN_INPUT_TOKENS * p_in + TURN_OUTPUT_TOKENS * p_out)


def is_chat_candidate(m):
    mid = m["id"]
    arch = m.get("architecture") or {}
    return (
        arch.get("modality") == "text->text" or "text" in (arch.get("output_modalities") or [])
    ) and not mid.endswith((":free", ":batch")) \
        and not mid.startswith(("openrouter/", "~")) \
        and (m.get("context_length") or 0) >= MIN_CONTEXT \
        and float(m["pricing"]["prompt"]) > 0 and float(m["pricing"]["completion"]) > 0


def main():
    today = dt.date.today().isoformat()
    OUT.mkdir(exist_ok=True)
    data = requests.get(URL, timeout=30).json()["data"]
    (OUT / f"openrouter_models_{today}.json").write_text(json.dumps(data, indent=1), encoding="utf-8")

    rows = []
    for m in data:
        if not is_chat_candidate(m):
            continue
        rows.append({
            "id": m["id"],
            "context": m["context_length"],
            "usd_per_m_in": round(float(m["pricing"]["prompt"]) * 1e6, 4),
            "usd_per_m_out": round(float(m["pricing"]["completion"]) * 1e6, 4),
            "usd_per_1k_turns": round(cost_per_1k_turns(m), 4),
        })
    rows.sort(key=lambda r: r["usd_per_1k_turns"])
    for i, r in enumerate(rows, 1):
        r["price_rank"] = i
    shortlist = [r for r in rows if r["usd_per_1k_turns"] <= MAX_COST_PER_1K_TURNS]

    with open(OUT / f"shortlist_{today}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    summary = {
        "date": today,
        "models_in_api": len(data),
        "chat_candidates": len(rows),
        "under_ceiling": len(shortlist),
        "assumed_turn": {"input_tokens": TURN_INPUT_TOKENS, "output_tokens": TURN_OUTPUT_TOKENS},
        "ceiling_usd_per_1k_turns": MAX_COST_PER_1K_TURNS,
        "watched": [r for r in rows if r["id"] in WATCH],
        "cheapest_10": rows[:10],
    }
    (OUT / f"shortlist_summary_{today}.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("date", "models_in_api", "chat_candidates", "under_ceiling")}))
    for r in summary["watched"]:
        print(r)


if __name__ == "__main__":
    main()
