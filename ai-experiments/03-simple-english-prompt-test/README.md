# 03: Does a "Simplified Technical English" prompt make answers shorter, easier to read, and still right?

Run date: 2026-12-03. Everything below is MEASURED from `results/rows.jsonl` (one row per API call, raw text included) unless marked otherwise.

## What this is (and is not)
- Variant C is **my paraphrase of the idea** behind ASD-STE100 (short sentences, active voice, simple words, one idea per sentence, no filler). It is **NOT the official ASD-STE100 specification** (the real spec, Issue 9 per Wikipedia, has 53 writing rules and a dictionary of about 900 words: https://en.wikipedia.org/wiki/Simplified_Technical_English ; I did not read the spec itself). The exact text is `STE_RULES` in `prompts.py`:
  > Answer using these writing rules. Use no more than 20 words in each sentence. Use the active voice. Use simple, common words. Use one word for one meaning. Put one idea in each sentence. Do not use filler words or polite openings. Give the answer first.
- The popular Medium claim ("Karpathy suggested it") is not tested here. This only tests whether this prompt style changes the answers.

## Design
- 30 prompts: 20 checkable (`c01`..`c20`, factual or arithmetic, answer verified by me in `prompts.py`, checked by regex on the answer text) + 10 open "explain X to a beginner" (`o01`..`o10`, no pass/fail).
- Variants: A plain; B + "Be brief."; C STE-style rules prepended; D + "Explain like I am 12."
- Models: `gemini-2.5-flash-lite`, `gemini-2.5-flash`. Temperature 0, thinking budget 0 (accepted by both; all rows show 0 thought tokens). Free-tier API, google-genai 3.7.0, API version v1beta.
- 30 x 4 x 2 = 240 calls + noise runs: 5 prompts (c01, c04, c10, o01, o05) x 2 extra runs of variant A x 2 models = 20. Total 260 rows.
- Metrics per call: output tokens (candidates), total tokens, wall seconds (client side, includes network), word count, average sentence length, Flesch reading ease (`readability.py`: 206.835 - 1.015*words/sentence - 84.6*syllables/word; crude vowel-group syllable counter; markdown and code blocks stripped; list items count as sentences).

## Rerun
```
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
source /path/to/gemini.env      # exports GEMINI_API_KEY; never print it
.venv/bin/python -I run.py --budget 300     # resumable; skips rows already in results/rows.jsonl
.venv/bin/python -I aggregate.py            # writes results/summary.json
```

## Where each number lives
| What | File / key |
|---|---|
| Raw rows (text, tokens, seconds, metrics, pass) | `results/rows.jsonl` |
| Medians, pass counts, change vs A | `results/summary.json` -> `per_model_variant["<model>|<variant>"]` |
| Per-prompt token ratio vs A | `summary.json` -> `paired_vs_A` |
| Run-to-run noise (variant A x3) | `summary.json` -> `noise` |
| Hand review of automatic pass/fail | `hand_review.json` |
| Models the key can call | `results/available_models.json` |
| Call count, errors | `results/call_count.txt`, `results/run.log` |

## Headline results (medians over all 30 prompts)
| model | variant | out tokens | seconds | Flesch | avg sentence words | pass auto (of 20) | pass hand-checked |
|---|---|---|---|---|---|---|---|
| flash-lite | A plain | 233.5 | 1.46 | 61.7 | 9.0 | 20/20 | 20/20 |
| flash-lite | B brief | 16.5 | 0.55 | 57.2 | 4.6 | 20/20 | 20/20 |
| flash-lite | C STE-style | 35.5 | 0.62 | 69.2 | 5.3 | 19/20 | 19/20 |
| flash-lite | D ELI12 | 456.5 | 2.14 | 77.8 | 10.8 | 20/20 | 20/20 |
| flash | A plain | 111.5 | 0.77 | 68.6 | 9.0 | 20/20 | 20/20 |
| flash | B brief | 15.5 | 0.72 | 61.8 | 3.8 | 20/20 | 20/20 |
| flash | C STE-style | 16.0 | 0.65 | 75.8 | 6.3 | 14/20 | 20/20 |
| flash | D ELI12 | 254.0 | 1.34 | 77.4 | 11.1 | 20/20 | 20/20 |

- Tokens vs A (median per-prompt ratio, `paired_vs_A`): flash-lite B 0.12x, C 0.24x, D 2.24x; flash B 0.19x, C 0.14x, D 2.0x. C was shorter than A on 27/30 (lite) and 29/30 (flash) prompts. B was shorter on 30/30 for both.
- **Brevity, not "simple English", did most of the work.** "Be brief." cut tokens as much as or more than the STE-style prompt (lite: 16.5 vs 35.5 median). The STE-style prompt beat B on reading ease (Flesch lite 69.2 vs 57.2; flash 75.8 vs 61.8), because B gives terse fragments and formulas that the crude Flesch scores low. Open "explain" prompts only (`open_median_*` in summary): output tokens A 720 / B 85 / C 40.5 / D 586.5 (lite); A 571 / B 117.5 / C 27 / D 450 (flash).
- "Explain like I am 12" (D) made answers about 2x LONGER on both models on the full set, though easier to read (Flesch about 77).
- **Correctness.** Automatic pass counts come from regex checks. I read every automatic failure (`hand_review.json`). On flash, all 6 C failures were correct answers written as words ("thirty-six", "Ten thousand eighty") or a paraphrase ("cannot find the requested page"), so automatic 14/20 is a check artefact and hand-checked is 20/20. That is itself an effect of the C prompt: it spells numbers out. On flash-lite one automatic pass was a **false pass**: C on c10 began "You get 80 rupees back." (wrong) and reached the right 65 only in the last sentence. By hand that is a fail, so lite C is 19/20 (c10 wrong, c14 counted correct by hand). The "give the answer first" rule made the small model commit before it computed. I did not read every automatic pass (see not-measured). I scanned the passes whose first sentence lacked the expected answer.
- **Differences vs noise** (variant A, 3 runs of each of 5 prompts, `summary.json -> noise`): flash-lite was identical across runs (0% token range on 5/5 prompts). flash varied by a median 8% and at most 15.4% of its median tokens (o01: 451/521/456). The variant effects on tokens (-80% to -90% for B and C; +100% for D) are far larger than that spread. Flesch moved by up to 4.8 points between runs of A on flash (o01), so B's gap vs A (4.5 to 6.9 points lower) is within noise, C's (+7 to +8) and D's (+9 to +16) are larger but only moderately. 3 runs of 5 prompts is a small noise sample.
- Seconds: 0.5 to 2 s for short answers is mostly network and the free shared quota (other jobs ran at the same time). Treat as indicative.

## What was NOT measured
- Answer quality beyond the automatic check and my reading of failures: no human or LLM judge of the 10 open answers (correctness, completeness, tone). Open prompts have no pass/fail.
- Whether STE-style answers are easier for real readers. Flesch is a crude proxy and my syllable counter is rough.
- The official ASD-STE100 spec. Only a paraphrase was tested.
- Other models or providers, other languages (including Hindi), long prompts, putting the instruction in a system prompt, higher temperature, thinking turned on.
- Dollar cost (see experiment 04 for pricing). Free-tier calls cost $0 here.
- The 20 checkable questions are easy, so 100% pass for A/B/D says little about harder tasks.
- Noise for B/C/D (noise was measured on A only).
- 22 early attempts failed with HTTP 400 (my first client used API v1, which rejects thinking_config). No tokens were produced. I switched to v1beta and re-ran from scratch. The empty rows are in `results/failed_attempt_400_thinking_v1.jsonl.bak`.
