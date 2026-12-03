"""D25 fetch: count new public GitHub repos by star threshold, per weekly cohort. Read-only GitHub search API.
Run: python3 -I fetch.py   (needs the gh CLI logged in, or set USE_CURL=1 for the keyless slower path; about 5 minutes)
Writes results/counts.json: only counts, no repo names, no URLs."""
import datetime as dt, json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
TOPICS = ["llm", "ai"]
WEEKS = [("2026-10-01", "2026-10-07"), ("2026-10-08", "2026-10-14"), ("2026-10-15", "2026-10-21"), ("2026-10-22", "2026-10-28")]
LADDER = [1, 2, 3, 5, 10, 20, 50, 100, 200, 500, 1000]
FETCHED = dt.date.today().isoformat()
def count(q):
    for _ in range(6):
        if os.environ.get("USE_CURL"):
            out = subprocess.run(["curl", "-s", "-G", "https://api.github.com/search/repositories", "--data-urlencode", "q=" + q, "-d", "per_page=1"], capture_output=True, text=True).stdout
        else:
            out = subprocess.run(["gh", "api", "-X", "GET", "search/repositories", "-f", "q=" + q, "-f", "per_page=1"], capture_output=True, text=True).stdout
        try:
            j = json.loads(out)
            if "total_count" in j:
                time.sleep(2.2)
                return j["total_count"], j["incomplete_results"]
        except ValueError:
            pass
        time.sleep(20)
    sys.exit("search failed: " + q)
res = {"fetched": FETCHED, "ladder": LADDER, "cohorts": []}
for t in TOPICS:
    for a, b in WEEKS:
        base = f"topic:{t} created:{a}..{b} fork:false"
        tot, inc = count(base)
        row = {"topic": t, "from": a, "to": b, "total": tot, "incomplete": inc, "at_least": {}}
        for n in LADDER:
            c, i = count(base + f" stars:>={n}")
            row["at_least"][str(n)] = c; row["incomplete"] = row["incomplete"] or i
        res["cohorts"].append(row); print(t, a, tot, row["at_least"], flush=True)
os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
json.dump(res, open(os.path.join(HERE, "results", "counts.json"), "w"), indent=1)
