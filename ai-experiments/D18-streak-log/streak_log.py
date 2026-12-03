"""Count your real posting streak. Python 3.9+, standard library only, no internet.
One timestamp per line (2026-12-09T18:30:00+05:30, or just 2026-12-09). Two posts on one date count as one day.
Run: python3 -I streak_log.py my_posts.txt [--tz Asia/Kolkata] [--start 2026-12-01 --end 2026-12-31]
On Windows, --tz also needs: pip install tzdata"""
import argparse
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

p = argparse.ArgumentParser()
p.add_argument("file")
p.add_argument("--tz")
p.add_argument("--start", type=date.fromisoformat)
p.add_argument("--end", type=date.fromisoformat)
a = p.parse_args()

posts, days = 0, set()
for line in open(a.file):
    s = line.strip()
    if not s or s.startswith("#"):
        continue
    d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    if a.tz and d.tzinfo:
        d = d.astimezone(ZoneInfo(a.tz))
    posts += 1
    days.add(d.date())

if not days:
    raise SystemExit("no timestamps found in the file")
start, end = a.start or min(days), a.end or max(days)
n = (end - start).days + 1
every = [start + timedelta(days=i) for i in range(n)]
runs, run = [], []
for d in every:
    if d in days:
        run.append(d)
    elif run:
        runs.append(run); run = []
if run:
    runs.append(run)
if not runs:
    raise SystemExit("no timestamps in the window")
best = max(runs, key=len)
missed = [d for d in every if d not in days]
print(f"window: {start} to {end} ({n} days), timezone {a.tz or 'as written'}")
print(f"posts: {posts}    days with a post: {n - len(missed)} of {n} ({round(100 * (n - len(missed)) / n)}%)")
day_s = lambda k: f"{k} day" + ("" if k == 1 else "s")
print(f"longest streak: {day_s(len(best))} ({best[0]} to {best[-1]})")
print(f"current streak: {day_s(len(runs[-1]) if runs[-1][-1] == end else 0)}")
print(f"missed days: {len(missed)}  " + ", ".join(f"{m:%b} {m.day}" for m in missed))
print("posted every day:", "yes" if not missed else f"no, {day_s(len(missed))} missed")
