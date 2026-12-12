# -*- coding: utf-8 -*-
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bert
from PIL import Image

data = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "emu_capture.prn"), "rb").read()
i = data.find(b"\x1b*r1A") + 5
j = data.index(b"Y", i + 3)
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

seed = bytearray(b"\xff" * (width * 3))
img = Image.new("RGB", (width, len(rows)), (255, 255, 255))
for y, payload in enumerate(rows):
    try:
        cur, _ = bert.decode_row(payload, 0, len(payload), seed, width)
    except Exception as e:
        print("stop at row", y, e)
        break
    seed = bytearray(cur)
    img.paste(Image.frombytes("RGB", (width, 1), bytes(cur)), (0, y))
img.save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "emu_partial.png"))
print("saved up to row", y)
