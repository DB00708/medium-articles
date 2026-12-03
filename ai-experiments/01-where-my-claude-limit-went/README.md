# 01 - Where did my Claude Code limit go?

Question: in a heavy Claude Code user's session logs, which kind of token is the biggest?

## What it does

`limit_report.py` finds `~/.claude/projects/**/*.jsonl`, reads only usage numbers, timestamps, model ids and message ids, and prints aggregates:
tokens by type (fresh input, cache write, cache read, output), by model, by day, per session, the longest sessions, and how a turn's token load grows as a conversation grows.
`cost_estimate.py` applies Anthropic's list prices to those totals (an ESTIMATE).

## Setup and rerun

Python 3, standard library only. No install.

```
python3 limit_report.py
python3 limit_report.py --json out.json
python3 cost_estimate.py out.json     # writes results/cost_estimate.json (run from this folder)
```

To reproduce the shipped results: `python3 -I limit_report.py --json results/summary.json > results/run.log` then `python3 -I cost_estimate.py`.
Your logs keep growing, so a rerun gives slightly larger numbers than the files here (snapshot taken 3 Dec 2026).

## Which file holds which number

| File | Content | Status |
|---|---|---|
| `results/run.log` | the printed report: totals and shares by token type, by model, by day, by session length, longest sessions, turn growth | MEASURED |
| `results/summary.json` | the same as JSON; sessions numbered 1..N by start time | MEASURED |
| `results/cost_estimate.json`, `results/cost_estimate.log` | per-model list prices and share of an at-list-price bill by token type | ESTIMATE |

## De-duplication

Claude Code writes one log record per content block of an assistant message. All records of one message share `message.id` and carry identical input and cache numbers, but `output_tokens` grows as the stream finishes. Resumed or forked sessions also copy old records into new files.
The script counts every `message.id` once across all files, keeps the largest `output_tokens`, and credits the message to the session where it first appeared. On the shipped run: about 351,000 records became about 168,000 unique messages. `<synthetic>` records (no real model call) are skipped.

## Definitions

- Session: all records sharing one `sessionId` (subagent logs join their parent session). Turn: one unique assistant message (one model call; a tool-using reply is several turns).
- Turn growth table: per log file (one context window each), main conversations only (subagent files excluded).
- Share by session length: tokens in sessions with that many turns.

## Prices (ESTIMATE)

Source: https://platform.claude.com/docs/en/about-claude/pricing , fetched 3 Dec 2026. USD per 1M tokens, vendor list prices. The per-model table is in `results/cost_estimate.json` and the header of `cost_estimate.py`. Cache writes are priced by the logged split between 5-minute and 1-hour writes. Cache-read price differs by model (0.1x input for most; 0.05x for Opus 5.5 and Sonnet 5.5; 0.025x for Fable 5.1).
This applies list prices to logged tokens. It is NOT your subscription bill and NOT how a subscription limit is counted.

## What was NOT measured

- How Anthropic counts usage against Max/Pro plan limits. That is not in the logs. Whether cache reads count fully, partly or not at all toward a plan limit is unknown here.
- Real dollars paid. Plan fee, API credits, discounts, fast mode, US-only inference, Haiku 5.5's over-100k-prompt tier are not applied.
- Anything about message content, tasks or projects. Not read.
- Logs may be missing for sessions deleted from disk, other machines, or the web/desktop app if it logs elsewhere.
- Timestamps are shown in the machine's local day.

## Privacy

Runs offline, makes no network call. It reads only numbers, timestamps, model ids and message ids; it never reads or stores text, tool data, paths, project names or session ids. Outputs contain aggregates and model names only; sessions are numbered by start order. Check before sharing: `grep -E '/Users|[0-9a-f]{8}-[0-9a-f]{4}-' out.json`.

## `paste_version.py` (27 lines, the version from the Medium post)

`paste_version.py` imports only `glob`, `json` and `os`, makes no network call and writes no file. It reads the "assistant" marker, the message id, the model name and four token numbers from your Claude Code logs, counts each message once, and prints five lines of token totals and percentages.

```bash
python3 paste_version.py
```

Tested on macOS only. Other operating systems, other config folders and log retention were not tested.

## Paste-and-run version

`paste_version.py` is the short script from the post "Paste this to see where your Claude Code limit goes (offline)". Run it with `python3 -I paste_version.py`. It prints totals only.
