"""Fetch Kaggle's public dataset list (no key, no login) into data/*.jsonl.
Two lists: 'votes' (most-voted, 500 pages x 20 = 10,000 reachable) and 'published' (newest 10,000).
Only fields used in the analysis are kept. Raw rows stay local (data/ is git-ignored)."""
import json, subprocess, sys, time, pathlib, datetime
OUT = pathlib.Path(__file__).parent / "data"
KEEP = ["id","title","subtitle","totalBytes","lastUpdated","downloadCount","viewCount","voteCount",
        "kernelCount","topicCount","usabilityRating","licenseName","currentVersionNumber","isFeatured"]
def page(sort, p):
    url = f"https://www.kaggle.com/api/v1/datasets/list?sortBy={sort}&pageSize=20&page={p}"
    for _ in range(4):
        r = subprocess.run(["curl","-s","--max-time","30",url],capture_output=True,text=True)
        try: return json.loads(r.stdout)
        except Exception: time.sleep(2)
    return None
for sort in sys.argv[1:]:
    rows = []
    for p in range(1, 501):
        d = page(sort, p)
        if not d: print("stop at", sort, p); break
        for x in d:
            r = {k: x.get(k) for k in KEEP}
            r["tags"] = [t["name"] for t in x.get("tags", [])]
            r["rank"] = len(rows) + 1
            rows.append(r)
        time.sleep(0.15)
    with open(OUT / f"{sort}.jsonl", "w") as f:
        for r in rows: f.write(json.dumps(r) + "\n")
    print(sort, len(rows), "fetched", datetime.date.today())
