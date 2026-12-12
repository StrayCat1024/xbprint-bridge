# -*- coding: utf-8 -*-
"""Build a cheap, decisive colour test page: small photo + thin colour bars."""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pcl3gui as P
from PIL import Image, ImageDraw

W, H = 2410, 3508
page = Image.new("RGB", (W, H), (255, 255, 255))
d = ImageDraw.Draw(page)

# --- small "photo": sky gradient + sun + hill + lakeside, 520x400 at (330,420)
pw, ph = 520, 400
ph_img = Image.new("RGB", (pw, ph))
px = ph_img.load()
for y in range(ph):
    for x in range(pw):
        t = y / (ph - 1)
        r = int(120 + 110 * t)
        g = int(180 + 60 * t)
        b = int(240 - 20 * t)
        px[x, y] = (r, g, b)
dg = ImageDraw.Draw(ph_img)
dg.ellipse([70, 40, 150, 120], fill=(255, 230, 90))
dg.polygon([(0, 300), (170, 190), (330, 300), (520, 240), (520, 400), (0, 400)], fill=(40, 130, 60))
dg.polygon([(0, 340), (200, 260), (520, 350), (520, 400), (0, 400)], fill=(20, 70, 110))
dg.rectangle([360, 250, 470, 330], fill=(200, 60, 50))
dg.rectangle([380, 275, 400, 300], fill=(255, 240, 180))
random.seed(3)
for _ in range(900):
    x = random.randrange(pw); y = random.randrange(ph)
    c = px[x, y]
    px[x, y] = tuple(max(0, min(255, c[i] + random.randint(-12, 12))) for i in range(3))
page.paste(ph_img, (330, 420))

# --- thin colour bars (cheap): gradients 8 mm tall
for i, (c0, c1) in enumerate([((255,0,0),(255,255,0)), ((0,200,0),(0,255,255)), ((0,0,255),(255,0,255))]):
    y0 = 950 + i * 90
    for x in range(330, 2080):
        t = (x - 330) / (2080 - 330)
        c = tuple(int(c0[k] + (c1[k] - c0[k]) * t) for k in range(3))
        for yy in range(y0, y0 + 24):
            page.putpixel((x, yy), c)

# --- thin black frame + lines (uses very little ink)
d.rectangle([330, 420, 849, 819], outline=(0, 0, 0), width=3)
for i in range(6):
    y = 1250 + i * 40
    d.line([330, y, 1000 + i * 60, y], fill=(0, 0, 0), width=3)

rows = []
for y in range(H):
    rows.append(bytearray(page.crop((0, y, W, y + 1)).tobytes()))
pagebytes = P.page_bytes_rgb(rows, W, dpi=300)
job = P.job_bytes([pagebytes], "xb colour smoke")
out = os.path.join(HERE, "..", "out", "color_smoke.prn")
open(out, "wb").write(job)
ink = sum(1 for y in range(H) for x in range(W) if page.getpixel((x, y)) != (255, 255, 255))
print("job bytes", len(job), "nonwhite px", ink, "pct %.2f" % (100.0 * ink / (W * H)))
Image.fromarray(bytearray()).save if False else None
