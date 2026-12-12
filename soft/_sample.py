# -*- coding: utf-8 -*-
import os, sys
from PIL import Image
p = r"C:\Users\38110\Documents\deepseek_harness\xb\soft\shots\sheet1.jpg"
im = Image.open(p).convert("RGB")
print("size", im.size)
def avg(x0,y0,x1,y1):
    c = im.crop((x0,y0,x1,y1))
    px = list(c.getdata())
    n = len(px)
    r = sum(q[0] for q in px)/n; g = sum(q[1] for q in px)/n; b = sum(q[2] for q in px)/n
    return (round(r,1), round(g,1), round(b,1))
# 坐标按 1376x3047 预览估算（原图按比例）
W,H = im.size
sx, sy = W/1376.0, H/3047.0
def box(x0,y0,x1,y1):
    return (int(x0*sx), int(y0*sy), int(x1*sx), int(y1*sy))
print("paper", avg(*box(40,330,180,360)))
print("paper2", avg(*box(700,900,900,1000)))
print("red", avg(*box(100,430,200,500)))
print("gray", avg(*box(350,430,450,500)))
print("blue", avg(*box(620,430,700,500)))
print("label", avg(*box(60,300,300,320)))
