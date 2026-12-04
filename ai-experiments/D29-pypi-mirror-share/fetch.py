"""D29 fetch: daily PyPI downloads with and without mirrors, plus the OS split, for a seeded sample of packages.
Run: python3 -I fetch.py   (needs curl; no key; about 8 minutes because pypistats allows 60 calls a minute)
Sample: 50 packages at random from each of 4 rank tiers of the public top-15000 list (ranked by last-30-day downloads).
Writes data/raw_<n>.json (local only, git-ignored) and data/sample.json."""
import json, os, random, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "data"); os.makedirs(D, exist_ok=True)
TOP = "https://hugovk.github.io/top-pypi-packages/top-pypi-packages.min.json"
TIERS = [("1-100", 0, 100), ("101-1000", 100, 1000), ("1001-5000", 1000, 5000), ("5001-15000", 5000, 15000)]
PER = 50
def get(url):
    for _ in range(8):
        out = subprocess.run(["curl", "-sL", "-m", "30", url], capture_output=True, text=True).stdout
        try:
            j = json.loads(out)
            time.sleep(1.1); return j
        except ValueError:
            time.sleep(15)
    return None
top = get(TOP); rows = top["rows"]
rng = random.Random(29)
sample = []
for name, a, b in TIERS:
    for i in rng.sample(range(a, b), PER):
        sample.append({"tier": name, "rank": i + 1, "pkg": rows[i]["project"], "d30": rows[i]["download_count"]})
json.dump({"list_updated": top["last_update"], "sample": sample}, open(os.path.join(D, "sample.json"), "w"))
for n, s in enumerate(sample):
    f = os.path.join(D, f"raw_{n}.json")
    if os.path.exists(f): continue
    o = get(f"https://pypistats.org/api/packages/{s['pkg']}/overall")
    y = get(f"https://pypistats.org/api/packages/{s['pkg']}/system")
    if not o or not y or "data" not in o or "data" not in y:
        print("skip", n, flush=True); continue
    json.dump({"meta": s, "overall": o["data"], "system": y["data"]}, open(f, "w"))
    print(n, s["tier"], len(o["data"]), flush=True)
