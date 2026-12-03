"""Send ordinary questions to a cheap Gemini model and record the real token
counts the API bills for. Then price them with calc.py.

Needs GEMINI_API_KEY in the environment. Writes to results/.
Run: python measure.py --repeats 3
"""
import argparse
import json
import os
import statistics
import time
from datetime import datetime, timezone
from pathlib import Path

from google import genai

from calc import PRICES, cost_usd

MODEL = "gemini-3.5-flash-lite"
QUESTIONS = [
    "How long should I boil an egg for a soft yolk?",
    "What's a polite way to decline a wedding invitation?",
    "Why is the sky blue? Explain it simply.",
    "Give me a quick 20-minute dinner idea with chicken and rice.",
    "How do I get a red wine stain out of a white shirt?",
]
THANKS = "thanks!"
OUT = Path(__file__).parent / "results"


def usage_row(resp, text_in):
    u = resp.usage_metadata
    text_out = resp.text or ""
    return {
        "question": text_in,
        "input_tokens": u.prompt_token_count,
        "answer_tokens": u.candidates_token_count or 0,
        "thinking_tokens": u.thoughts_token_count or 0,
        "answer_chars": len(text_out),
        "answer_words": len(text_out.split()),
        "answer_text": text_out,
    }


def pct(values, p):
    values = sorted(values)
    k = (len(values) - 1) * p
    lo, hi = int(k), min(int(k) + 1, len(values) - 1)
    return values[lo] + (values[hi] - values[lo]) * (k - lo)


def summarize(values):
    return {"n": len(values), "median": statistics.median(values), "p90": pct(values, 0.9)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeats", type=int, default=3)
    args = ap.parse_args()

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    OUT.mkdir(exist_ok=True)
    started = datetime.now(timezone.utc).isoformat()

    # 1) Single questions, each asked fresh.
    singles = []
    for r in range(args.repeats):
        for q in QUESTIONS:
            resp = client.models.generate_content(model=MODEL, contents=q)
            row = usage_row(resp, q)
            row["repeat"] = r
            singles.append(row)
            time.sleep(1)

    # 2) The same questions as one chat, then "thanks!" at the end.
    chats = []
    for r in range(args.repeats):
        chat = client.chats.create(model=MODEL)
        for turn, q in enumerate(QUESTIONS + [THANKS], start=1):
            resp = chat.send_message(q)
            row = usage_row(resp, q)
            row.update(repeat=r, turn=turn)
            chats.append(row)
            time.sleep(1)

    with open(OUT / "singles.jsonl", "w", encoding="utf-8") as f:
        for row in singles:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    with open(OUT / "chats.jsonl", "w", encoding="utf-8") as f:
        for row in chats:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    billed_out = [s["answer_tokens"] + s["thinking_tokens"] for s in singles]
    summary = {
        "model": MODEL,
        "run_started_utc": started,
        "sdk": f"google-genai {genai.__version__}",
        "single_questions": {
            "input_tokens": summarize([s["input_tokens"] for s in singles]),
            "answer_tokens": summarize([s["answer_tokens"] for s in singles]),
            "thinking_tokens": summarize([s["thinking_tokens"] for s in singles]),
            "answer_words": summarize([s["answer_words"] for s in singles]),
            "chars_per_token": summarize([s["answer_chars"] / s["answer_tokens"] for s in singles]),
            "words_per_token": summarize([s["answer_words"] / s["answer_tokens"] for s in singles]),
        },
        "chat_input_tokens_by_turn": {
            t: summarize([c["input_tokens"] for c in chats if c["turn"] == t])
            for t in range(1, len(QUESTIONS) + 2)
        },
        "chat_thanks_billed_output_tokens": summarize(
            [c["answer_tokens"] + c["thinking_tokens"] for c in chats if c["turn"] == len(QUESTIONS) + 1]
        ),
    }

    # Price the median single question on every model in calc.py.
    med_in = summary["single_questions"]["input_tokens"]["median"]
    med_out = statistics.median(billed_out)
    summary["median_question_cost_cents"] = {
        m: round(cost_usd(m, med_in, med_out) * 100, 4) for m in PRICES
    }
    # Price the turn-6 "thanks!" vs the turn-1 question on the same model.
    def turn_cost(t):
        rows = [c for c in chats if c["turn"] == t]
        return statistics.median(
            cost_usd(MODEL, c["input_tokens"], c["answer_tokens"] + c["thinking_tokens"]) for c in rows
        )
    summary["chat_cost_cents_on_" + MODEL] = {
        "turn_1_question": round(turn_cost(1) * 100, 5),
        "turn_6_thanks": round(turn_cost(len(QUESTIONS) + 1) * 100, 5),
    }

    actual_spend = sum(
        cost_usd(MODEL, r["input_tokens"], r["answer_tokens"] + r["thinking_tokens"]) for r in singles + chats
    )
    summary["experiment_spend_usd_at_list_price"] = round(actual_spend, 5)

    with open(OUT / "summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
