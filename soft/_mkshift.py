# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcl3gui as P
from PIL import Image, ImageDraw, ImageFont

W, H = 2410, 1600
img = Image.new("RGB", (W, H), (255, 255, 255))
d = ImageDraw.Draw(img)
fpath = P.find_font()
font = ImageFont.truetype(fpath, 46) if fpath else ImageFont.load_default()
small = ImageFont.truetype(fpath, 34) if fpath else ImageFont.load_default()

def band(y0, label):
    d.text((120, y0 + 40), label, font=font, fill=(0, 0, 0))
    d.text((120, y0 + 110), "white bg / red block / gray block", font=small, fill=(0, 0, 0))
    d.rectangle((150, y0 + 200, 650, y0 + 560), fill=(255, 0, 0))
    d.rectangle((760, y0 + 200, 1260, y0 + 560), fill=(128, 128, 128))
    d.rectangle((1370, y0 + 200, 1870, y0 + 560), fill=(0, 0, 255))

band(0, "A  shift=True  (hpcups same)")
band(800, "B  shift=False (raw bytes)")

raw = img.tobytes()
stride = W * 3
rows = [raw[i * stride:(i + 1) * stride] for i in range(H)]
page = P.page_bytes_rgb(rows, W, dpi=300, shift_until=800)
job = P.job_bytes([page], "xb shift test")
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "shift_test.prn")
open(out, "wb").write(job)
print("bytes", len(job))
