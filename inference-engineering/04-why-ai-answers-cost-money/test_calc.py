"""Checks that calc.py reproduces the hand math in the article.
Run: python -m pytest test_calc.py
"""
from pytest import approx

from calc import chat_cost_usd, chat_input_tokens, cost_usd


def test_one_question_mid_tier():
    # 100 in at $2/1M + 400 out at $10/1M = $0.0042
    assert cost_usd("claude-sonnet-5.5", 100, 400) == approx(0.0042)


def test_cheap_and_top_models():
    assert cost_usd("gemini-3.5-flash-lite", 100, 400) == approx(0.00103)
    assert cost_usd("claude-fable-5.2", 100, 400) == approx(0.0168)


def test_output_dominates():
    total = cost_usd("claude-sonnet-5.5", 100, 400)
    out_only = cost_usd("claude-sonnet-5.5", 0, 400)
    assert out_only / total == approx(0.952, abs=0.001)


def test_chat_rereads_history():
    assert chat_input_tokens(1, 100, 400) == 100
    assert chat_input_tokens(20, 100, 400) == 9_600


def test_twenty_turn_chat():
    # 97,000 input tokens and 8,000 output tokens in total
    assert chat_cost_usd("claude-sonnet-5.5", 20, 100, 400) == approx(0.274)
    # three times the price of 20 fresh questions
    fresh = 20 * cost_usd("claude-sonnet-5.5", 100, 400)
    assert chat_cost_usd("claude-sonnet-5.5", 20, 100, 400) / fresh == approx(3.26, abs=0.01)
