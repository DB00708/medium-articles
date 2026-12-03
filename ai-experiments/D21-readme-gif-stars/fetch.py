"""D21 fetch: public GitHub search API + README text through the authenticated gh CLI (read only, public data only, token never printed).
Writes data/ (local only, git-ignored). Usage: python3 -I fetch.py
Sample: topic:llm repos created Jun 2025 .. Mar 2026, stars >= 20, not fork/archived, name not 'awesome*';
per month, list sorted by 'updated' (not by stars), then 20 drawn at random (seed 21)."""
import json, os, random, subprocess, time
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data"); os.makedirs(D, exist_ok=True)
MONTHS = [("2025-06-01","2025-06-30"),("2025-07-01","2025-07-31"),("2025-08-01","2025-08-31"),("2025-09-01","2025-09-30"),
          ("2025-10-01","2025-10-31"),("2025-11-01","2025-11-30"),("2025-12-01","2025-12-31"),("2026-01-01","2026-01-31"),
          ("2026-02-01","2026-02-28"),("2026-03-01","2026-03-31")]
PER_MONTH = 20
def gh(path, raw=False):
    cmd = ["gh","api",path] + (["-H","Accept: application/vnd.github.raw"] if raw else [])
    r = subprocess.run(cmd,capture_output=True,text=True,timeout=60)
    return r.stdout if r.returncode == 0 else ""
rng = random.Random(21); picked = []
for a, b in MONTHS:
    url = f"search/repositories?q=topic:llm+created:{a}..{b}+stars:>=20+fork:false+archived:false&sort=updated&order=desc&per_page=100"
    r = json.loads(gh(url)); items = [i for i in r["items"] if not i["name"].lower().startswith("awesome")]
    print(a, "total_count", r["total_count"], "got", len(items), flush=True)
    picked += rng.sample(items, min(PER_MONTH, len(items))); time.sleep(4)
rows = []
for i in picked:
    txt = gh(f"repos/{i['full_name']}/readme", raw=True); time.sleep(0.3)
    rows.append({"full_name":i["full_name"],"stars":i["stargazers_count"],"created_at":i["created_at"],"name":i["name"],
                 "language":i["language"],"readme":txt})
json.dump({"fetched":time.strftime("%Y-%m-%d"),"rows":rows}, open(os.path.join(D,"raw.json"),"w"))
print("repos", len(rows), "with readme", sum(1 for r in rows if r["readme"]))
