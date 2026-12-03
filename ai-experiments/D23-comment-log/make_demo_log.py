"""Writes demo_log.csv: SYNTHETIC comments (made up, seed 23). Model in simulate.py (MODEL).
Two styles, 'question' (true 12 per 1,000) and 'fact' (true 20 per 1,000), 20 comments each."""
import csv, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from simulate import make_comments, MODEL
import random
rng = random.Random(23)
rows = [("question", r) for r in make_comments(rng, 20, 12)] + [("fact", r) for r in make_comments(rng, 20, 20)]
rng.shuffle(rows)
with open("demo_log.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["date", "label", "impressions", "reactions", "replies"])
    for i, (lab, (imp, rx, rep)) in enumerate(rows):
        w.writerow([f"2026-12-{1 + i % 28:02d}", lab, imp, rx, rep])
print("wrote demo_log.csv", len(rows), "rows")
