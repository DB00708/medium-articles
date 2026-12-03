# 05-ai-bill-check: one command to check your own AI bill

`ai_bill_check.py` is one file, 115 lines, standard library only. `tiktoken` and `google-genai` are optional and imported lazily. It does three jobs:

- `count`: tokens, characters, tokens per word and input cost of one text.
- `compare`: tokens of several texts, as a ratio to the first (same prompt in two languages or two phrasings).
- `variants`: the same question with 3 instruction variants (plain, `Be brief.`, STE-style) sent to Gemini; prints output tokens, words, seconds, Flesch reading ease.

No price is built in. You copy your prices (USD per 1M tokens) from the vendor pricing page and pass them with `--price-in` and `--price-out`. Output cost needs `--out-tokens` (the output you expect per call); without it the tool prints input cost only and says so.

## Setup
```bash
python3 -m venv venv && venv/bin/pip install -r requirements.txt   # optional: count works with neither package
export GEMINI_API_KEY=...   # only for --gemini and variants. Read from the environment, never printed or stored.
```
Without tiktoken, `count` prints a rough ESTIMATE (larger of 1.3 x words and characters / 4) and says so. With tiktoken it uses `o200k_base`, OpenAI's tokenizer, which is only an approximation for other vendors. No network call happens unless you pass `--gemini` or run `variants`.

## Commands
```bash
python3 ai_bill_check.py count --file demo/F01_en.txt --price-in 0.10 --price-out 0.40
python3 ai_bill_check.py count --file demo/F01_en.txt --gemini --price-in 0.10          # countTokens, default model gemini-2.5-flash-lite
python3 ai_bill_check.py compare --file demo/F01_en.txt --file demo/F01_hi.txt [--gemini]
python3 ai_bill_check.py variants --question "Explain to a beginner what DNS is." --yes   # exactly 3 generate calls
python3 ai_bill_check.py variants --question "What is 15% of 240?"                       # no key: dry run, prints what it would send
python3 -I test_ai_bill_check.py                                                         # 8 offline tests
```
`variants` says "exactly 3 calls" before it runs and asks `Type y to run`; `--yes` only skips that question. `--dry-run` forces the dry run. Prices used in the demo (`0.10`, `0.40`) are placeholders to show the arithmetic, not vendor prices.

## Which file holds which number
| What | File |
|---|---|
| count, tiktoken, EN and HI sentence | `results/count_offline.log` |
| count, Gemini countTokens, 2 English sentences | `results/count_gemini.log` |
| compare EN vs HI, tiktoken / Gemini | `results/compare_offline.log`, `results/compare_gemini.log` |
| variants, 3 real calls | `results/variants.log` |
| variants dry run (no key) | `results/variants_dry_run.log` |
| Inputs | `demo/*.txt`: FLORES-200 devtest sentences F01 and F02 from `../02-hindi-token-tax/data/sentences.jsonl` (the Hindi one is the dataset's own translation) |

## Cross-check against the earlier experiments (MEASURED)
- Token counts match `../02-hindi-token-tax/results/token_counts.jsonl` for the same text: F01 en 30 (Gemini flash-lite) / 29 (tiktoken); F01 hi 37 / 43; F02 en 19 / 19. Compare ratios 1.23x (Gemini) and 1.48x (tiktoken) follow from those counts.
- `variants` for "Explain to a beginner what DNS is." matches `../03-simple-english-prompt-test/results/rows.jsonl` (o01, flash-lite, run 0): output tokens 702 / 84 / 36, Flesch 61.0 / 61.0 / 72.8, words 458 / 56 / 28. Seconds differ run to run (3.42 vs 3.23 for plain). The tool runs variants A, B and C of that experiment, with the exact C wording, temperature 0, thinking budget 0, `api_version="v1beta"`. Variant D is not included.
- The tool's Flesch function is a copy of `readability.py`; a test compares them on three texts.

## Budget used
6 generate calls in total (3 for the first `variants` run, 3 more after I changed how words are counted); about 6 countTokens calls.

## What was NOT measured
- Dollar cost against a real bill: no prices are built in, and the demo prices are placeholders.
- Output cost needs your own estimate of output tokens (`--out-tokens`); the tool does not know them before you call the API.
- Cached tokens, batch discounts, thinking tokens (variants turns thinking off), image or audio tokens, and system-prompt or chat-history overhead. `count` counts only the text in the file.
- Other vendors' tokenizers (Anthropic, Llama and so on). tiktoken's `o200k_base` is an approximation for them.
- `variants` is one question, one run, one model; it shows the method, not a general result. Experiment 03 has the 30-prompt result.
- The no-tiktoken ESTIMATE path is unit-tested but was not run as a demo.
