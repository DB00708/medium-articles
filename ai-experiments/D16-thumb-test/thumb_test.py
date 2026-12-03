#!/usr/bin/env python3
"""thumb_test.py IMAGE [--card-w 124] [--ratio 1.5] [--save]
Shows what a list card shows: the centre crop (width = height x ratio) shrunk to card-w pixels.
Pillow only. Numbers are estimates from pixel counts; they do not judge meaning."""
import sys, json, warnings
warnings.filterwarnings("ignore")
from collections import Counter
from PIL import Image

def analyse(path, card_w=124, ratio=1.5, save=False):
    im = Image.open(path).convert("RGB")
    W, H = im.size
    cw = min(W, round(H * ratio)); x0 = (W - cw) // 2
    scale = card_w / cw
    q = im.resize((max(1, W // 2), max(1, H // 2))).quantize(colors=8).convert("RGB")
    bg = Counter(q.getdata()).most_common(1)[0][0]
    far = lambda p: max(abs(p[i] - bg[i]) for i in range(3)) > 40
    px = im.load()
    cols = [sum(1 for y in range(0, H, 2) if far(px[x, y])) for x in range(W)]       # ink per column
    ink, ink_out = sum(cols), sum(cols[:x0]) + sum(cols[x0 + cw:])
    rows = [any(far(px[x, y]) for x in range(x0, x0 + cw, 2)) for y in range(H)]    # ink rows inside the crop
    bands, y = [], 0
    while y < H:
        if rows[y]:
            y0 = y
            while y < H and rows[y]: y += 1
            bands.append(y - y0)
        else: y += 1
    thin = min(bands) * scale if bands else 0
    out = {"image": path.split("/")[-1], "size": f"{W}x{H}", "crop_x": [x0, x0 + cw],
           "width_cut_pct": round(100 * (W - cw) / W, 1), "shrink": round(1 / scale, 1),
           "ink_cut_pct": round(100 * ink_out / max(ink, 1), 1),
           "thinnest_band_px_at_card": round(thin, 1), "text_readable": thin >= 8}
    if save:
        small = im.crop((x0, 0, x0 + cw, H)).resize((card_w, round(card_w * H / cw)), Image.LANCZOS)
        small.save(path.rsplit(".", 1)[0] + f"_{card_w}.png")
    return out

if __name__ == "__main__":
    a = sys.argv[1:]; opt = lambda k, d: float(a[a.index(k) + 1]) if k in a else d
    files = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] not in ("--card-w", "--ratio"))]
    for f in files:
        r = analyse(f, int(opt("--card-w", 124)), opt("--ratio", 1.5), "--save" in a)
        print(json.dumps(r))
        print(f"  cut off at the sides: {r['width_cut_pct']}% of width, {r['ink_cut_pct']}% of the ink; shrunk {r['shrink']}x")
        print(f"  thinnest ink band at card size: {r['thinnest_band_px_at_card']} px ->", "ok" if r["text_readable"] else "TOO SMALL (need 8 px)")
