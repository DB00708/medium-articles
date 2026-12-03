"""Turn the measured medians in results/summary.json into the modeled
numbers used in the article: a 20-turn chat, a "thanks!" at the end of it,
and a thinking-model version of the same question.

These are models built from measured sizes, priced with list prices. They
assume Gemini's token counts; Claude and OpenAI tokenizers count differently.
Run after measure.py:  python scenarios.py
"""
import json
from pathlib import Path

from calc import PRICES, chat_cost_usd, chat_input_tokens, cost_usd

OUT = Path(__file__).parent / "results"
TURNS = 20
THINKING = 2_000  # hypothetical hidden reasoning tokens


def main():
    s = json.loads((OUT / "summary.json").read_text())
    q_in = int(s["single_questions"]["input_tokens"]["median"])
    a_out = int(s["single_questions"]["answer_tokens"]["median"])
    thanks_out = int(s["chat_thanks_billed_output_tokens"]["median"])

    rows = {}
    for m in PRICES:
        first = cost_usd(m, q_in, a_out)
        # "thanks!" after TURNS full turns: reread all of them, write a short reply.
        thanks_in = chat_input_tokens(TURNS + 1, q_in, a_out) - q_in
        thanks = cost_usd(m, thanks_in, thanks_out)
        rows[m] = {
            "one_question_cents": round(first * 100, 4),
            "with_2000_thinking_cents": round(cost_usd(m, q_in, a_out + THINKING) * 100, 4),
            f"turn_{TURNS}_input_tokens": chat_input_tokens(TURNS, q_in, a_out),
            f"turn_{TURNS}_cents": round(cost_usd(m, chat_input_tokens(TURNS, q_in, a_out), a_out) * 100, 4),
            f"whole_{TURNS}_turn_chat_cents": round(chat_cost_usd(m, TURNS, q_in, a_out) * 100, 3),
            f"{TURNS}_fresh_questions_cents": round(TURNS * first * 100, 3),
            "thanks_input_tokens": thanks_in,
            "thanks_cents": round(thanks * 100, 4),
            "thanks_vs_first_question": round(thanks / first, 2),
        }
    result = {
        "assumed_sizes_from_measurement": {
            "question_tokens": q_in, "answer_tokens": a_out, "thanks_reply_tokens": thanks_out,
        },
        "turns": TURNS,
        "by_model": rows,
    }
    (OUT / "scenarios.json").write_text(json.dumps(result, indent=2))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
