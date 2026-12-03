import re, statistics, sys
text = re.sub(r"```.*?```", "", open(sys.argv[1], encoding="utf-8").read(), flags=re.S)   # code blocks are not counted
words = lambda s: len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'’_-]*", s))
paras = [p for p in re.split(r"\n\s*\n", text) if p.strip() and not p.lstrip().startswith(("#", "-", "*", ">", "|"))]
print(words(text), "words in", len(paras), "paragraphs; median paragraph", statistics.median(words(p) for p in paras), "words")
