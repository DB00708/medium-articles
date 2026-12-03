# 02 - Hindi token tax

Question: how many more tokens does the same sentence cost in Hindi, Hinglish, Tamil, Telugu, Bengali, Marathi, Arabic, Japanese, Spanish and German, compared with English? What does that do to a bill and to a context window?

All numbers below are MEASURED (token counts from the vendors' own tokenizers) unless marked ESTIMATE. Run date: 3 Dec 2026.

## Headline numbers (Gemini tokenizer, 40 FLORES sentences)

| Number | Value | File and key |
|---|---|---|
| Hindi vs English, median ratio per sentence | 1.23x (range 0.91x to 1.76x, IQR 1.14 to 1.42) | `results/summary.json` > tokenizers > gemini-2.5-flash-lite > flores_40 > hi |
| Hindi vs English, bill multiplier (sum of tokens) | 1.26x | same block, `bill_multiplier_total` |
| Hinglish vs English, median / bill | 1.52x / 1.53x (range 1.00x to 2.29x) | same, `hinglish` |
| Worst language | Telugu, 1.73x median (bill 1.68x) | same, `te` |
| Best language | Japanese 1.21x, Hindi 1.23x, Bengali 1.24x (Spanish 1.28x, German 1.26x) | `gemini_rank_by_median_ratio_best_to_worst` |
| Same Hindi, OpenAI o200k_base tokenizer | 1.45x median (1.11x to 2.30x), bill 1.51x | tokenizers > tiktoken-o200k_base > flores_40 > hi |
| Context window, 1,000,000 tokens (Gemini) | 41,753 English messages vs 33,167 Hindi messages (a message = the mean FLORES sentence, 24 vs 30 tokens); Hinglish 27,247 | `messages_in_1M_context` |
| Everyday questions (10, AI-written, see below) | Hindi 1.12x median, 1.16x bill; Hinglish 1.28x median, 1.37x bill | tokenizers > gemini-2.5-flash-lite > everyday_10 |
| Answer side (flash-lite, 40 calls) | Hindi answers use 49.5 output tokens vs 44.1 English (1.12x; per question median 1.17x, range 0.85x to 1.27x). Wall time 1.02x (noise level) | `generation_check` |
| Illustrative cost, input only | 1M English FLORES-size sentences cost USD 2.40, Hindi USD 3.02 at USD 0.10 per 1M input tokens | `usd_input_per_1M_messages` |

Price: Gemini 2.5 Flash-Lite paid tier, Standard, USD 0.10 per 1M input and USD 0.40 per 1M output. Vendor list price from https://ai.google.dev/gemini-api/docs/pricing, fetched 3 Dec 2026. Only this one model's price is used.

Main finding to carry into the post: the tax depends on the tokenizer. On Gemini, Hindi costs about 1.2x English. On OpenAI's o200k_base, Hindi costs about 1.45x. Tamil, Telugu and Hinglish are the expensive ones on both. Hinglish (Roman letters) is costlier than Devanagari Hindi on Gemini (1.52x vs 1.23x) but about the same on o200k_base (1.63x vs 1.45x).

## Data

- `data/sentences.jsonl`: 50 rows. Each row has `texts` per language with `ai_translated` and a source note.
  - 40 rows (`F01`..`F40`, `set: flores`): FLORES-200 devtest sentences. English 5 to 25 words, stratified by domain (14 Wikinews, 13 Wikivoyage, 13 Wikibooks), random seed 7. Human translations in en, hi, ta, te, bn, mr, ar, jpn, es, de. `ai_translated: false`.
  - Source: FLORES-200, Meta / NLLB team, https://github.com/facebookresearch/flores/tree/main/flores200 , file https://dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz . Licence stated by the project: CC BY-SA 4.0 (check the repo before redistributing the sentences).
  - Hinglish for all 40: no public Hinglish counterpart exists in FLORES. An AI romanised the FLORES Hindi line. `ai_translated: true`, `status: NEEDS_DIVYANSH`. Source of the lines: `data/hinglish_flores.py`.
  - 10 rows (`Q01`..`Q10`, `set: everyday`): everyday questions (greeting, bill, refund, how-to, health, travel, bank, groceries) written by an AI. English is the source. Hindi and Hinglish are AI translations, `NEEDS_DIVYANSH`. Used for the second token count and for the generation check.
- FLORES sentences are encyclopedic news and wiki text, not chat. The everyday set is closer to what a user types but has only 10 items and only 3 languages. Read both.

## Scripts and rerun

```bash
python3 -m venv venv && venv/bin/pip install -r requirements.txt
# optional, only to rebuild the data from the FLORES tarball (sentences.jsonl is already committed):
#   python3 -I select_sentences.py <path-to>/flores200_dataset && python3 -I build_dataset.py
set -a; . /path/to/gemini.env; set +a        # defines GEMINI_API_KEY; never print it
venv/bin/python -I count_tokens.py           # 470 sentence x language texts, 2 Gemini models + tiktoken -> results/token_counts.jsonl
venv/bin/python -I generation_check.py       # 40 generate calls -> results/generation.jsonl
python3 -I analyze.py                        # no API calls -> results/summary.json
```

Pinned: google-genai 3.7.0, tiktoken 0.14.0. `count_tokens.py` sends only the sentence text: no system prompt, no instruction.

## Files

- `results/token_counts.jsonl`: raw rows, one per sentence x language x tokenizer: `tokens`, `chars`, `words` (whitespace-split). 1,410 rows.
- `results/generation.jsonl`: raw rows of the generation check, with `output_text`, `output_tokens`, `prompt_tokens`, `wall_s`, `model_version`.
- `results/summary.json`: all aggregates (per tokenizer, per set, per language: median and mean tokens, tokens per word, tokens per English word, chars per token, ratio to English median/min/max/Q1/Q3, bill multiplier, messages per 1M context, USD per 1M messages; generation summary).
- `analyze.py`: the arithmetic. Definitions: ratio per sentence = tokens(lang) / tokens(English, same sentence). Bill multiplier = sum of language tokens / sum of English tokens. Messages in context = 1,000,000 / mean tokens per sentence. Tokens per word uses whitespace words; Japanese has none, so it is `null` (use `tokens_per_english_word` instead).

## Odd things and caveats

- `gemini-2.5-flash-lite` and `gemini-2.5-flash` returned identical counts for all 470 texts (0 disagreements). They share a tokenizer, so the two models add no information. Treat them as one "Gemini" number.
- Per-sentence ratios go below 1.0 in places (Hindi min 0.91x, Bengali 0.71x, Japanese 0.79x): a short translation can cost fewer tokens than a long English sentence.
- Generation check: 10 questions x 2 languages x 2 repetitions at temperature 0 and thinking budget 0. Hindi answers came back fully in Devanagari (script share 1.00 in `summary.json`). The prompt included "Answer in 2 sentences." in English for both languages, so both prompt token counts include the same English instruction (`prompt_tokens` is not a clean Hindi-vs-English measure; use `results/token_counts.jsonl` for that). `thoughts_tokens` were 0 on all calls. `devanagari_share` was removed from the raw file because the first version of that field was computed wrongly; `analyze.py` recomputes it from `output_text`. The generation check was not repeated (budget 60 calls; 40 used).
- Wall time is one client in one location on a free-tier key; the 1.02x difference is inside noise.

## What was NOT measured

- Other models' tokenizers (Claude, Llama, Mistral, Sarvam, and so on). Only Gemini 2.5 (countTokens) and OpenAI o200k_base (tiktoken, offline) were counted. o200k_base is an OpenAI vocabulary; it says nothing about Claude.
- Quality of the answers in any language. The generation check counts tokens and time only.
- How translation length changes the count. A different translator would give a different Hindi length; FLORES translations are human but one version only.
- Dollar cost on any model other than Gemini 2.5 Flash-Lite, and any batch, cached or priority pricing.
- Voice, images and any non-text tokens.

## Needs Divyansh to check

- Hinglish for all 40 FLORES sentences (`data/hinglish_flores.py`): spelling and naturalness. These are romanisations of formal FLORES Hindi, so real WhatsApp Hinglish would likely be shorter and could change the 1.5x figure.
- Hindi and Hinglish of the 10 everyday questions (`data/sentences.jsonl`, rows `Q01`..`Q10`): meaning and natural phrasing.
- Optional: whether the FLORES Hindi reads naturally to him (human translation, but formal register).

## Licence note for `data/`

The FLORES-200 sentences and their human translations in `data/` come from Meta's FLORES-200 and are shared under CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/), with attribution to the FLORES-200 / NLLB team. The Hinglish lines and the 10 everyday questions were written with an AI and have not been checked by a Hindi speaker.
