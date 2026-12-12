# -*- coding: utf-8 -*-
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bert
from PIL import Image

data = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "emu_capture.prn"), "rb").read()
print("size", len(data), "head", data[:40])
i = data.find(b"\x1b*r1A")
print("raster at", i, "crd ok:", b"\x1b*g12W" in data)
i += 5
if data[i:i+3] == b"\x1b*p":
    j = data.index(b"Y", i + 3)
    print("top", data[i:j+1])
    i = j + 1
rows = []
width = 2410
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
        i = j
print("rows", len(rows), "bytes", sum(len(r) for r in rows))
seed = bytearray(b"\xff" * (width * 3))
img = Image.new("RGB", (width, len(rows)), (255, 255, 255))
for y, payload in enumerate(rows):
    cur, _ = bert.decode_row(payload, 0, len(payload), seed, width)
    seed = bytearray(cur)
    img.paste(Image.frombytes("RGB", (width, 1), bytes(cur)), (0, y))
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "emu_decoded.png")
img.save(out)
img.resize((width // 4, max(1, len(rows) // 4))).save(out.replace(".png", "_small.png"))
print("saved", out)
