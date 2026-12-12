# -*- coding: utf-8 -*-
import os, sys, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bert

W = 2410
random.seed(3)

def check(row, seed, label):
    buf = bytearray()
    for p in row:
        buf += bytes(((p >> 16) & 0xFF, (p >> 8) & 0xFF, p & 0xFF))
    sbuf = bytearray()
    for p in seed:
        sbuf += bytes(((p >> 16) & 0xFF, (p >> 8) & 0xFF, p & 0xFF))
    enc = bert.encode_row(buf, sbuf)
    try:
        dec, off = bert.decode_row(enc, 0, len(enc), sbuf, W)
    except Exception as e:
        print("FAIL", label, "len", len(enc), "head", enc[:24].hex(), repr(e))
        return False
    bad = 0
    for i in range(W):
        for c in range(3):
            if abs(buf[i*3+c] - dec[i*3+c]) > (1 if c == 2 else 0):
                bad += 1
    if bad:
        print("DIFF", label, "bad", bad, "len", len(enc), "head", enc[:24].hex())
        return False
    return True

ok = True
white = [0xFFFFFF] * W
for x0 in (0, 1, 2, 3, 5, 80, 190, 264, 587, 1200, 2408):
    row = list(white)
    for x in range(x0, min(W, x0 + 400)):
        row[x] = 0xCC2020
    ok &= check(row, white, "block@%d" % x0)

# 渐变
row = [(min(255, x // 9) << 16) | (min(255, x // 7) << 8) | (x % 256) for x in range(W)]
ok &= check(row, white, "gradient")

# 随机噪声
row = [random.randint(0, 0xFFFFFF) for _ in range(W)]
ok &= check(row, white, "noise")

# 上一行有内容
seed = [0xCC2020 if 500 <= x < 900 else 0xFFFFFF for x in range(W)]
row = [0xCC2020 if 560 <= x < 900 else 0xFFFFFF for x in range(W)]
ok &= check(row, seed, "edge-with-seed")

print("all ok" if ok else "some failed")
