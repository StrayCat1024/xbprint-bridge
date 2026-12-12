# -*- coding: utf-8 -*-
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bert

data = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "emu_capture.prn"), "rb").read()
i = data.find(b"\x1b*r1A") + 5
i = data.index(b"Y", i + 3) + 1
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
        rows.append(data[j:j+n]); i = j + n
    else:
        i = j

white = bytearray(b"\xff" * (width * 3))
bad = []
for y, p in enumerate(rows):
    if not p:
        continue
    try:
        bert.decode_row(p, 0, len(p), white, width)
    except Exception as e:
        bad.append((y, len(p), str(e)))
print("bad rows", len(bad))
for b in bad[:10]:
    print(b)
