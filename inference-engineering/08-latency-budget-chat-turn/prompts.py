"""Prompts shared by the API and local runs.

The long prompt is synthetic filler (a fake support log) so it is the same every
time except for a nonce at the very start. The nonce stops a provider's prefix
cache from serving a repeated prompt, so every run pays for full prefill.
"""
import random
import uuid

SHORT_QUESTION = "In about 150 words, explain why a chat app shows a typing indicator."

_WORDS = (
    "order refund late courier app crash login password reset invoice card charged twice "
    "subscription cancel upgrade plan battery screen notification delay sync offline photo "
    "upload failed timeout retry support ticket escalated resolved customer agent wait"
).split()


def _log(n_lines: int, seed: int = 7) -> str:
    rng = random.Random(seed)
    lines = []
    for i in range(n_lines):
        words = " ".join(rng.choice(_WORDS) for _ in range(rng.randint(8, 16)))
        lines.append(f"[{i:05d}] user {rng.randint(1000, 9999)}: {words}")
    return "\n".join(lines)


def short_prompt() -> str:
    return f"(request {uuid.uuid4().hex[:8]}) {SHORT_QUESTION}"


def long_prompt(n_lines: int = 420) -> str:
    """About 10k tokens with the Gemini tokenizer at the default n_lines."""
    return (
        f"(request {uuid.uuid4().hex[:8]})\n"
        "Here is a support log.\n\n"
        f"{_log(n_lines)}\n\n"
        f"Ignore the log above. {SHORT_QUESTION}"
    )
