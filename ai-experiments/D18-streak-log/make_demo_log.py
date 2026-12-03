"""Writes demo_log.txt: a SYNTHETIC December 2026 posting log for a made-up writer. No real person, no real data.
Rule set (all hand-chosen): usual post at 18:30 IST; five days missed; five days with a second post at 21:05;
one post at 00:30 IST on 11 Dec (after midnight, so IST says 11th, UTC says 10th)."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
missed = {10, 15, 23, 24, 28}
doubles = {3, 12, 18, 26, 30}
lines = ["# synthetic demo log: one made-up writer, December 2026, times in IST (+05:30)"]
for day in range(1, 32):
    if day in missed:
        continue
    if day == 11:
        lines.append("2026-12-11T00:30:00+05:30")      # the only 11 Dec post is after midnight
        continue
    lines.append(f"2026-12-{day:02d}T18:30:00+05:30")
    if day in doubles:
        lines.append(f"2026-12-{day:02d}T21:05:00+05:30")
open(os.path.join(HERE, "demo_log.txt"), "w").write("\n".join(lines) + "\n")
print(len(lines) - 1, "posts written")
