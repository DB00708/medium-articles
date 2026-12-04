"""Counting rules for the first 150 words of a post. Shared by analyze.py and the reader tool try_it.py.
Python 3.8+, standard library only."""
import re
N = 150
FENCE = re.compile(r"^(```|~~~)")
IMG = re.compile(r"!\[[^\]]*\]\([^)]*\)|<img\b", re.I)
LINK = re.compile(r"(?<!!)\[[^\]]+\]\([^)]+\)|https?://", re.I)
EMBED = re.compile(r"\{%.*?%\}", re.S)
def blocks(md):
    """Split markdown into ('code'|'prose', text) blocks. A fenced code block is one block."""
    md = EMBED.sub("", md.replace("\r\n", "\n"))
    md = re.sub(r"^---\n.*?\n---\n", "", md, flags=re.S)       # front matter
    out, cur, in_code = [], [], False
    def flush(kind):
        t = "\n".join(cur).strip()
        if t: out.append((kind, t))
        cur.clear()
    for line in md.split("\n"):
        if FENCE.match(line.strip()):
            if in_code: cur.append(line); flush("code"); in_code = False
            else: flush("prose"); cur.append(line); in_code = True
            continue
        if not in_code and not line.strip(): flush("prose"); continue
        cur.append(line)
    flush("code" if in_code else "prose")
    return out
def words(t):
    t = IMG.sub(" ", t); t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t); t = re.sub(r"https?://\S+", " ", t)
    t = re.sub(r"[`*_>#|~]", " ", t)
    return re.findall(r"[A-Za-z0-9][A-Za-z0-9'’\-\.,%:/+?!]*", t)
def opening(md):
    """Return (zone_blocks, text_words) where zone = blocks up to the 150th prose word."""
    zone, text, n = [], [], 0
    for kind, t in blocks(md):
        zone.append((kind, t))
        if kind == "prose" and not t.lstrip().startswith("#") and not IMG.fullmatch(t.strip()):
            w = words(t); text += w; n += len(w)
        if n >= N: break
    return zone, text[:N]
SENT = re.compile(r"(.+?[.!?])(?:\s|$)", re.S)
def first_sentence(zone):
    for kind, t in zone:
        if kind != "prose" or t.lstrip().startswith("#") or IMG.fullmatch(t.strip()): continue
        s = re.sub(r"\s+", " ", t).strip(); m = SENT.match(s)
        return (m.group(1) if m else s)
    return ""
CLEAR = re.compile(r"^(in this (article|post|tutorial|guide|blog|series|video)|this (article|post|tutorial|guide|blog)|welcome\b|hello\b|hi\b|hey\b|today,? (we|i)\b|let'?s\b|in today)", re.I)
FEATURES = [
 ("question_in_opening", "Asks a question in the opening"),
 ("number_first_sentence", "First sentence has a digit"),
 ("starts_with_I", "First sentence starts with I or My"),
 ("you_in_opening", "Says you or your in the opening"),
 ("announces", "Opens with In this post, Welcome or Let's"),
 ("short_first_sentence", "First sentence is 15 words or fewer"),
 ("image_in_opening", "Image inside the opening"),
 ("code_in_opening", "Code block inside the opening"),
 ("heading_in_opening", "Heading inside the opening"),
 ("link_in_opening", "Link inside the opening"),
]
def features(md):
    zone, text = opening(md)
    fs = first_sentence(zone); fw = words(fs)
    joined = " ".join(text)
    prose_zone = [t for k, t in zone if k == "prose"]
    return {
     "n_words": len(text),
     "question_in_opening": "?" in joined,
     "number_first_sentence": bool(re.search(r"\d", fs)),
     "starts_with_I": bool(re.match(r"^(I|I'm|I’m|I've|I’ve|I'd|My)\b", fs)),
     "you_in_opening": bool(re.search(r"\b(you|your|you're|you’re|you'll|yours)\b", joined, re.I)),
     "announces": bool(CLEAR.match(fs)),
     "short_first_sentence": 0 < len(fw) <= 15,
     "image_in_opening": any(IMG.search(t) for _, t in zone),
     "code_in_opening": any(k == "code" for k, _ in zone),
     "heading_in_opening": any(t.lstrip().startswith("#") for t in prose_zone),
     "heading_first_block": bool(zone) and zone[0][0] == "prose" and zone[0][1].lstrip().startswith("#"),
     "link_in_opening": any(LINK.search(t) for t in prose_zone),
    }
