"""Fetch Stack Overflow questions created on 4 fixed days of June 2024 (keyless public API)."""
import json, subprocess, time, datetime, sys
DAYS = ["2024-06-03", "2024-06-10", "2024-06-17", "2024-06-24"]
PAGES = 8
def ts(d, end=False):
    t = datetime.datetime.strptime(d, "%Y-%m-%d").replace(tzinfo=datetime.timezone.utc)
    return int(t.timestamp()) + (86399 if end else 0)
rows = []
for d in DAYS:
    for p in range(1, PAGES + 1):
        url = ("https://api.stackexchange.com/2.3/questions?pagesize=100&order=asc&sort=creation&site=stackoverflow"
               f"&filter=withbody&fromdate={ts(d)}&todate={ts(d, True)}&page={p}")
        out = subprocess.run(["curl", "-s", "--compressed", url], capture_output=True, text=True).stdout
        j = json.loads(out)
        while "items" not in j:
            print("throttled, waiting 40s", j.get("error_name"), flush=True)
            time.sleep(40)
            out = subprocess.run(["curl", "-s", "--compressed", url], capture_output=True, text=True).stdout
            j = json.loads(out)
        for q in j["items"]:
            rows.append({"id": q["question_id"], "day": d, "score": q["score"], "title": q["title"],
                         "body": q["body"], "tags": len(q["tags"]), "answers": q["answer_count"],
                         "created": q["creation_date"]})
        print(d, p, len(j["items"]), "quota", j.get("quota_remaining"), "more", j.get("has_more"), flush=True)
        if not j.get("has_more"): break
        time.sleep(max(2, j.get('backoff', 0) + 1))
seen = {}
for r in rows: seen[r["id"]] = r
json.dump(list(seen.values()), open("data/questions.json", "w"))
print("saved", len(seen), "fetched", datetime.datetime.now(datetime.timezone.utc).isoformat())
