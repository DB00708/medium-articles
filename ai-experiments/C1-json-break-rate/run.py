"""C1 runner (resumable): 4 models x 15 prompts = 60 calls. python3 -I run.py [--budget N]"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from genlib import generate
from prompts import P
from classify import classify
HERE = os.path.dirname(os.path.abspath(__file__))
ROWS, LOG = os.path.join(HERE,"results","rows.jsonl"), os.path.join(HERE,"results","run.log")
MODELS = ["gemini-2.5-flash-lite","gemini-3.5-flash-lite","gemini-3.6-flash","gemini-3.8-flash"]
BUDGET = int(sys.argv[sys.argv.index("--budget")+1]) if "--budget" in sys.argv else 60
done = set()
if os.path.exists(ROWS):
    for l in open(ROWS):
        r = json.loads(l)
        if not r["error"]: done.add((r["prompt_id"], r["model"]))
calls = 0
# interleave models so a slow minute hits every model alike
plan = [(p, m) for p in P for m in MODELS]
for p, m in plan:
    if (p["id"], m) in done: continue
    if calls >= BUDGET: print("budget reached"); break
    res = generate(m, p["prompt"], LOG)   # default temperature and thinking: what an API user gets with no settings
    calls += res["attempts"]
    kind, obj = classify(res["text"]) if res["text"] else ("broken", None)
    content_ok = False
    if obj is not None and isinstance(obj, dict):
        try: content_ok = bool(p["check"](obj))
        except Exception: content_ok = False
    row = dict(prompt_id=p["id"], group=p["group"], model=m, kind=kind, content_ok=content_ok,
               **{k: res[k] for k in ("output_tokens","thought_tokens","prompt_tokens","seconds","finish_reason","attempts","n429","error")}, text=res["text"])
    open(ROWS, "a").write(json.dumps(row, ensure_ascii=False) + "\n")
    time.sleep(2.0)
print("attempts this session:", calls)
