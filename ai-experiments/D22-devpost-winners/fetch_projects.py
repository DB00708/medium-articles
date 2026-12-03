"""Step 2. Match each winner with a random non-winner from the SAME hackathon (seed 22), open both public project pages
and record what the first screen shows. No usernames or URLs are saved in results; data/projects.json is local only.
Run: python3 fetch_projects.py"""
import json, random, re, subprocess, time
random.seed(22)
G = json.load(open("data/gallery.json"))
CAP = 8                                    # at most 8 winners per hackathon, so no single event dominates
by = {}
for r in G: by.setdefault(r["hackathon"], []).append(r)
sample = []
for hid, rs in by.items():
    w = [r for r in rs if r["winner"]]; n = [r for r in rs if not r["winner"]]
    random.shuffle(w); random.shuffle(n)
    k = min(CAP, len(w), len(n))
    sample += w[:k] + n[:k]
print("sample", len(sample), "winners", sum(r["winner"] for r in sample), flush=True)
def get(u):
    return subprocess.run(["curl", "-s", "-L", "-A", "Mozilla/5.0", u], capture_output=True, text=True).stdout
def feat(s):
    i = s.find('id="app-title"'); j = s.find('id="app-details"')
    head = s[i:j]
    tag = re.search(r'<p class="large">\s*(.*?)\s*</p>', head, re.S)
    tag = re.sub(r"<[^>]+>", "", tag.group(1)).strip() if tag else ""
    g = s.find('<div id="gallery">')
    media = "none"; n_img = 0; n_vid = 0
    if g >= 0:
        e = s.find('</ul>', g); gal = s[g:e]
        slides = re.split(r"<li[ >]", gal)[1:]
        n_vid = sum(1 for x in slides if "<iframe" in x); n_img = sum(1 for x in slides if "<iframe" not in x and "<img" in x)
        if slides: media = "video" if "<iframe" in slides[0] else "image"
    story = s[j:]
    kw = re.search(r'"keywords": \[(.*?)\]', s, re.S); built = len(re.findall(r'"[^"]+"', kw.group(1))) if kw else 0
    body = re.sub(r"<[^>]+>", " ", story[:story.find('id="app-details-right"')] if 'id="app-details-right"' in story else story)
    return {"tagline_words": len(tag.split()), "tagline_digit": bool(re.search(r"\d", tag)), "media_first": media,
            "n_images": n_img, "n_videos": n_vid, "built_with": built, "story_words": len(body.split()),
            "authors": len(re.findall(r'"@type": "Person"', s))}
out = []
for r in sample:
    s = get(r["url"])
    if 'id="app-title"' not in s: continue
    f = feat(s); f.update({"hackathon": r["hackathon"], "winner": r["winner"]}); out.append(f); time.sleep(0.5)
    if len(out) % 20 == 0: print(len(out), flush=True); json.dump(out, open("data/projects.json", "w"))
json.dump(out, open("data/projects.json", "w")); print("done", len(out))
