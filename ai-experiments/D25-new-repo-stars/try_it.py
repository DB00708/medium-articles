"""Where does your new repo stand? Public GitHub search, no login, needs only Python and curl.
Run: python3 -I try_it.py <topic> <created-from> <created-to> <your-stars>
e.g. python3 -I try_it.py llm 2026-10-01 2026-10-07 10
It counts repos with that topic created in that window (forks left out), and how many have at least your stars.
Keyless search allows 10 calls a minute; this makes 2."""
import json, subprocess, sys
topic, a, b, mine = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
def n(extra=""):
    q = f"topic:{topic} created:{a}..{b} fork:false{extra}"
    out = subprocess.run(["curl", "-s", "-G", "https://api.github.com/search/repositories", "--data-urlencode", "q=" + q, "-d", "per_page=1"], capture_output=True, text=True).stdout
    return json.loads(out)["total_count"]
total, ahead = n(), n(f" stars:>={mine}")
print(f"{total} new '{topic}' repos created {a} to {b}")
print(f"{ahead} of them ({100 * ahead / total:.1f}%) have at least {mine} stars, so about {100 - 100 * ahead / total:.0f}% have fewer")
