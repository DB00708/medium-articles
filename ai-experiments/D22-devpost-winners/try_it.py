import re, subprocess, sys, time
GALLERY = sys.argv[1]                      # any Devpost project-gallery URL, e.g. https://xxxx.devpost.com/project-gallery
get = lambda u: subprocess.run(["curl", "-s", "-L", "-A", "Mozilla/5.0", u], capture_output=True, text=True).stdout
rows = {"winners": [], "others": []}
for p in range(1, 6):                      # winners are listed first, so read a few pages to reach the others
    items = re.split(r'<div class="[^"]*gallery-item[^"]*" data-software-id="', get(f"{GALLERY}?page={p}"))[1:]
    for it in items:
        url = re.search(r'href="(https://devpost.com/software/[^"]+)"', it).group(1)
        rows["winners" if 'class="winner"' in it else "others"].append(url)
for name, urls in rows.items():
    urls = urls[:12]; shots = []
    for u in urls:
        html = get(u); g = html.find('<div id="gallery">')
        gal = html[g:html.find("</ul>", g)] if g >= 0 else ""
        shots.append(len(re.findall(r'software_photo_image', gal)))
        time.sleep(0.5)
    print(f"{name:8} projects checked={len(urls):2}  with 5+ screenshots={sum(s >= 5 for s in shots):2}")
