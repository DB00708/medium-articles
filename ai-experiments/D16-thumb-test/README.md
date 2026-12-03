# D16: What does a Medium list card show of your cover?

Run date: 2026-12-03. Synthetic demo covers only. No Medium data, no real posts, no usernames, no URLs of individuals.

## Question
A cover is built at 1800 x 945. The small image beside a title in feeds and search (the "card") shows a centre crop at about 124 px wide. How much of the cover is lost, and how tall does text get?

## Assumption (not measured here)
Card = centre 3:2 crop (width = height x 1.5), shown 124 px wide. This is the setting used in my own thumbnail checks. My attempt to confirm it from Medium's public tag page returned an empty reply, so measure your own card (browser: right-click a card image, Inspect, read its width) and pass `--card-w` and `--ratio` to `thumb_test.py`.

## Run (clean folder, about 10 seconds, needs Pillow and macOS Arial Black for the demo covers)
```
python3 make_demo.py                   # writes demo/*.png (synthetic)
python3 geometry.py                    # writes results/summary.json
python3 thumb_test.py demo/*.png --save
python3 mini.py demo/demo2_edges.png   # the 22-line version printed in the post
```
Charts and cover: `articles-v3/img/D16/make_charts.py`, `make_thumb.py` (read `results/summary.json` only).

## Definitions
- Ink: pixels more than 40 away (per channel) from the most common colour.
- Ink cut: share of ink pixels outside the crop (every 2nd row sampled).
- Thinnest band: the thinnest run of rows containing ink inside the crop, times 124 / crop width. It is an estimate of the smallest line of text or shape at card size. A shape and text on the same rows merge into one band.
- 8 px bar: my rule of thumb for "text is legible", NOT measured with readers. 8 px at card size = 91 px on a 1800 x 945 canvas.

## Files
`results/summary.json` (geometry, fonts, demo), `results/*_output.txt` (raw script output), `results/cover_check.txt` (check_thumb.py on the cover).
