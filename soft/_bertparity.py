# -*- coding: utf-8 -*-
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bert

W, H = 300, 8
out = []
seed = [0xFFFFFF] * W
for y in range(H):
    row = []
    for x in range(W):
        v = 255
        if y in (1, 2) and 5 <= x < 9: v = 0
        elif y == 3 and x % 7 == 0: v = 128
        elif y == 4: v = (x * 7) % 256
        elif y == 5 and x < 3: v = 200
        elif y == 6 and (x * 37) % 11 == 0: v = (x * 13) % 256
        elif y == 7 and 10 <= x < 20: v = (x * 3) % 256
        row.append((v << 16) | (((v + 40) % 256) << 8) | ((v * 3) % 256))
    buf = bytearray()
    for p in row:
        buf += bytes(((p >> 16) & 0xFF, (p >> 8) & 0xFF, p & 0xFF))
    sbuf = bytearray()
    for p in seed:
        sbuf += bytes(((p >> 16) & 0xFF, (p >> 8) & 0xFF, p & 0xFF))
    enc = bert.encode_row(buf, sbuf)
    out.append(enc.hex())
    seed = row
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "py_bert.txt"), "w").write("\n".join(out) + "\n")
print(out[0][:40])
