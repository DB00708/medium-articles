"""One Gemini generate call with exponential backoff on 429/5xx, a log, and a call counter.
The key is read by the SDK from GEMINI_API_KEY. It is never printed or saved."""
import time, random, datetime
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

EMPTY = dict(text="", output_tokens=0, thought_tokens=0, prompt_tokens=0, seconds=0, finish_reason=None)

def generate(model, prompt, logpath, config=None, max_tries=7):
    """Returns dict(text, tokens, seconds, finish_reason, attempts, n429, error). attempts counts every HTTP try."""
    attempts = n429 = 0
    cfg = types.GenerateContentConfig(**(config or {}))
    for i in range(max_tries):
        attempts += 1
        t0 = time.perf_counter()
        try:
            r = client().models.generate_content(model=model, contents=prompt, config=cfg)
            dt = time.perf_counter() - t0
            u = r.usage_metadata
            fr = None
            try: fr = str(r.candidates[0].finish_reason)
            except Exception: pass
            log(logpath, f"OK model={model} attempt={attempts} sec={dt:.2f}")
            return dict(text=r.text or "", output_tokens=getattr(u, "candidates_token_count", None) or 0,
                        thought_tokens=getattr(u, "thoughts_token_count", None) or 0,
                        prompt_tokens=getattr(u, "prompt_token_count", None) or 0,
                        seconds=round(dt, 3), finish_reason=fr, attempts=attempts, n429=n429, error=None)
        except Exception as e:
            msg = str(e)
            is429 = "429" in msg or "RESOURCE_EXHAUSTED" in msg
            is5 = any(c in msg for c in ("500", "503", "504", "UNAVAILABLE"))
            n429 += is429
            log(logpath, f"ERR model={model} attempt={attempts} kind={'429' if is429 else '5xx' if is5 else 'other'} {msg[:120].replace(chr(10), ' ')}")
            if not (is429 or is5):
                return dict(EMPTY, attempts=attempts, n429=n429, error=msg[:200])
            time.sleep(min(90, 5 * 2 ** i) + random.random() * 3)
    return dict(EMPTY, attempts=attempts, n429=n429, error="gave up after retries")
