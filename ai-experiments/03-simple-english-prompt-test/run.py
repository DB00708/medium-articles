"""Experiment 03 runner. Resumable: rows already in results/rows.jsonl are skipped.
usage: python3 -I run.py [--budget N]"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from genlib import generate, log
from prompts import CHECKED, OPEN, VARIANTS, check
from readability import stats
HERE = os.path.dirname(os.path.abspath(__file__))
ROWS = os.path.join(HERE, "results", "rows.jsonl")
LOG = os.path.join(HERE, "results", "run.log")
MODELS = ["gemini-2.5-flash-lite", "gemini-2.5-flash"]
NOISE_IDS = ["c01", "c04", "c10", "o01", "o05"]   # variant A repeated: run 1 and 2 extra
BUDGET = int(sys.argv[sys.argv.index("--budget") + 1]) if "--budget" in sys.argv else 300
done = set()
if os.path.exists(ROWS):
    for l in open(ROWS):
        r = json.loads(l)
        if not r["error"]: done.add((r["prompt_id"], r["variant"], r["model"], r["run"]))
jobs = []
allp = [(p[0], p[1]) for p in CHECKED] + list(OPEN)
for model in MODELS:
    for pid, q in allp:
        for v in "ABCD":
            jobs.append((pid, q, v, model, 0))
    for pid, q in allp:
        if pid in NOISE_IDS:
            for run in (1, 2):
                jobs.append((pid, q, "A", model, run))
calls = 0
for pid, q, v, model, run in jobs:
    if (pid, v, model, run) in done: continue
    if calls >= BUDGET: print("budget reached"); break
    res = generate(model, VARIANTS[v](q), LOG, thinking_budget=0)
    calls += res["attempts"]
    row = dict(prompt_id=pid, variant=v, model=model, run=run, thinking_budget=0, temperature=0, **{k: res[k] for k in ("output_tokens","thought_tokens","prompt_tokens","total_tokens","seconds","attempts","error")},
               text=res["text"], **stats(res["text"]), passed=check(pid, res["text"]) if res["text"] else (False if pid.startswith("c") else None))
    with open(ROWS, "a") as f: f.write(json.dumps(row, ensure_ascii=False) + "\n")
    time.sleep(2.0)
print("attempts this session:", calls)
