"""D24 fetch: the most-downloaded Hugging Face models (30-day downloads), then who owns them. Public API, no login.
Run:  python3 -I fetch.py 3000      (3,000 models = 3 pages of 1,000; then one overview call per owner)
Writes data/models.json and data/owners.json (kept local, not published)."""
import json, os, re, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
N = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
def get(url):
    hp = os.path.join(HERE, "data", "_h.txt")
    out = subprocess.run(["curl", "-sL", "-m", "60", "-D", hp, "-w", "\n%{http_code}", url], capture_output=True, text=True).stdout
    body, code = out.rsplit("\n", 1)
    return int(code), open(hp).read(), body
mp = os.path.join(HERE, "data", "models.json")
if os.path.exists(mp):                                  # models already saved: only resolve owners again
    keep = json.load(open(mp))
else:
    models, url = [], "https://huggingface.co/api/models?sort=downloads&direction=-1&limit=1000"
    while url and len(models) < N:
        for _ in range(3):
            code, head, body = get(url)
            if code == 200: break
            time.sleep(3)
        if code != 200: sys.exit("HTTP %s" % code)
        models += json.loads(body)
        m = re.search(r'<([^>]+)>; rel="next"', head, re.I); url = m.group(1) if m else None
        print(len(models), "models")
    keep = [{"id": x["id"], "downloads": x["downloads"], "likes": x["likes"], "createdAt": x.get("createdAt"),
             "pipeline_tag": x.get("pipeline_tag"), "tags": [t for t in x.get("tags", []) if t.startswith("base_model:")]} for x in models[:N]]
    json.dump(keep, open(mp, "w"))
op = os.path.join(HERE, "data", "owners.json")
owners = json.load(open(op)) if os.path.exists(op) else {}
def ask(url):
    for _ in range(8):                                  # the API answers 429 when asked too fast: wait and retry
        code, _, body = get(url)
        if code != 429: return code, body
        time.sleep(15)
    return 429, ""
for o in sorted({x["id"].split("/")[0] for x in keep if "/" in x["id"]}):
    if o in owners and owners[o]["type"] != "unknown": continue
    code, body = ask("https://huggingface.co/api/organizations/%s/overview" % o)
    if code == 200:
        j = json.loads(body); owners[o] = {"type": "org", "numUsers": j.get("numUsers"), "numModels": j.get("numModels")}
    else:
        code2, body2 = ask("https://huggingface.co/api/users/%s/overview" % o)
        if code2 == 200:
            j = json.loads(body2); owners[o] = {"type": "user", "numModels": j.get("numModels")}
        else: owners[o] = {"type": "unknown", "codes": [code, code2]}
    time.sleep(0.4)
    json.dump(owners, open(op, "w"))
print(len(owners), "owners", {t: sum(1 for v in owners.values() if v["type"] == t) for t in ("org", "user", "unknown")})
