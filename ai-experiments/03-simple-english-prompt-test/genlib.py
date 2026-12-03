"""Shared helper: one Gemini generate call with backoff, logging and a hard call budget.
The API key is read by the SDK from the GEMINI_API_KEY env var. It is never printed or saved."""
import json, time, random, os, datetime
from google import genai
from google.genai import types

_client = None
def client():
    global _client
    if _client is None:
        _client = genai.Client(http_options=types.HttpOptions(api_version="v1beta"))
    return _client

def log(path, msg):
    with open(path, "a") as f:
        f.write(f"{datetime.datetime.now().isoformat(timespec='seconds')} {msg}\n")

def generate(model, prompt, logpath, thinking_budget=None, temperature=0.0, max_tries=7):
    """Returns dict(text, output_tokens, thought_tokens, prompt_tokens, total_tokens, seconds, attempts, error)."""
    cfg = {"temperature": temperature}
    if thinking_budget is not None:
        cfg["thinking_config"] = types.ThinkingConfig(thinking_budget=thinking_budget)
    config = types.GenerateContentConfig(**cfg)
    attempts = 0
    for i in range(max_tries):
        attempts += 1
        t0 = time.perf_counter()
        try:
            r = client().models.generate_content(model=model, contents=prompt, config=config)
            dt = time.perf_counter() - t0
            u = r.usage_metadata
            text = r.text or ""
            log(logpath, f"OK model={model} attempt={attempts} sec={dt:.2f}")
            return dict(text=text,
                        output_tokens=getattr(u, "candidates_token_count", None) or 0,
                        thought_tokens=getattr(u, "thoughts_token_count", None) or 0,
                        prompt_tokens=getattr(u, "prompt_token_count", None) or 0,
                        total_tokens=getattr(u, "total_token_count", None) or 0,
                        seconds=round(dt, 3), attempts=attempts, error=None)
        except Exception as e:
            msg = str(e)
            code = "429" if ("429" in msg or "RESOURCE_EXHAUSTED" in msg) else ("5xx" if any(c in msg for c in ("500", "503", "504", "UNAVAILABLE")) else "other")
            log(logpath, f"ERR model={model} attempt={attempts} kind={code} {msg[:120].replace(chr(10),' ')}")
            if code == "other" and "quota" not in msg.lower():
                return dict(text="", output_tokens=0, thought_tokens=0, prompt_tokens=0, total_tokens=0,
                            seconds=0, attempts=attempts, error=msg[:200])
            time.sleep(min(90, 5 * 2 ** i) + random.random() * 3)
    return dict(text="", output_tokens=0, thought_tokens=0, prompt_tokens=0, total_tokens=0,
                seconds=0, attempts=attempts, error="gave up after retries")
