# -*- coding: utf-8 -*-
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bert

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
def bbox(cur):
    xs = []
    for x in range(width):
        o = x*3
        if cur[o:o+3] != b"\xff\xff\xff":
            xs.append(x)
    return (min(xs), max(xs)) if xs else None

for y in range(895, 902):
    p = rows[y]
    cur, _ = bert.decode_row(p, 0, len(p), seed, width)
    print(y, "len", len(p), "bbox", bbox(cur), "px0", cur[0:6].hex())
    seed = bytearray(cur)
