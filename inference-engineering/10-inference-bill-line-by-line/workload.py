"""Run a small simulated chat workload on the Gemini API and log real usage.

Two conditions over the same 40 scripted conversations:
  baseline: default thinking, no length rule
  lean:     thinking_budget=0 and a length rule at the top of the system prompt
Plus per-conversation background work: a memory summary (on two models), an
LLM-as-judge eval call, and embeddings of every user message.

Every API call is one line in results/calls.jsonl.
Usage: python workload.py
"""

import json
import os
import random
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from google import genai
from google.genai import types

import prompts

CHAT_MODEL = "gemini-3.8-flash"
LITE_MODEL = "gemini-3.5-flash-lite"
EMBED_MODEL = "gemini-embedding-001"
MAX_ATTEMPTS = 4
WORKERS = 8

OUT = Path(__file__).parent / "results"
OUT.mkdir(exist_ok=True)
CALLS = OUT / "calls.jsonl"

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
_lock = threading.Lock()


def log(rec):
    with _lock, CALLS.open("a", encoding="utf-8") as f:
        f.write(json.dumps(rec) + "\n")


def usage_dict(u):
    return {
        "prompt_tokens": u.prompt_token_count or 0,
        "cached_tokens": u.cached_content_token_count or 0,
        "output_tokens": u.candidates_token_count or 0,
        "thinking_tokens": u.thoughts_token_count or 0,
    }


def call(kind, model, contents, config, meta):
    """generate_content with retries. Logs attempts and the final usage."""
    errors = []
    for attempt in range(1, MAX_ATTEMPTS + 1):
        t0 = time.perf_counter()
        try:
            r = client.models.generate_content(model=model, contents=contents, config=config)
            rec = {"kind": kind, "model": model, "attempts": attempt, "errors": errors,
                   "latency_s": round(time.perf_counter() - t0, 3), **meta,
                   **usage_dict(r.usage_metadata)}
            log(rec)
            return r.text or ""
        except Exception as e:  # noqa: BLE001  (we want to count every failure)
            errors.append(f"{type(e).__name__}: {str(e)[:160]}")
            time.sleep(2 ** attempt)
    log({"kind": kind, "model": model, "attempts": MAX_ATTEMPTS, "errors": errors,
         "failed": True, **meta})
    return ""


def run_conversation(condition, conv_id):
    if condition == "baseline":
        system = prompts.SYSTEM_PROMPT
        cfg = types.GenerateContentConfig(system_instruction=system)
    else:
        system = prompts.LEAN_SUFFIX.strip() + "\n\n" + prompts.SYSTEM_PROMPT
        cfg = types.GenerateContentConfig(
            system_instruction=system,
            thinking_config=types.ThinkingConfig(thinking_budget=0))

    rng = random.Random(conv_id)
    n_turns = prompts.TURNS[conv_id]
    user_msgs = [prompts.OPENERS[conv_id]] + rng.sample(prompts.FOLLOW_UPS, n_turns - 1)

    history, transcript = [], []
    for turn, msg in enumerate(user_msgs, start=1):
        history.append(types.Content(role="user", parts=[types.Part(text=msg)]))
        meta = {"condition": condition, "conv_id": conv_id, "turn": turn}
        answer = call("chat", CHAT_MODEL, history, cfg, meta)
        history.append(types.Content(role="model", parts=[types.Part(text=answer)]))
        transcript.append(f"User: {msg}\nPip: {answer}")

    text = "\n\n".join(transcript)
    meta = {"condition": condition, "conv_id": conv_id, "turn": 0}

    # Background job: memory summary, only for chats with 2+ user turns.
    if n_turns >= 2:
        call("summary", CHAT_MODEL, prompts.SUMMARY_PROMPT + text, None, meta)
        call("summary", LITE_MODEL, prompts.SUMMARY_PROMPT + text, None, meta)

    # Eval: LLM-as-judge on the final answer.
    score = call("judge", LITE_MODEL, prompts.JUDGE_PROMPT + transcript[-1], None, meta)

    # Embeddings of every user message (for search / memory).
    for msg in user_msgs:
        ntok = client.models.count_tokens(model=CHAT_MODEL, contents=msg).total_tokens
        t0 = time.perf_counter()
        client.models.embed_content(model=EMBED_MODEL, contents=[msg])
        log({"kind": "embed", "model": EMBED_MODEL, "prompt_tokens": ntok, "cached_tokens": 0,
             "output_tokens": 0, "thinking_tokens": 0, "attempts": 1, "errors": [],
             "latency_s": round(time.perf_counter() - t0, 3), **meta})

    return {"condition": condition, "conv_id": conv_id, "turns": n_turns,
            "judge_score": score.strip()[:1]}


def main():
    if CALLS.exists():
        CALLS.unlink()
    started = datetime.now(timezone.utc).isoformat()
    sys_tokens = client.models.count_tokens(model=CHAT_MODEL,
                                            contents=prompts.SYSTEM_PROMPT).total_tokens
    convs = []
    for condition in ("baseline", "lean"):
        with ThreadPoolExecutor(WORKERS) as ex:
            convs += list(ex.map(lambda i: run_conversation(condition, i),
                                 range(len(prompts.TURNS))))
    (OUT / "conversations.json").write_text(json.dumps(convs, indent=2))
    (OUT / "run_meta.json").write_text(json.dumps({
        "started_utc": started, "finished_utc": datetime.now(timezone.utc).isoformat(),
        "chat_model": CHAT_MODEL, "lite_model": LITE_MODEL, "embed_model": EMBED_MODEL,
        "system_prompt_tokens": sys_tokens, "conversations_per_condition": len(prompts.TURNS),
        "workers": WORKERS, "google_genai_version": genai.__version__,
    }, indent=2))
    print(f"done: {len(convs)} conversations, log in {CALLS}")


if __name__ == "__main__":
    main()
