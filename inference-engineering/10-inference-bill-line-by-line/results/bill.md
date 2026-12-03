## Line-by-line baseline bill, dec2026 prices

450,000 conversations/month, 2.80 user turns each.

| Line | USD/month | Share |
|---|---:|---:|
| Chat input, uncached | 3,343 | 57.6% |
| Chat input, cache reads | 313 | 5.4% |
| Chat output, visible answer | 746 | 12.9% |
| Chat output, thinking tokens | 444 | 7.6% |
| Regenerations (user hits retry) | 145 | 2.5% |
| Cache writes / storage | 0 | 0.0% |
| Background summaries | 813 | 14.0% |
| Evals (LLM-as-judge) | 1 | 0.0% |
| Embeddings | 2 | 0.0% |
| Moderation | 0 | 0.0% |
| **Total** | **5,807** | |

Cost per conversation: $0.01290

## Cuts applied in order, dec2026 prices

| Scenario | USD/month | Per conversation | vs baseline |
|---|---:|---:|---:|
| No caching (counterfactual) | 8,706 | $0.01935 | +49.9% |
| Baseline (implicit caching on) | 5,807 | $0.01290 | +0.0% |
| + thinking off, 80-word length rule | 5,033 | $0.01119 | -13.3% |
| + summaries on Flash-Lite | 4,359 | $0.00969 | -24.9% |
| + background work on Batch | 4,319 | $0.00960 | -25.6% |

## Line-by-line baseline bill, jan2027 prices

450,000 conversations/month, 2.80 user turns each.

| Line | USD/month | Share |
|---|---:|---:|
| Chat input, uncached | 6,687 | 57.6% |
| Chat input, cache reads | 625 | 5.4% |
| Chat output, visible answer | 1,493 | 12.9% |
| Chat output, thinking tokens | 888 | 7.6% |
| Regenerations (user hits retry) | 291 | 2.5% |
| Cache writes / storage | 0 | 0.0% |
| Background summaries | 1,626 | 14.0% |
| Evals (LLM-as-judge) | 1 | 0.0% |
| Embeddings | 2 | 0.0% |
| Moderation | 0 | 0.0% |
| **Total** | **11,612** | |

Cost per conversation: $0.02580

## Cuts applied in order, jan2027 prices

| Scenario | USD/month | Per conversation | vs baseline |
|---|---:|---:|---:|
| No caching (counterfactual) | 17,409 | $0.03869 | +49.9% |
| Baseline (implicit caching on) | 11,612 | $0.02580 | +0.0% |
| + thinking off, 80-word length rule | 10,064 | $0.02237 | -13.3% |
| + summaries on Flash-Lite | 8,639 | $0.01920 | -25.6% |
| + background work on Batch | 8,599 | $0.01911 | -25.9% |

## Measured per-call stats (chat model)

```
{
  "baseline": {
    "chat_calls": 112,
    "cache_hit_share_of_prompt_tokens": 0.483284953850407,
    "calls_with_any_cache_hit": 0.6964285714285714,
    "output_tokens_median": 147.5,
    "output_tokens_p90": 256,
    "thinking_tokens_median": 0.0,
    "thinking_tokens_p90": 226,
    "thinking_share_of_output": 0.37298408535072486,
    "prompt_tokens_median": 6840.5,
    "latency_s_median": 6.0995,
    "latency_s_p90": 11.31,
    "judge_score_mean": 4.875,
    "judge_score_n": 40,
    "calls_needing_retry": 0,
    "failed_calls": 0,
    "total_api_calls": 320,
    "cached_share_when_hit_median": 0.6853517385457663,
    "chat_calls_with_thinking": 42,
    "turn1_cache_hit_rate": 0.15,
    "uncached_input_tokens_turn1": 237636,
    "uncached_input_tokens_later_turns": 158609,
    "later_turn_cached_tokens_min_max": [
      4574,
      5181
    ],
    "later_turn_cache_hit_rate": 1.0,
    "summary_gemini-3.8-flash": {
      "n": 28,
      "output_tokens_median": 30.5,
      "thinking_tokens_median": 530.0,
      "usd_per_summary_mean": 0.0025806964285714287
    },
    "summary_gemini-3.5-flash-lite": {
      "n": 28,
      "output_tokens_median": 55.5,
      "thinking_tokens_median": 0.0,
      "usd_per_summary_mean": 0.00032008214285714285
    },
    "chat_usd_per_conversation": {
      "n": 40,
      "median": 0.009983549999999999,
      "p90": 0.017348699999999998,
      "mean": 0.010769454375
    }
  },
  "lean": {
    "chat_calls": 112,
    "cache_hit_share_of_prompt_tokens": 0.4673156833107749,
    "calls_with_any_cache_hit": 0.6785714285714286,
    "output_tokens_median": 84.5,
    "output_tokens_p90": 109,
    "thinking_tokens_median": 0.0,
    "thinking_tokens_p90": 0,
    "thinking_share_of_output": 0.07603400515808578,
    "prompt_tokens_median": 6754.0,
    "latency_s_median": 3.9245,
    "latency_s_p90": 6.073,
    "judge_score_mean": 5,
    "judge_score_n": 40,
    "calls_needing_retry": 0,
    "failed_calls": 0,
    "total_api_calls": 320,
    "cached_share_when_hit_median": 0.6882765688152432,
    "chat_calls_with_thinking": 9,
    "turn1_cache_hit_rate": 0.1,
    "uncached_input_tokens_turn1": 248015,
    "uncached_input_tokens_later_turns": 156563,
    "later_turn_cached_tokens_min_max": [
      2282,
      5025
    ],
    "later_turn_cache_hit_rate": 1.0,
    "summary_gemini-3.8-flash": {
      "n": 28,
      "output_tokens_median": 28.0,
      "thinking_tokens_median": 544.5,
      "usd_per_summary_mean": 0.00238575
    },
    "summary_gemini-3.5-flash-lite": {
      "n": 28,
      "output_tokens_median": 52.0,
      "thinking_tokens_median": 0.0,
      "usd_per_summary_mean": 0.00024547857142857144
    },
    "chat_usd_per_conversation": {
      "n": 40,
      "median": 0.0083752125,
      "p90": 0.016385399999999998,
      "mean": 0.0092328
    }
  }
}
```

This experiment's own API spend at list price: $0.96