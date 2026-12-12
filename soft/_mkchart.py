# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcl3gui as P
from PIL import Image, ImageDraw, ImageFont

W, H = 2410, 1700
img = Image.new("RGB", (W, H), (255, 255, 255))
d = ImageDraw.Draw(img)
fpath = P.find_font()
font = ImageFont.truetype(fpath, 40) if fpath else ImageFont.load_default()
title = ImageFont.truetype(fpath, 52) if fpath else ImageFont.load_default()
d.text((60, 30), "XB COLOR CHART  (300dpi RGB)", font=title, fill=(0, 0, 0))

grays = [255, 224, 192, 160, 128, 96, 64, 32, 0]
colors = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (0, 255, 255), (255, 0, 255), (255, 255, 0)]

def patch(x, y, rgb, label):
    s = 210
    d.rectangle((x, y, x + s, y + s), fill=rgb, outline=(0, 0, 0), width=2)
    d.text((x + 8, y + s + 10), label, font=font, fill=(0, 0, 0))

for i, v in enumerate(grays):
    patch(60 + i * 250, 130, (v, v, v), str(v))
for i, rgb in enumerate(colors):
    patch(60 + i * 250, 470, rgb, ["R", "G", "B", "C", "M", "Y"][i])

# 一张小图（带渐变的实拍照片缩略）验证连续色调
src = Image.open(r"C:\Users\38110\Pictures\Screenshots\屏幕截图 2026-07-16 203025.png").convert("RGB")
src.thumbnail((1100, 620))
img.paste(src, (60, 830))
d.text((60, 1470), "photo above: dark green mossy yard", font=font, fill=(0, 0, 0))

raw = img.tobytes()
stride = W * 3
rows = [raw[i*stride:(i+1)*stride] for i in range(H)]
page = P.page_bytes_rgb(rows, W, dpi=300)
job = P.job_bytes([page], "xb color chart")
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "chart.prn")
open(out, "wb").write(job)
print("bytes", len(job))
