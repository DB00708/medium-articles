import re
def clean(text):
    t = re.sub(r"```.*?```", " ", text, flags=re.S)
    t = re.sub(r"[*_`#>]+", "", t)
    t = re.sub(r"^\s*[-+]\s+|^\s*\d+[.)]\s+", "", t, flags=re.M)
    return t
def sentences(text):
    t = clean(text)
    parts = re.split(r"(?<=[.!?:])\s+|\n+", t)
    return [p for p in (x.strip() for x in parts) if re.search(r"[A-Za-z0-9]", p)]
def words(text):
    return re.findall(r"[A-Za-z0-9']+", clean(text))
def syllables(w):
    w = w.lower()
    if w.isdigit(): return max(1, len(w))  # crude: one per digit
    w = re.sub(r"[^a-z]", "", w)
    if not w: return 1
    g = re.findall(r"[aeiouy]+", w)
    n = len(g)
    if w.endswith("e") and not w.endswith("le") and n > 1: n -= 1
    return max(1, n)
def stats(text):
    ws, ss = words(text), sentences(text)
    nw, ns = len(ws), max(1, len(sentences(text)))
    if nw == 0: return dict(words=0, sentences=0, avg_sentence_len=0, flesch=None)
    syl = sum(syllables(w) for w in ws)
    fre = 206.835 - 1.015 * (nw / ns) - 84.6 * (syl / nw)
    return dict(words=nw, sentences=ns, avg_sentence_len=round(nw / ns, 2), flesch=round(fre, 1))
