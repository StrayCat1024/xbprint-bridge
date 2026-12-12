# -*- coding: utf-8 -*-
import os, sys, random, struct, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bert

random.seed(11)
W = 241
H = 40
rows = []
seed_row = [0xFFFFFF] * W
for y in range(H):
    row = [0xFFFFFF] * W
    mode = y % 6
    for x in range(W):
        if mode == 0:                      # 白
            pass
        elif mode == 1 and 20 <= x < 80:   # 黑块
            row[x] = 0x000000
        elif mode == 2 and 100 <= x < 140:
            row[x] = (x * 7 % 256) << 16 | (x * 3 % 256) << 8 | (x * 11 % 256)
        elif mode == 3:
            row[x] = seed_row[x]            # 与上一行相同
        elif mode == 4 and random.random() < 0.15:
            row[x] = random.randint(0, 0xFFFFFF)
        elif mode == 5:
            row[x] = 0x808080 if x % 9 == 0 else 0xFFFFFF
    rows.append(row)
    seed_row = row

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "fuzz.bin")
with open(path, "wb") as f:
    f.write(struct.pack(">ii", H, W))
    for row in rows:
        for p in row:
            f.write(struct.pack(">i", p))

java = subprocess.run(["java", "-cp", os.path.join(os.path.dirname(os.path.abspath(__file__)), "android", "test", "build"),
                       "com.xbprint.bridge.BertTest", path], capture_output=True, text=True)
if java.returncode != 0:
    print("java fail", java.stderr[:800])
    sys.exit(1)
jlines = {}
for line in java.stdout.split("\n"):
    if " " in line:
        k, v = line.split(" ", 1)
        jlines[int(k)] = v

seed = bytearray(b"\xff" * (W * 3))
bad = 0
for y, row in enumerate(rows):
    buf = bytearray()
    for p in row:
        buf += bytes(((p >> 16) & 0xFF, (p >> 8) & 0xFF, p & 0xFF))
    enc = bert.encode_row(buf, bytearray(seed))
    seed = bytearray(buf)
    if enc.hex() != jlines.get(y, ""):
        bad += 1
        if bad <= 2:
            print("row", y, "diff")
            print(" py  ", enc.hex()[:120])
            print(" java", jlines.get(y, "")[:120])
print("rows", H, "mismatch", bad)
