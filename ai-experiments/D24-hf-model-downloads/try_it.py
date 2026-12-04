"""Where does your Hugging Face model sit? Python 3.9+ and curl, public API, no login.
Run: python3 -I try_it.py owner/model-name [more ids]      (edit the ids to your own models)"""
import json, subprocess, sys
CUTS = [(3_831_491, "top 100"), (346_861, "ranks 101 to 1,000"), (82_056, "ranks 1,001 to 3,000")]   # 30-day downloads at ranks 100, 1000, 3000 on 3 Dec 2026
def get(url):
    out = subprocess.run(["curl", "-sL", "-m", "30", "-w", "\n%{http_code}", url], capture_output=True, text=True).stdout
    body, code = out.rsplit("\n", 1)
    return json.loads(body) if code == "200" else None
for mid in sys.argv[1:] or ["openai-community/gpt2", "sentence-transformers/all-MiniLM-L6-v2"]:
    m = get("https://huggingface.co/api/models/" + mid)
    if not m:
        print(f"{mid}: not found"); continue
    owner = mid.split("/")[0]
    kind = "organization" if get(f"https://huggingface.co/api/organizations/{owner}/overview") else "personal account"
    builds_on = any(t.split(":")[1] in ("finetune", "quantized", "adapter", "merge") for t in m["tags"] if t.startswith("base_model:") and t.count(":") >= 2)
    band = next((name for floor, name in CUTS if m["downloads"] >= floor), "below the top 3,000 of 3 Dec")
    print(f"{mid} | {kind:16} | builds on another: {str(builds_on):5} | 30-day downloads: {m['downloads']:>11,} | {band}")
