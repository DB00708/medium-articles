"""List ended Devpost hackathons with winners announced (public API, no key). Saves data/hackathons.json (local only)."""
import json, subprocess, time
out = []
for p in range(1, 61):
    u = f"https://devpost.com/api/hackathons?status[]=ended&order_by=recently-added&page={p}"
    r = subprocess.run(["curl", "-s", "-g", "-A", "Mozilla/5.0", u], capture_output=True, text=True).stdout
    try: d = json.loads(r)
    except Exception: break
    if not d["hackathons"]: break
    for h in d["hackathons"]:
        out.append({k: h.get(k) for k in ("id","title","url","submission_gallery_url","winners_announced","registrations_count","invite_only","submission_period_dates","prizes_counts","themes")})
    time.sleep(0.5)
json.dump(out, open("data/hackathons.json", "w"))
print(len(out), sum(1 for h in out if h["winners_announced"]))
