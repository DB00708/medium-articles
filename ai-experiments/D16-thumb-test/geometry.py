"""Pure arithmetic + demo run -> results/summary.json. Run: python3 geometry.py (after make_demo.py)"""
import json, warnings; warnings.filterwarnings("ignore")
from thumb_test import analyse
CARD, RATIO, NEED = 124, 1.5, 8
sizes = [(1200, 628), (1280, 720), (1920, 1080), (1800, 945), (2000, 1000)]
geo = []
for W, H in sizes:
    cw = min(W, round(H * RATIO)); geo.append({"size": f"{W}x{H}", "width_cut_pct": round(100 * (W - cw) / W, 1), "shrink": round(cw / CARD, 1)})
cw = round(945 * RATIO); k = cw / CARD
fonts = [{"band_px_on_canvas": b, "px_at_card": round(b / k, 1)} for b in (36, 60, 91, 120, 200)]
need_band = round(NEED * k)
demo = [analyse(f"demo/{n}.png", CARD, RATIO) for n in ("demo1_banner", "demo2_edges", "demo3_tiny", "demo4_fixed")]
json.dump({"card_w": CARD, "ratio": RATIO, "need_px": NEED, "geometry": geo, "fonts_on_1800x945": fonts,
           "band_needed_on_1800x945": need_band, "demo": demo}, open("results/summary.json", "w"), indent=1)
print(json.dumps(geo)); print(json.dumps(fonts)); print("band needed", need_band)
