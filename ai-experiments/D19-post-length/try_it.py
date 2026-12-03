"""Reader tool: count your own post and see which row of the table it sits in. Needs only Python 3. Nothing is sent anywhere.
Usage: python3 -I try_it.py my_post.md        (plain text or markdown; fenced code blocks are not counted)
The table below is the middle half (25th to 75th percentile) of 150 Dev.to posts per row, from results/summary.json."""
import os, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from measure import measure
ROWS = [  # label, words p25, median, p75, paragraph words p25, median, p75
    ("typical new post (any reactions)", 387, 713, 1296, 24.0, 34.5, 48.5),
    ("3 to 9 reactions", 654, 934, 1397, 16.6, 25.0, 35.4),
    ("10 to 24 reactions", 663, 1085, 1622, 19.0, 26.5, 37.5),
    ("25 to 99 reactions", 605, 1004, 1552, 14.0, 25.0, 34.4),
    ("100 or more reactions", 693, 1110, 1980, 15.1, 24.0, 32.0)]
def main(path):
    m = measure(open(path, encoding="utf-8").read())
    pm = statistics.median(m["paragraphs"]) if m["paragraphs"] else 0
    print(f"your post: {m['words']} words in {len(m['paragraphs'])} paragraphs, median paragraph {pm:g} words")
    print(f"{'row':34} {'words (middle half)':>20} {'paragraph words':>17}")
    for name, a, b, c, pa, pb, pc in ROWS:
        print(f"{name:34} {a:>6}-{c:<6} (med {b:>4}) {pa:>6g}-{pc:<5g}")
    top = ROWS[-1]
    print("words vs 100+ row:", "inside the middle half" if top[1] <= m["words"] <= top[3] else ("shorter than most" if m["words"] < top[1] else "longer than most"))
    print("paragraphs vs 100+ row:", "inside the middle half" if top[4] <= pm <= top[6] else ("shorter than most" if pm < top[4] else "longer than most"))
if __name__ == "__main__": main(sys.argv[1])
