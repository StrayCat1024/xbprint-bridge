# -*- coding: utf-8 -*-
import sys
from PIL import Image, ImageDraw
import random
w, h = 900, 700
im = Image.new("RGB", (w, h))
px = im.load()
for y in range(h):
    for x in range(w):
        t = y / (h - 1)
        px[x, y] = (int(120 + 110 * t), int(180 + 60 * t), int(240 - 20 * t))
d = ImageDraw.Draw(im)
d.ellipse([120, 70, 260, 210], fill=(255, 230, 90))
d.polygon([(0, 520), (300, 330), (580, 520), (900, 420), (900, 700), (0, 700)], fill=(40, 130, 60))
d.polygon([(0, 590), (350, 450), (900, 610), (900, 700), (0, 700)], fill=(20, 70, 110))
d.rectangle([620, 430, 800, 560], fill=(200, 60, 50))
d.rectangle([650, 470, 690, 520], fill=(255, 240, 180))
im.save(sys.argv[1], quality=92)
print("ok")
