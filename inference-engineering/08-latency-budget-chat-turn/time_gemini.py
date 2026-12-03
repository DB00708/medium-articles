"""Time one chat turn against the Gemini API, stage by stage.

Per run it records:
  dns_s, tcp_s, tls_s  - a fresh DNS lookup, TCP connect and TLS handshake to the API host
  ttft_s               - request sent to first non-empty text chunk (warm connection)
  total_s              - request sent to stream end
  decode_tok_s         - tokens after the first chunk / (total - ttft): speed after the first chunk
  e2e_tok_s            - output_tokens / total: Artificial Analysis-style "over the full request"

Usage:
  python time_gemini.py --models gemini-2.5-flash-lite gemini-2.5-flash --n 30
Reads GEMINI_API_KEY from the environment. Writes results/gemini_runs.jsonl.
"""
import argparse
import json
import os
import socket
import ssl
import time
from datetime import datetime, timezone

from google import genai
from google.genai import types

from prompts import long_prompt, short_prompt

HOST = "generativelanguage.googleapis.com"


def connect_times(host: str = HOST, port: int = 443) -> dict:
    t0 = time.perf_counter()
    addr = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)[0][4]
    t1 = time.perf_counter()
    sock = socket.create_connection(addr[:2], timeout=10)
    t2 = time.perf_counter()
    ctx = ssl.create_default_context()
    tls = ctx.wrap_socket(sock, server_hostname=host)
    t3 = time.perf_counter()
    tls.close()
    return {"dns_s": t1 - t0, "tcp_s": t2 - t1, "tls_s": t3 - t2}


def time_turn(client, model: str, prompt: str, max_tokens: int = 400) -> dict:
    config = types.GenerateContentConfig(
        max_output_tokens=max_tokens,
        thinking_config=types.ThinkingConfig(thinking_budget=0),  # non-reasoning, like a chat turn
    )
    t0 = time.perf_counter()
    first = None
    tokens_at_first = 0
    chunk_log = []  # (seconds since send, cumulative output tokens)
    usage = None
    model_version = None
    for chunk in client.models.generate_content_stream(model=model, contents=prompt, config=config):
        now = time.perf_counter()
        usage = chunk.usage_metadata or usage
        model_version = chunk.model_version or model_version
        sofar = (usage.candidates_token_count or 0) if usage else 0
        chunk_log.append((round(now - t0, 4), sofar))
        if first is None and chunk.text:
            first, tokens_at_first = now, sofar
    end = time.perf_counter()

    out = usage.candidates_token_count or 0
    decode_s = end - first
    return {
        "ttft_s": first - t0,
        "total_s": end - t0,
        "output_tokens": out,
        "input_tokens": usage.prompt_token_count,
        "thought_tokens": usage.thoughts_token_count or 0,
        "chunks": len(chunk_log),
        "tokens_in_first_chunk": tokens_at_first,
        "chunk_log": chunk_log,
        # Only tokens that arrived after the first chunk count toward decode speed.
        "decode_tok_s": (out - tokens_at_first) / decode_s if decode_s > 0 else None,
        "e2e_tok_s": out / (end - t0),
        "model_version": model_version,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=["gemini-2.5-flash-lite", "gemini-2.5-flash"])
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--out", default="results/gemini_runs.jsonl")
    args = ap.parse_args()

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "a", encoding="utf-8") as f:
        for model in args.models:
            for size, make in (("short", short_prompt), ("long", long_prompt)):
                # Warm-up: first call pays DNS + TLS on the client's pool. Logged, not counted.
                for i in range(args.n + 1):
                    row = {"model": model, "prompt": size, "run": i, "warmup": i == 0,
                           "utc": datetime.now(timezone.utc).isoformat()}
                    row.update(connect_times())
                    try:
                        row.update(time_turn(client, model, make()))
                    except Exception as e:  # keep going, record the failure
                        row["error"] = f"{type(e).__name__}: {e}"[:300]
                    f.write(json.dumps(row) + "\n")
                    f.flush()
                    print(model, size, i, {k: round(v, 3) for k, v in row.items()
                                           if isinstance(v, float)}, row.get("error", ""))
                    time.sleep(1)


if __name__ == "__main__":
    main()
