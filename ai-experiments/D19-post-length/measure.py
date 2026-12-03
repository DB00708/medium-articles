"""Shared counting rules (used by analyze.py and try_it.py). Standard library only."""
import re
FENCE = re.compile(r"^(```|~~~).*?^\1[^\n]*$", re.S | re.M)
def clean(md):
    md = FENCE.sub("", md.replace("\r\n", "\n"))
    md = re.sub(r"\{%.*?%\}", "", md, flags=re.S)           # Dev.to embed tags
    md = re.sub(r"<[^>]+>", "", md)                          # html
    md = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", md)             # images
    md = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", md)         # links keep their text
    md = re.sub(r"https?://\S+", "", md)
    return md
def words(s): return re.findall(r"[A-Za-z0-9][A-Za-z0-9'’_-]*", s)
def measure(md):
    """Return dict: words (prose, code blocks excluded), paragraphs (list of word counts), headings, images, has_code."""
    c = clean(md)
    paras, heads = [], 0
    for blk in re.split(r"\n\s*\n", c):
        b = blk.strip()
        if not b: continue
        if b.startswith("#"): heads += 1; continue
        if re.match(r"^([-*+]|\d+[.)])\s", b) or b.startswith(">") or b.startswith("|") or b.startswith("---"): continue
        n = len(words(b))
        if n: paras.append(n)
    allw = len(words(c))
    return {"words": allw, "paragraphs": paras, "headings": heads,
            "images": len(re.findall(r"!\[[^\]]*\]\(", md)), "has_code": bool(FENCE.search(md.replace("\r\n", "\n")))}
