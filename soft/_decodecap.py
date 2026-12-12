# -*- coding: utf-8 -*-
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bert
from PIL import Image

CAP = r"C:\Users\38110\Documents\deepseek_harness\xb\soft\assets\driver_page.prn"
data = open(CAP, "rb").read()

i = data.find(b"\x1b*r1A")
print("grafStart at", i)
i += 5
# 跳过 *p..Y
if data[i:i+3] == b"\x1b*p":
    j = data.index(b"Y", i)
    print("top margin cmd", data[i:j+1])
    i = j + 1

rows = []
width = 4821
while i < len(data):
    if data[i:i+3] != b"\x1b*b":
        break
    j = i + 3
    num = b""
    while data[j:j+1].isdigit():
        num += data[j:j+1]
        j += 1
    cmd = data[j:j+1]
    j += 1
    n = int(num)
    if cmd == b"W":
        rows.append(data[j:j+n])
        i = j + n
    else:
        print("skip cmd", cmd, n, "offset", i)
        i = j
print("rows", len(rows), "total bytes", sum(len(r) for r in rows))

seed = bytearray(b"\xff" * (width * 3))
img = Image.new("RGB", (width, len(rows)), (255, 255, 255))
px = img.load()
for y, payload in enumerate(rows):
    cur, _ = bert.decode_row(payload, 0, len(payload), seed, width)
    seed = bytearray(cur)
    row_bytes = bytes(cur)
    for x in range(width):
        o = x * 3
        px[x, y] = (row_bytes[o], row_bytes[o+1], row_bytes[o+2])

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "cap_decoded.png")
img.save(out)
img.resize((482, len(rows) // 10 or 1)).save(out.replace(".png", "_small.png"))
print("saved", out)
