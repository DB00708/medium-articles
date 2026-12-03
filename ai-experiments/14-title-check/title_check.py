"""title_check.py: a checklist for a Medium title, compared with 47 popular AI posts.

Usage:
    python3 -I title_check.py "your title here"
    python3 -I title_check.py            # no title: runs the built-in synthetic demo titles

Stdlib only, offline. It does NOT predict claps. It flags 6 simple features of your
title and shows the median claps of the 47 study articles (of 48, one hides its count) with the same feature.
The study file holds features only (category, claps, length, six yes/no flags): no titles, no authors.
"""
import json, os, re, statistics as st, sys

HERE = os.path.dirname(os.path.abspath(__file__))

# Edit these two lists to taste. They are a heuristic, not a truth.
RIVALS = ["claude", "chatgpt", "gpt", "openai", "anthropic", "gemini", "google", "llama",
          "mistral", "deepseek", "nvidia", "apple", "meta", "karpathy", "oracle", "vllm",
          "sglang", "copilot", "cursor", "grok"]
LAUNCH = ["just released", "just launched", "launched", "released", "ships", "announced",
          "announces", "just ended", "just broke", "just triggered", "introducing"]
LONG_AT = 70      # characters; Medium's own title limit is a different thing
SHORT_AT = 45

DEMO_TITLES = [   # synthetic, written for this demo
    "A Guide to Titles",
    "I Tried 7 Ways to Cache a Prompt. Only 2 Worked.",
    "Why Is Your Gemini Bill Higher Than Last Month? A Long Look at Every Possible Cause and Fix",
    "Claude Just Released a New Model. Here Is What Changes.",
]

def claps(v):
    if v is None: return None
    if isinstance(v, (int, float)): return int(v)
    m = re.fullmatch(r"([\d.]+)\s*K", str(v).strip(), re.I)
    return int(round(float(m.group(1)) * 1000)) if m else int(v)

def flags(t):
    low = t.lower()
    words = re.findall(r"[a-z']+", low)
    f = {}
    f["short title (<=%d chars)" % SHORT_AT] = len(t) <= SHORT_AT
    f["long title (>%d chars)" % LONG_AT] = len(t) > LONG_AT
    f["has a number"] = bool(re.search(r"\d", t))
    f["you / I / my"] = any(w in ("i", "i'm", "i've", "i'll", "my", "me", "you", "your", "you're", "you've", "you'll") for w in words) \
        or any(w in t for w in ("I’m", "I’ve", "I’ll", "You’re", "You’ve"))
    f["named rival or launch"] = any(re.search(r"\b" + re.escape(r) + r"\b", low) for r in RIVALS + LAUNCH)
    f["question mark"] = "?" in t
    return f

def med(xs):
    return "-" if not xs else "%d" % int(st.median(xs) + 0.5)   # round half up

def main():
    data = json.load(open(os.path.join(HERE, "winners_features.json"), encoding="utf8"))
    data = [d for d in data if d["claps"] is not None]
    allc = [d["claps"] for d in data]
    print("Study: %d articles with a clap count (of 48). Overall median claps: %d" % (len(data), int(st.median(allc) + 0.5)))
    print("Median title length in the study: %d characters\n" % int(st.median(d["chars"] for d in data) + 0.5))
    fl = [(d["flags"], d["claps"]) for d in data]
    names = list(fl[0][0].keys())
    print("%-28s %6s %9s   %6s %9s" % ("flag", "n_with", "median", "n_w/o", "median"))
    for k in names:
        w = [c for f, c in fl if f[k]]; wo = [c for f, c in fl if not f[k]]
        print("%-28s %6d %9s   %6d %9s" % (k, len(w), med(w), len(wo), med(wo)))
    cats = {}
    for d in data:
        cats.setdefault(d["category"], []).append(d["claps"])
    print("\nMedian claps by topic group (the groups differ a lot, which muddies every flag above):")
    for k, v in cats.items():
        print("  %-34s n=%2d  median %6d" % (k, len(v), int(st.median(v) + 0.5)))
    print("\nSame flags inside each topic group (shown only where both sides have n >= 3):")
    for g in cats:
        gl = [(d["flags"], d["claps"]) for d in data if d["category"] == g]
        for k in names:
            w = [c for f, c in gl if f[k]]; wo = [c for f, c in gl if not f[k]]
            if len(w) >= 3 and len(wo) >= 3:
                print("  %-32s %-26s with n=%2d med %6s | without n=%2d med %6s" % (g[:32], k, len(w), med(w), len(wo), med(wo)))
    if "--csv" in sys.argv:
        sys.argv.remove("--csv")
        print("\nflag,n_with,median_with,n_without,median_without")
        for k in names:
            w = [c for f, c in fl if f[k]]; wo = [c for f, c in fl if not f[k]]
            print("%s,%d,%s,%d,%s" % (k, len(w), med(w), len(wo), med(wo)))
        return
    titles = [a for a in sys.argv[1:]] or DEMO_TITLES
    for t in titles:
        f = flags(t)
        print("\nTitle: %s\nLength: %d characters" % (t, len(t)))
        for k in names:
            print("  [%s] %s" % ("x" if f[k] else " ", k))
        print("  flags set: %d of %d" % (sum(f.values()), len(f)))
    print("""
What this cannot know:
- It cannot predict claps or views. It checks features, not quality or topic.
- The 48 articles were hand-picked because they were popular (survivorship):
  there are no flat titles in the list to compare with.
- Flags overlap, and n is small. A median on n under 10 is a guess.
- Claps came from one visit in Dec 2026. Reach, publication and author fame are not in it.
- The rival/launch word list is mine. Editing RIVALS and LAUNCH changes the flags on your title only.""")

if __name__ == "__main__":
    main()
