"""group_adjusted.py: compare each post with its own topic group, not with all 47.

Run:  python3 -I group_adjusted.py      (needs winners_features.json in the same folder)
For every post: claps divided by the median claps of its own topic group.
A value of 1.00 means "typical for its group". Then the median of that value is taken
for posts with a number in the title and for posts without one.
"""
import json, os, statistics as st
here = os.path.dirname(os.path.abspath(__file__))
rows = [d for d in json.load(open(os.path.join(here, "winners_features.json"), encoding="utf8")) if d["claps"] is not None]
group_median = {}
for g in {d["category"] for d in rows}:
    group_median[g] = st.median(d["claps"] for d in rows if d["category"] == g)
def ratio(has_number):
    return st.median(d["claps"] / group_median[d["category"]] for d in rows if d["flags"]["has a number"] == has_number)
with_n = st.median(d["claps"] for d in rows if d["flags"]["has a number"])
without_n = st.median(d["claps"] for d in rows if not d["flags"]["has a number"])
print("median of claps / own-group median, with a number: %.2f" % ratio(True))
print("median of claps / own-group median, no number:     %.2f" % ratio(False))
print("gap before adjusting: %d%% fewer claps with a number" % round(100 * (1 - with_n / without_n)))
print("gap after adjusting:  %d%% lower with a number" % round(100 * (1 - ratio(True) / ratio(False))))
