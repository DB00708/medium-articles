"""Check the first 150 words of your draft. Python 3.8+, standard library only, no internet.
Run: python3 -I opening_check.py my_draft.md"""
import re, sys
REF = {  # % of posts with the feature: typical, popular (25+ reactions). From the Dev.to #ai count.
    "asks a question":              (13.8, 29.8),
    "has a heading (a # line)":     (75.0, 54.2),
    "first sentence <= 15 words":   (46.4, 60.1),
    "says you or your":             (56.6, 67.6),
    "first sentence starts I or My": (9.2, 16.8),
}
md = re.sub(r"^---\n.*?\n---\n", "", open(sys.argv[1]).read().replace("\r\n", "\n"), flags=re.S)
words = lambda t: re.findall(r"[A-Za-z0-9][A-Za-z0-9'’\-\.,%:/+?!]*", re.sub(r"\[([^\]]+)\]\([^)]*\)|https?://\S+|[`*_>#|~]", r"\1", t))
zone, text, n, code = [], [], 0, False
for block in re.split(r"\n\s*\n", md):               # blank-line blocks; code fences are skipped
    if block.count("```") % 2: code = not code
    if code or block.strip().startswith("```"): continue
    zone.append(block.strip())
    if not block.lstrip().startswith("#") and not re.fullmatch(r"!\[[^\]]*\]\([^)]*\)", block.strip()):   # headings and image lines are not words
        text += words(block); n += len(words(block))
    if n >= 150: break
prose = [b for b in zone if not b.startswith("#") and not re.fullmatch(r"!\[[^\]]*\]\([^)]*\)", b)]
p0 = re.sub(r"\s+", " ", prose[0]) if prose else ""
first = (re.match(r"(.+?[.!?])(?:\s|$)", p0) or [p0, p0])[1]
got = {"asks a question": "?" in " ".join(text[:150]),
       "has a heading (a # line)": any(b.startswith("#") for b in zone),
       "first sentence <= 15 words": 0 < len(words(first)) <= 15,
       "says you or your": bool(re.search(r"\b(you|your|you're|you'll)\b", " ".join(text[:150]), re.I)),
       "first sentence starts I or My": bool(re.match(r"(I|I'm|I've|I'd|My)\b", first))}
print(f"opening: {min(n, 150)} words counted" + ("  (draft is shorter than 150 words)" if n < 150 else ""))
print(f"{'':32}{'yours':>6}{'typical':>9}{'popular':>9}")
for k, (t, p) in REF.items():
    print(f"{k:32}{'yes' if got[k] else 'no':>6}{t:>8.0f}%{p:>8.0f}%")
