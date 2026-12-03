"""Step 1. For ended, public, winners-announced Devpost hackathons with 300+ registrants, read every project-gallery page
(public HTML, no key) and save id, url, winner flag per project. Output: data/gallery.json (local only).
Run: python3 fetch_galleries.py"""
import json, re, subprocess, time
H = [h for h in json.load(open("data/hackathons.json"))
     if h["winners_announced"] and not h["invite_only"] and h["registrations_count"] >= 300]
def get(u):
    return subprocess.run(["curl", "-s", "-L", "-A", "Mozilla/5.0", u], capture_output=True, text=True).stdout
rows = []
for h in H:
    seen = set(); p = 1
    while p <= 40:
        s = get(f"{h['submission_gallery_url']}?page={p}")
        items = re.split(r'<div class="[^"]*gallery-item[^"]*" data-software-id="', s)[1:]
        new = 0
        for it in items:
            sid = it.split('"')[0]
            if sid in seen: continue
            seen.add(sid); new += 1
            url = re.search(r'href="(https://devpost.com/software/[^"]+)"', it).group(1)
            rows.append({"hackathon": h["id"], "sid": sid, "url": url, "winner": 'class="winner"' in it})
        if new == 0: break
        p += 1; time.sleep(0.4)
    print(h["id"], h["registrations_count"], len(seen), sum(1 for r in rows if r["hackathon"] == h["id"] and r["winner"]), flush=True)
json.dump(rows, open("data/gallery.json", "w"))
print("projects", len(rows), "winners", sum(r["winner"] for r in rows))
