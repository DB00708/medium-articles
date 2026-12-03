"""Experiment 04 runner (resumable). usage: python3 -I run.py [--budget N]"""
import json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from genlib import generate
from jobs import JOBS, NOISE_IDS
HERE = os.path.dirname(os.path.abspath(__file__))
ROWS, LOG = os.path.join(HERE,"results","rows.jsonl"), os.path.join(HERE,"results","run.log")
MODELS = ["gemini-2.5-flash-lite","gemini-3.5-flash-lite","gemini-3.6-flash","gemini-3.8-flash"]
BUDGET = int(sys.argv[sys.argv.index("--budget")+1]) if "--budget" in sys.argv else 200
done=set()
if os.path.exists(ROWS):
    for l in open(ROWS):
        r=json.loads(l)
        if not r["error"]: done.add((r["job_id"],r["model"],r["run"]))
plan=[(j,m,0) for m in MODELS for j in JOBS]+[(j,m,r) for m in MODELS for j in JOBS if j["id"] in NOISE_IDS for r in (1,2)]
calls=0
for j,m,run in plan:
    if (j["id"],m,run) in done: continue
    if calls>=BUDGET: print("budget reached"); break
    res=generate(m,j["prompt"],LOG,thinking_budget=None)   # model default thinking; thoughts counted from usage field
    calls+=res["attempts"]
    ok = bool(res["text"]) and bool(j["check"](res["text"]))
    row=dict(job_id=j["id"],kind=j["kind"],model=m,run=run,temperature=0,passed=ok,**{k:res[k] for k in ("output_tokens","thought_tokens","prompt_tokens","total_tokens","seconds","attempts","error")},text=res["text"])
    open(ROWS,"a").write(json.dumps(row,ensure_ascii=False)+"\n")
    time.sleep(2.0)
print("attempts this session:",calls)
