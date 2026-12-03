"""Where does my count sit? Python 3, standard library only, no internet.
Run:  python3 -I where_am_i.py devto 3        (a Dev.to post with 3 reactions)
      python3 -I where_am_i.py showhn 12      (a Show HN post with 12 points)"""
import sys

# Posts that reached AT LEAST this many, copied from the month's counts: (label, unit, total posts, {bar: posts}, the biggest pile).
BARS = {
    "devto":  ("Dev.to reactions, 16,749 posts in 8 tags, 14+ days old", "reactions", 16749, {1: 2563, 2: 770, 5: 384, 10: 89, 20: 31}, "85 in 100 posts got no reaction at all"),
    "showhn": ("Show HN points, 6,842 posts, 14+ days old", "points", 6842, {2: 3931, 5: 994, 10: 467, 50: 186}, "85 in 100 posts got 4 points or fewer"),
}
if len(sys.argv) != 3 or sys.argv[1] not in BARS or not sys.argv[2].isdigit():
    sys.exit("usage: python3 -I where_am_i.py devto|showhn COUNT")
name, unit, total, bars, pile = BARS[sys.argv[1]]
n, steps = int(sys.argv[2]), sorted(bars)
pct = lambda k: f"{100 * bars[k] / total:.1f}" if bars[k] / total >= 0.01 else f"{100 * bars[k] / total:.2f}"
one_in = lambda k: round(total / bars[k])
word = lambda k: f"{k} {unit[:-1] if k == 1 else unit}"
print(name)
low = [k for k in steps if k <= n]
up = [k for k in steps if k > n]
if not low:
    print(f"{word(n)}: below the lowest bar ({steps[0]}). You are in the biggest pile: {pile}.")
else:
    k = low[-1]
    msg = f"{word(n)}: at least {k} was reached by {pct(k)}% of posts (1 in {one_in(k)})"
    if up:
        msg += f"; at least {up[0]} by only {pct(up[0])}% (1 in {one_in(up[0])})"
    print(msg + ".")
print("Cannot know: your audience size, or why a post did well.")
