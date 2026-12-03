# mini.py. Run: python3 mini.py cover.png     (needs: pip install pillow)
import sys, warnings
warnings.filterwarnings("ignore")
from collections import Counter
from PIL import Image
path = sys.argv[1]
im = Image.open(path).convert("RGB")
W, H = im.size
cw = min(W, round(H * 1.5)); x0 = (W - cw) // 2              # centre 3:2 crop
bg = Counter(im.resize((W // 2, H // 2)).quantize(8).convert("RGB").getdata()).most_common(1)[0][0]
ink = lambda p: max(abs(p[i] - bg[i]) for i in range(3)) > 40
px = im.load()
col = [sum(ink(px[x, y]) for y in range(0, H, 2)) for x in range(W)]
cut = 100 * (sum(col[:x0]) + sum(col[x0 + cw:])) / max(sum(col), 1)
rows = [any(ink(px[x, y]) for x in range(x0, x0 + cw, 2)) for y in range(H)] + [False]
bands, run = [], 0
for r in rows:
    if r: run += 1
    elif run: bands.append(run); run = 0
thin = min(bands) * 124 / cw
im.crop((x0, 0, x0 + cw, H)).resize((124, round(124 * H / cw))).save(path[:-4] + "_124.png")
print(f"cut off: {cut:.1f}% of the ink | thinnest band: {thin:.1f} px at 124 px wide (want 8+)")
