# -*- coding: utf-8 -*-
import os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bert

random.seed(7)
W = 300
rows = []
for y in range(8):
    row = bytearray(b"\xff" * (W * 3))
    for x in range(W):
        v = 255
        if y in (1, 2) and 5 <= x < 9: v = 0
        elif y == 3 and x % 7 == 0: v = 128
        elif y == 4: v = (x * 7) % 256
        elif y == 5 and x < 3: v = 200
        elif y == 6 and random.random() < 0.3: v = random.randint(0, 255)
        elif y == 7 and 10 <= x < 20: v = x * 3 % 256
        row[x*3:x*3+3] = bytes((v, (v + 40) % 256, (v * 3) % 256))
    rows.append(row)

seed = bytearray(b"\xff" * (W * 3))
for y, row in enumerate(rows):
    enc = bert.encode_row(bytearray(row), bytearray(seed))
    try:
        dec, end = bert.decode_row(enc, 0, len(enc), bytearray(seed), W)
        diff = sum(1 for i in range(W) for c in range(3) if abs(row[i*3+c]-dec[i*3+c]) > (1 if c==2 else 0))
        print("row", y, "len", len(enc), "diff", diff)
    except Exception as e:
        print("row", y, "len", len(enc), "FAIL", e, enc[:60].hex())
        break
    seed = bytearray(row)
