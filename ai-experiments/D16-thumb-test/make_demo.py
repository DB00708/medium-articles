"""Synthetic demo covers (no real post, no real person). Run: python3 make_demo.py  (Pillow only)."""
from PIL import Image, ImageDraw, ImageFont
F = lambda px: ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Black.ttf", px)
def card(name, size, bg, ink, items):
    im = Image.new("RGB", size, bg); d = ImageDraw.Draw(im)
    for x, y, s, px, col in items: d.text((x, y), s, font=F(px), fill=col)
    im.save(f"demo/{name}.png")
W, H = 1800, 945
card("demo1_banner", (W, H), "#f4efe6", "#222", [(40, 60, "HOW I CUT MY AI BILL BY HALF", 100, "#222"), (40, 400, "a small experiment, 4 models", 48, "#555"), (1400, 860, "@demo", 40, "#c0392b")])
card("demo2_edges", (W, H), "#13293d", "#fff", [(30, 300, "38%", 330, "#ffd21e"), (1330, 420, "SAVED", 130, "#fff")])
card("demo3_tiny", (1200, 628), "#ffffff", "#000", [(60, 250, "Token costs, explained for founders", 54, "#111"), (60, 340, "A 12 minute read with 6 charts", 32, "#777")])
card("demo4_fixed", (W, H), "#13293d", "#fff", [(500, 120, "38%", 400, "#ffd21e"), (500, 560, "SAVED", 190, "#fff")])
