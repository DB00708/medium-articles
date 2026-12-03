"""Tiny AI answer cost calculator.

Prices are API list prices in USD per 1 million tokens, read from each
vendor's public pricing page on 2026-12-01. Check the pages again before
you rely on them; prices change.

Usage:
    python calc.py 100 400            # one question: 100 tokens in, 400 out
    python calc.py 100 400 --turns 20 # same question size, as a 20-turn chat
"""
import argparse

PRICES = {
    # model: (input $/1M, output $/1M, source)
    "gemini-3.5-flash-lite": (0.30, 2.50, "https://ai.google.dev/gemini-api/docs/pricing"),
    "gemini-3.8-flash": (0.75, 3.75, "https://ai.google.dev/gemini-api/docs/pricing"),
    "claude-sonnet-5.5": (2.00, 10.00, "https://platform.claude.com/docs/en/about-claude/pricing"),
    "claude-fable-5.2": (8.00, 40.00, "https://platform.claude.com/docs/en/about-claude/pricing"),
}


def cost_usd(model, input_tokens, output_tokens):
    """Price one request. Output tokens include any hidden 'thinking' tokens."""
    price_in, price_out, _ = PRICES[model]
    return (input_tokens * price_in + output_tokens * price_out) / 1_000_000


def chat_input_tokens(turn, tokens_in, tokens_out):
    """Input tokens on a given turn (1-based) of a chat where every turn adds
    tokens_in from the user and tokens_out from the model. The model rereads
    all earlier turns, then reads the new message."""
    return (turn - 1) * (tokens_in + tokens_out) + tokens_in


def chat_cost_usd(model, turns, tokens_in, tokens_out):
    """Total cost of a whole chat, with no prompt caching."""
    return sum(
        cost_usd(model, chat_input_tokens(t, tokens_in, tokens_out), tokens_out)
        for t in range(1, turns + 1)
    )


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("input_tokens", type=int)
    p.add_argument("output_tokens", type=int)
    p.add_argument("--turns", type=int, default=1)
    a = p.parse_args()
    print(f"{'model':24} {'cents':>10}")
    for model in PRICES:
        c = chat_cost_usd(model, a.turns, a.input_tokens, a.output_tokens)
        print(f"{model:24} {c * 100:>10.4f}")


if __name__ == "__main__":
    main()
