"""D21 try_it: 100 public repos tagged 'llm', all created in one month (March 2026), 20+ stars, most recently updated, README has a GIF or not, median stars each side.
Needs only Python and curl. One search call (unauthenticated limit is 10 a minute), README text from raw.githubusercontent.com."""
import json, re, statistics, subprocess
def curl(u): return subprocess.run(["curl", "-s", "-L", "--max-time", "30", u], capture_output=True, text=True).stdout
q = "https://api.github.com/search/repositories?q=topic:llm+created:2026-03-01..2026-03-31+stars:%3E%3D20+fork:false+archived:false&sort=updated&order=desc&per_page=100"
items = json.loads(curl(q))["items"]
gif, no = [], []
for i in items:
    t = curl(f"https://raw.githubusercontent.com/{i['full_name']}/{i['default_branch']}/README.md")
    (gif if re.search(r"\.gif\b", t, re.I) else no).append(i["stargazers_count"])
for name, g in (("GIF in README", gif), ("no GIF", no)):
    print(f"{name:14} repos={len(g):2}  median stars={statistics.median(g) if g else '-'}")
