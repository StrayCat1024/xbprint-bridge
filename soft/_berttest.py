# -*- coding: utf-8 -*-
import os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bert

random.seed(7)

def make(W, H):
    rows = []
    for y in range(H):
        row = bytearray(b"\xff" * (W * 3))
        for x in range(W):
            v = 255
            if y in (1, 2) and 5 <= x < 9:
                v = 0
            elif y == 3 and x % 7 == 0:
                v = 128
            elif y == 4:
                v = (x * 7) % 256
            elif y == 5 and x < 3:
                v = 200
            elif y == 6 and random.random() < 0.3:
                v = random.randint(0, 255)
            elif y == 7 and 10 <= x < 20:
                v = x * 3 % 256
            row[x*3:x*3+3] = bytes((v, (v + 40) % 256, (v * 3) % 256))
        rows.append(row)
    return rows

for W, H in ((37, 8), (300, 8), (1200, 6)):
    rows = make(W, H)
    seed = bytearray(b"\xff" * (W * 3))
    bad = 0
    total = 0
    for y, row in enumerate(rows):
        enc = bert.encode_row(bytearray(row), bytearray(seed))
        dec, end = bert.decode_row(enc, 0, len(enc), bytearray(seed), W)
        total += len(enc)
        for i in range(W):
            for c in range(3):
                if abs(row[i*3+c] - dec[i*3+c]) > (1 if c == 2 else 0):
                    bad += 1
        seed = bytearray(row)
    print("W", W, "bytes", total, "bad", bad, "OK" if bad == 0 else "BAD")
