"""Deterministic synthetic system prompts for the caching tests.

The prompt is a fake customer-support policy split into sections, so we can
reorder sections or prepend a timestamp without changing the content.
"""
import random

TOPICS = ["refunds", "shipping", "accounts", "billing", "privacy", "returns",
          "warranty", "subscriptions", "gift cards", "promotions", "escalation",
          "tone of voice"]
VERBS = ["confirm", "check", "explain", "log", "offer", "avoid", "repeat",
         "summarise", "verify", "escalate"]
OBJECTS = ["the order number", "the delivery date", "the refund window",
           "the plan tier", "the last four digits of the card",
           "the shipping address", "the warranty period", "the ticket ID",
           "the promo code", "the account email"]


def section(topic, n_rules, seed):
    rng = random.Random(seed)
    lines = [f"## Policy: {topic}"]
    for k in range(1, n_rules + 1):
        days = rng.randint(2, 90)
        lines.append(
            f"Rule {topic[:3].upper()}-{k}: when a customer asks about {topic}, "
            f"{rng.choice(VERBS)} {rng.choice(OBJECTS)} and {rng.choice(VERBS)} "
            f"{rng.choice(OBJECTS)}; cases older than {days} days go to tier "
            f"{rng.randint(1, 3)} support."
        )
    return "\n".join(lines)


def sections(n_rules_per_section):
    return [section(t, n_rules_per_section, seed=i) for i, t in enumerate(TOPICS)]


def build(header, secs, order=None):
    order = order if order is not None else range(len(secs))
    return header + "\n\n" + "\n\n".join(secs[i] for i in order)


QUESTIONS = [
    "Where is my order?", "Can I get a refund on a gift card?",
    "How do I change my email?", "Why was I charged twice?",
    "Do you ship to Canada?", "My promo code does not work.",
    "Is my laptop still under warranty?", "Cancel my subscription please.",
    "Can I return an opened item?", "Delete my data.",
]
