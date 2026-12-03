"""Count tokens for every sentence x language with Gemini countTokens (2 models) and tiktoken o200k_base.
Needs GEMINI_API_KEY in the environment (never printed or saved). Only the sentence text is sent: no system prompt.
Usage: python3 count_tokens.py  -> results/token_counts.jsonl"""
import json, os, sys, time
from google import genai
MODELS = ["gemini-2.5-flash-lite", "gemini-2.5-flash"]
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
try:
    import tiktoken
    enc = tiktoken.get_encoding("o200k_base")
except Exception as e:  # vocabulary download or install failed
    enc = None
    print("tiktoken skipped:", type(e).__name__)

def gemini_count(model, text):
    for attempt in range(7):
        try:
            return client.models.count_tokens(model=model, contents=text).total_tokens
        except Exception as e:
            if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e) or "503" in str(e):
                time.sleep(min(60, 2 ** attempt)); continue
            raise
    raise RuntimeError("count_tokens failed after retries")

rows = [json.loads(l) for l in open("data/sentences.jsonl", encoding="utf8")]
os.makedirs("results", exist_ok=True)
n = 0
with open("results/token_counts.jsonl", "w", encoding="utf8") as out:
    for r in rows:
        for lang, t in r["texts"].items():
            text = t["text"]
            base = {"id": r["id"], "set": r["set"], "lang": lang, "chars": len(text), "words": len(text.split())}
            for m in MODELS:
                out.write(json.dumps({**base, "tokenizer": m, "tokens": gemini_count(m, text)}) + "\n"); n += 1
            if enc:
                out.write(json.dumps({**base, "tokenizer": "tiktoken-o200k_base", "tokens": len(enc.encode(text))}) + "\n"); n += 1
        print(r["id"], flush=True)
print("rows", n)
